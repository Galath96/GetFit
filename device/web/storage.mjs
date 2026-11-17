const DB = "getfit-device-v1";
const encoder = new TextEncoder(),
  decoder = new TextDecoder();
const rounds = 310000;
export const b64 = (bytes) => {
  let s = "";
  for (const b of new Uint8Array(bytes)) s += String.fromCharCode(b);
  return btoa(s);
};
const unb64 = (s) => Uint8Array.from(atob(s), (c) => c.charCodeAt(0));
let session = null;
function database() {
  return new Promise((resolve, reject) => {
    const r = indexedDB.open(DB, 1);
    r.onupgradeneeded = () =>
      r.result.createObjectStore("profiles", { keyPath: "id" });
    r.onsuccess = () => resolve(r.result);
    r.onerror = () => reject(r.error);
  });
}
async function transaction(mode, fn) {
  const db = await database();
  return new Promise((resolve, reject) => {
    const t = db.transaction("profiles", mode);
    let result;
    t.oncomplete = () => {
      db.close();
      resolve(result);
    };
    t.onerror = () => {
      db.close();
      reject(t.error);
    };
    t.onabort = () => {
      db.close();
      reject(t.error || new Error("Operația a fost anulată."));
    };
    fn(t.objectStore("profiles"), (v) => (result = v), t);
  });
}
export const profiles = () =>
  transaction("readonly", (s, done) => {
    s.getAll().onsuccess = (e) =>
      done(
        e.target.result.map(({ id, name, updated }) => ({ id, name, updated })),
      );
  });
const get = (id) =>
  transaction("readonly", (s, done) => {
    s.get(id).onsuccess = (e) => done(e.target.result);
  });
function checkPin(pin) {
  if (!/^\d{6}$/.test(pin))
    throw Error("PIN-ul trebuie să conțină exact 6 cifre.");
}
async function derive(pin, salt) {
  const base = await crypto.subtle.importKey(
    "raw",
    encoder.encode(pin),
    "PBKDF2",
    false,
    ["deriveKey"],
  );
  return crypto.subtle.deriveKey(
    { name: "PBKDF2", hash: "SHA-256", salt, iterations: rounds },
    base,
    { name: "AES-GCM", length: 256 },
    false,
    ["encrypt", "decrypt"],
  );
}
async function seal(data, key, id) {
  const iv = crypto.getRandomValues(new Uint8Array(12));
  const encrypted = await crypto.subtle.encrypt(
    { name: "AES-GCM", iv, additionalData: encoder.encode(id) },
    key,
    encoder.encode(JSON.stringify(data)),
  );
  return { iv: b64(iv), ciphertext: b64(encrypted) };
}
function validData(data) {
  if (
    !data ||
    data.schema !== 1 ||
    !data.profile ||
    !Array.isArray(data.programs) ||
    !Array.isArray(data.archivedMenus)
  )
    throw Error("Copia profilului nu are un format compatibil.");
}
export async function createProfile(name, pin, data) {
  checkPin(pin);
  name = name.trim();
  if (!name || name.length > 40)
    throw Error("Introdu un nume de 1–40 de caractere.");
  validData(data);
  const id = crypto.randomUUID(),
    salt = crypto.getRandomValues(new Uint8Array(16)),
    key = await derive(pin, salt);
  const row = {
    id,
    name,
    salt: b64(salt),
    rounds,
    revision: 1,
    failures: 0,
    blockedUntil: 0,
    updated: new Date().toISOString(),
    ...(await seal(data, key, id)),
  };
  await transaction("readwrite", (s, done, t) => {
    s.count().onsuccess = (e) => {
      if (e.target.result >= 4) {
        t.abort();
        return;
      }
      s.add(row);
      done(row);
    };
  }).catch((e) => {
    throw Error(
      "Nu am putut crea profilul. Sunt permise cel mult 4 profiluri pe dispozitiv. " +
        (e.message || ""),
    );
  });
  session = { row, key, data };
  return data;
}
export async function unlock(id, pin) {
  checkPin(pin);
  const row = await get(id);
  if (!row) throw Error("Profil inexistent.");
  if (row.blockedUntil > Date.now())
    throw Error("Prea multe încercări. Așteaptă un minut.");
  const key = await derive(pin, unb64(row.salt));
  let data;
  try {
    data = JSON.parse(
      decoder.decode(
        await crypto.subtle.decrypt(
          {
            name: "AES-GCM",
            iv: unb64(row.iv),
            additionalData: encoder.encode(id),
          },
          key,
          unb64(row.ciphertext),
        ),
      ),
    );
    validData(data);
  } catch {
    await transaction("readwrite", (s, done) => {
      s.get(id).onsuccess = (e) => {
        const r = e.target.result;
        if (r) {
          r.failures = (r.failures || 0) + 1;
          if (r.failures >= 5) {
            r.blockedUntil = Date.now() + 60000;
            r.failures = 0;
          }
          s.put(r);
        }
      };
    });
    throw Error("PIN incorect sau date deteriorate.");
  }
  await transaction("readwrite", (s, done) => {
    s.get(id).onsuccess = (e) => {
      const r = e.target.result;
      if (r) {
        r.failures = 0;
        r.blockedUntil = 0;
        s.put(r);
      }
    };
  });
  session = { row, key, data };
  return data;
}
export function lock() {
  session = null;
}
export function current() {
  return session;
}
export async function save(data) {
  if (!session) throw Error("Deblochează profilul.");
  validData(data);
  const previous = session;
  const row = {
    ...previous.row,
    revision: previous.row.revision + 1,
    updated: new Date().toISOString(),
    ...(await seal(data, previous.key, previous.row.id)),
  };
  await transaction("readwrite", (s, done, t) => {
    s.get(row.id).onsuccess = (e) => {
      if (
        !e.target.result ||
        e.target.result.revision !== previous.row.revision
      ) {
        t.abort();
        return;
      }
      s.put(row);
    };
  }).catch(() => {
    throw Error(
      "Profilul s-a schimbat în altă fereastră. Blochează-l și deschide-l din nou.",
    );
  });
  session = { ...previous, row, data };
  return data;
}
export function backup() {
  if (!session) throw Error("Deblochează profilul.");
  return JSON.stringify(
    { format: "getfit-encrypted-profile", version: 1, profile: session.row },
    null,
    2,
  );
}
export async function importProfile(text, pin) {
  if (text.length > 20000000) throw Error("Fișier prea mare.");
  let value;
  try {
    value = JSON.parse(text);
  } catch {
    throw Error("Fișierul nu conține o copie GetFit validă.");
  }
  const r = value?.profile;
  if (
    value?.format !== "getfit-encrypted-profile" ||
    value.version !== 1 ||
    !r ||
    r.rounds !== rounds ||
    typeof r.name !== "string" ||
    !r.id ||
    typeof r.salt !== "string" ||
    typeof r.iv !== "string" ||
    typeof r.ciphertext !== "string"
  )
    throw Error("Alege o copie GetFit compatibilă.");
  checkPin(pin);
  let data;
  try {
    const key = await derive(pin, unb64(r.salt));
    data = JSON.parse(
      decoder.decode(
        await crypto.subtle.decrypt(
          {
            name: "AES-GCM",
            iv: unb64(r.iv),
            additionalData: encoder.encode(r.id),
          },
          key,
          unb64(r.ciphertext),
        ),
      ),
    );
    validData(data);
  } catch {
    throw Error("PIN incorect sau copie deteriorată.");
  }
  return createProfile(r.name, pin, data);
}
export async function changePin(oldPin, newPin) {
  if (!session) throw Error("Deblochează profilul.");
  const id = session.row.id;
  await unlock(id, oldPin);
  checkPin(newPin);
  const salt = crypto.getRandomValues(new Uint8Array(16)),
    key = await derive(newPin, salt),
    previous = session;
  const row = {
    ...previous.row,
    salt: b64(salt),
    revision: previous.row.revision + 1,
    ...(await seal(previous.data, key, id)),
  };
  await transaction("readwrite", (s, done, t) => {
    s.get(id).onsuccess = (e) => {
      if (e.target.result?.revision !== previous.row.revision) {
        t.abort();
        return;
      }
      s.put(row);
    };
  });
  session = { row, key, data: previous.data };
}
