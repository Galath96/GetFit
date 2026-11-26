import { finishStartup } from "./startup.mjs";
import { themeIcon, createMobileMenu } from "./appearance.mjs";
import * as store from "./storage.mjs";
import { exerciseMedia, mountExerciseMedia } from "./exercise-media.mjs";
import {
  buildMenu,
  replacements,
  localDate,
  dietNames,
  nutritionGoals,
  mealNames,
} from "./nutrition.mjs";
const $ = (s) => document.querySelector(s),
  main = $("#main"),
  dialog = $("#dialog");
const escape = (s) =>
  String(s ?? "").replace(
    /[&<>"']/g,
    (c) =>
      ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[
        c
      ],
  );
const copy = (x) => structuredClone(x),
  today = () => localDate(),
  uid = () => crypto.randomUUID();
let catalog,
  recipes,
  worker,
  sequence = 0,
  pending = new Map(),
  generation = [],
  menus = [],
  selectedWeek = 1,
  routeToken = 0,
  busy = false,
  toastTimer;
const icons = {
  home: "M3 11 12 3l9 8v10h-6v-7H9v7H3Z",
  generate: "m12 3 2.5 6.5L21 12l-6.5 2.5L12 21l-2.5-6.5L3 12l6.5-2.5Z",
  plans: "M5 4h14v17H5ZM9 4V2h6v2M8 9h8M8 13h8M8 17h5",
  exercises: "M3 8v8m3-11v14m0-7h12m0-7v14m3-11v8",
  nutrition: "M5 3v7m3-7v7M2 3v7h6M5 10v11M16 3c-5 6-5 10 0 10V3v18",
  progress: "M3 3v18h18M7 16l4-6 4 3 6-8",
  settings:
    "M12 8a4 4 0 1 0 0 8 4 4 0 0 0 0-8M4 4l3 1 2-3h6l2 3 3-1 2 5-2 3 2 3-2 5-3-1-2 3H9l-2-3-3 1-2-5 2-3-2-3Z",
};
const icon = (n) =>
  `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="${icons[n] || icons.home}"/></svg>`;
const navItems = [
  ["home", "Acasă"],
  ["generate", "Generează"],
  ["plans", "Planurile mele"],
  ["exercises", "Exerciții"],
  ["nutrition", "Alimentație"],
  ["progress", "Progres"],
];
function toast(text) {
  $("#toast").textContent = text;
  $("#toast").classList.add("visible");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => $("#toast").classList.remove("visible"), 6000);
}
function errorText(e) {
  return e.message || String(e);
}
function loading(text = "Pregătim spațiul tău…") {
  main.innerHTML = `<div class="loading"><span class="spinner"></span>${escape(text)}</div>`;
  mountExerciseMedia();
}
function page(html) {
  window.scrollTo(0, 0);
  const route = location.hash.slice(1).split("/")[0] || "home";
  const currentPage = !data() || route === "profiles" ? "profiles" : route;
  document.body.dataset.page = currentPage;
  document.body.dataset.scene =
    {
      profiles: "gym",
      home: "gym",
      generate: "training",
      choices: "training",
      exercises: "training",
      plans: "recovery",
      workout: "recovery",
      progress: "recovery",
      nutrition: "nutrition",
      settings: "gym",
    }[currentPage] || "gym";
  main.innerHTML = `<div class="view-enter">${html}</div>`;
  mountExerciseMedia(main);
}
function head(title, subtitle = "", action = "") {
  return `<div class="page-top photo-panel photo-heading"><div><div class="eyebrow">GETFIT · ÎN RITMUL TĂU</div><h1>${title}</h1><p>${subtitle}</p></div>${action}</div>`;
}
const button = (label, action, cls = "primary", extra = "") =>
  `<button class="${cls}" data-action="${action}" ${extra}>${label}</button>`;
const empty = (title, text, href = "#generate") =>
  `<div class="card empty"><div class="stat-icon">↗</div><h2>${title}</h2><p class="muted">${text}</p><a class="button" href="${href}">Continuă →</a></div>`;
function rpc(action, payload = {}) {
  if (!worker) {
    worker = new Worker("engine-worker.js", { type: "module" });
    worker.onmessage = (e) => {
      const item = pending.get(e.data.id);
      if (!item) return;
      pending.delete(e.data.id);
      clearTimeout(item.timer);
      e.data.ok
        ? item.resolve(e.data.result)
        : item.reject(Error(e.data.error));
    };
    worker.onerror = (event) => {
      console.error(
        "Local engine error",
        event.message,
        event.filename,
        event.lineno,
      );
      for (const p of pending.values()) {
        clearTimeout(p.timer);
        p.reject(
          Error("Motorul local s-a oprit. Închide și redeschide aplicația."),
        );
      }
      pending.clear();
      worker.terminate();
      worker = null;
    };
  }
  return new Promise((resolve, reject) => {
    const id = ++sequence;
    const timer = setTimeout(() => {
      pending.delete(id);
      reject(
        Error("Calculul durează prea mult. Închide și redeschide aplicația."),
      );
    }, 180000);
    pending.set(id, { resolve, reject, timer });
    worker.postMessage({ id, action, payload });
  });
}
function data() {
  return store.current()?.data;
}
function active(d = data()) {
  return d?.programs.find((p) => p.id === d.active_program);
}
async function persist(next) {
  await store.save(next);
  theme(next.theme || localStorage.getItem("getfit-theme") || "light");
  header();
}
function header() {
  const s = store.current();
  $("#profile-button").textContent = s ? s.row.name + " · Profil" : "Profiluri";
}
const mobileNavigation = createMobileMenu();
window.GetFitNavigation = { closeIfOpen: () => mobileNavigation.close() };
function theme(value) {
  document.documentElement.dataset.theme = value;
  localStorage.setItem("getfit-theme", value);
  $("#theme").innerHTML = themeIcon(value);
  $("#theme").dataset.themeIcon = value;
  $("#theme").setAttribute(
    "aria-label",
    value === "dark"
      ? "Tema întunecată. Activează tema luminoasă"
      : "Tema luminoasă. Activează tema întunecată",
  );
  $("#theme").title =
    value === "dark"
      ? "Tema întunecată · Schimbă în tema luminoasă"
      : "Tema luminoasă · Schimbă în tema întunecată";
  document.querySelector("meta[name=theme-color]").content = "#101422";
}
theme(localStorage.getItem("getfit-theme") || "light");
$("#theme").onclick = async () => {
  if (busy) return toast("Așteaptă finalizarea operației.");
  const next =
    document.documentElement.dataset.theme === "dark" ? "light" : "dark";
  theme(next);
  if (data()) {
    const d = copy(data());
    d.theme = next;
    try {
      await persist(d);
    } catch (e) {
      toast(errorText(e));
    }
  }
};
$("#profile-button").onclick = () => {
  if (busy) return toast("Așteaptă finalizarea operației.");
  store.lock();
  generation = [];
  menus = [];
  header();
  location.hash = "#profiles";
  render();
};
$("#dialog-close").onclick = () => dialog.close();
dialog.addEventListener("close", () => { $("#dialog-content").replaceChildren(); mountExerciseMedia(); });
dialog.addEventListener("click", (e) => {
  if (e.target === dialog) dialog.close();
});
function modal(html) {
  $("#dialog-content").innerHTML = html;
  if (!dialog.open) dialog.showModal();
  mountExerciseMedia(dialog);
}
function formError(form, error) {
  let el = form.querySelector(".error");
  if (!el) {
    el = document.createElement("p");
    el.className = "error";
    form.append(el);
  }
  el.textContent = errorText(error);
}
function field(label, name, value = "", type = "text", attrs = "") {
  return `<label>${label}<input name="${name}" type="${type}" value="${escape(value)}" ${attrs}></label>`;
}
function select(label, name, options, value) {
  return `<label>${label}<select name="${name}">${Object.entries(options)
    .map(
      ([key, title]) =>
        `<option value="${key}" ${String(value) === key ? "selected" : ""}>${title}</option>`,
    )
    .join("")}</select></label>`;
}
function checks(name, options, values = []) {
  return `<div class="checks">${Object.entries(options)
    .map(
      ([key, title]) =>
        `<label><input type="checkbox" name="${name}" value="${key}" ${values.includes(key) ? "checked" : ""}>${title}</label>`,
    )
    .join("")}</div>`;
}
function dateFor(p, w, weekday) {
  const start = new Date(p.starts_on + "T12:00:00"),
    first = (start.getDay() + 6) % 7;
  start.setDate(start.getDate() + (w - 1) * 7 + ((weekday - first + 7) % 7));
  return localDate(start);
}
function currentWeek(p) {
  const days = Math.round(
    (new Date(today() + "T12:00:00") - new Date(p.starts_on + "T12:00:00")) /
      86400000,
  );
  return Math.max(1, Math.floor(days / 7) + 1);
}
const formatDate = (s) =>
  new Date(s + "T12:00:00").toLocaleDateString("ro-RO", {
    day: "numeric",
    month: "short",
  });
function exerciseById(id) {
  return catalog.exercises.find((e) => e.id === id)
    || catalog.archived_exercises?.find((e) => e.id === id);
}
function movementMedia(item) {
  return exerciseMedia(exerciseById(item.exercise_id || item.id) || item);
}
function initialData() {
  return {
    schema: 1,
    theme: document.documentElement.dataset.theme,
    profile: {},
    programs: [],
    active_program: null,
    nutrition: {
      diet: "general",
      goal: "maintain",
      excluded: "",
      target: null,
    },
    menu: null,
    archivedMenus: [],
  };
}
async function profileScreen() {
  const rows = await store.profiles();
  page(
    `<section class="photo-panel profile-stage" aria-labelledby="welcome-title"><div class="center-heading"><div class="eyebrow">BINE AI VENIT ÎN GETFIT</div><h1 id="welcome-title">Spațiul tău. Ritmul tău.</h1><p class="muted">Alege un profil pentru a continua. Planurile și jurnalul rămân pe acest dispozitiv.</p></div><div class="profile-grid">${rows.map((r) => `<button class="profile-tile" data-action="unlock" data-id="${r.id}" data-name="${escape(r.name)}"><span class="avatar">${escape(r.name[0].toUpperCase())}</span><span><strong>${escape(r.name)}</strong><small>Deblochează cu PIN →</small></span></button>`).join("")}${rows.length < 4 ? `<button class="profile-tile" data-action="new-profile"><span class="avatar">＋</span><span><strong>Creează un profil</strong><small>${rows.length}/4 profiluri pe dispozitiv</small></span></button>` : ""}</div><div class="center-heading"><button class="ghost" data-action="import">Importă o copie de siguranță</button> <button class="ghost" data-action="legacy">Importă din versiunea veche</button><p class="fine-print">Profilurile sunt locale. Pentru alt dispozitiv, exportă și importă o copie. PIN-ul nu poate fi recuperat automat.</p></div></section>`,
  );
}
function profileForm() {
  modal(
    `<h2>Un început pentru tine</h2><p class="muted">Nume și PIN de 6 cifre. Nu ai nevoie de un cont online.</p><form data-form="create-profile">${field("Cum te numești?", "name", "", "text", 'required maxlength="40" autocomplete="nickname"')}${field("PIN nou · 6 cifre", "pin", "", "password", 'required inputmode="numeric" pattern="[0-9]{6}" minlength="6" maxlength="6" autocomplete="new-password"')}${field("Repetă PIN-ul", "repeat", "", "password", 'required inputmode="numeric" pattern="[0-9]{6}" maxlength="6" autocomplete="new-password"')}<p class="fine-print">Reține PIN-ul. O copie de siguranță se deschide cu același PIN.</p><button class="primary">Creează profilul →</button><p class="error" role="alert"></p></form>`,
  );
}
function unlockForm(id, name) {
  modal(
    `<h2>Bine ai revenit, ${escape(name)}</h2><form data-form="unlock" data-id="${id}">${field("PIN · 6 cifre", "pin", "", "password", 'required inputmode="numeric" pattern="[0-9]{6}" maxlength="6" autocomplete="current-password"')}<button class="primary">Deschide profilul →</button><p class="error" role="alert"></p></form>`,
  );
  setTimeout(() => dialog.querySelector("input")?.focus(), 50);
}
function calendarArt(marked) {
  return `<div class="calendar-art" aria-hidden="true"><div class="calendar-rings"><i></i><i></i><i></i><i></i></div><div class="calendar-top">Săptămâna ta</div><div class="calendar-cells">${["L", "Ma", "Mi", "J", "V", "S", "D"].map((n) => `<span>${n}</span>`).join("")}${Array.from({ length: 14 }, (_, i) => `<i class="${marked.includes(i % 7) ? "filled" : ""}">${marked.includes(i % 7) ? "━" : ""}</i>`).join("")}</div><span class="calendar-note">Un pas înainte, în fiecare săptămână.</span></div>`;
}
function home() {
  const p = active(),
    profile = data().profile,
    w = p ? Math.min(8, currentWeek(p)) : 1;
  const days = p
      ? [...p.weeks[w - 1].plan.days].sort((a, b) =>
          dateFor(p, w, a.weekday).localeCompare(dateFor(p, w, b.weekday)),
        )
      : [],
    marked = p
      ? days.map((d) => d.weekday)
      : profile.availability.map((d) => d.weekday);
  const total = p ? p.weeks.reduce((sum, w) => sum + w.plan.days.length, 0) : 0;
  page(`<section class="hero dashboard-hero photo-panel"><div><div class="eyebrow">BINE AI REVENIT</div><h1>Mai multă claritate.<br>În ritmul tău.</h1><p>${p ? "Continuă programul ales și notează fiecare antrenament." : "Un program potrivit începe cu obiectivul și timpul tău."}</p><a class="button" href="${p ? "#plans" : "#generate"}">${p ? "Continuă programul" : "Generează un program"} →</a></div>${calendarArt(marked)}</section>
  <div class="stats-grid"><article class="stat"><span>Obiectivul tău</span><strong>${catalog.goals[profile.goal]}</strong></article><article class="stat"><span>Ritmul săptămânal</span><strong>${profile.frequency} zile</strong></article><article class="stat"><span>Programul meu</span><strong>${p ? "Săptămâna " + w + " / 8" : "Pregătit pentru tine"}</strong></article></div>
  <div class="dashboard-grid"><section class="card"><div class="section-heading"><h2>${p ? "Programul în curs" : "Planurile mele"}</h2><a href="#plans">Vezi toate →</a></div>${
    p
      ? `<p>${p.logs.length} din ${total} antrenamente înregistrate</p><progress max="${total}" value="${p.logs.length}">${p.logs.length}</progress><div class="week-preview">${days
          .map((day) => {
            const log = p.logs.find(
              (l) => l.week === w && l.weekday === day.weekday,
            );
            return `<a href="#plans"><strong>${catalog.days[day.weekday]}</strong><small>${day.items.length} exerciții</small><span>${log ? "Înregistrat ✓" : formatDate(dateFor(p, w, day.weekday))}</span></a>`;
          })
          .join(
            "",
          )}</div><a class="text-link" href="#plans">Vezi programul de 8 săptămâni →</a>`
      : '<div class="empty compact"><h3>Alege prima ta variantă.</h3><p>Obiectiv, zile și echipament. Restul îl construim împreună.</p><a class="ghost" href="#generate">Generează program →</a></div>'
  }</section>
  <section class="card dark-card"><span class="journal-icon" aria-hidden="true">${icon("plans")}</span><h2>Cum a fost antrenamentul?</h2><p>Notează seriile, repetările, greutatea de lucru și dificultatea exercițiilor.</p><a class="button" href="${p ? "#plans" : "#progress"}">${p ? "Înregistrează un antrenament" : "Deschide jurnalul"} →</a></section></div>
  ${p?.proposal ? '<div class="notice section-title">Ai o recomandare de ajustare. Citește motivul și decide dacă o accepți. <a href="#plans"><strong>Vezi recomandarea →</strong></a></div>' : ""}`);
}
function generateForm() {
  const p = data().profile;
  page(
    `${head("Construim rutina ta.", "Același obiectiv și aceleași zile, cu trei combinații diferite de exerciții.")}<form data-form="generate" class="stack"><div class="card"><div class="eyebrow">01 · DESPRE TINE</div><div class="form-row">${select("Obiectiv", "goal", catalog.goals, p.goal)}${select("Experiență", "level", catalog.levels, p.level)}</div><div class="form-row">${field("Vârsta", "age", p.age, "number", 'min="18" max="80" required')}${field("Înălțimea (cm)", "height_cm", p.height_cm, "number", 'min="120" max="230" required')}</div><div class="form-row">${select("Unde te antrenezi?", "environment", catalog.environments, p.environment)}${field("Greutatea corpului · opțional (kg)", "weight_kg", p.weight_kg ?? "", "number", 'min="30" max="250" step="0.1"')}</div><p class="fine-print">Programul de mișcare nu stabilește automat un necesar caloric.</p></div><div class="card"><div class="eyebrow">02 · TIMP ȘI ECHIPAMENT</div><div class="form-row">${field("Antrenamente pe săptămână", "frequency", p.frequency, "number", 'min="1" max="6" required')}${field("Minute disponibile pe antrenament", "minutes", p.availability?.[0]?.minutes || 45, "number", 'min="15" max="120" required')}</div><label>Zile disponibile</label>${checks(
      "days",
      Object.fromEntries(catalog.days.map((d, i) => [i, d])),
      p.availability.map((a) => String(a.weekday)),
    )}<label>Echipamentul pe care îl ai</label>${checks("equipment", catalog.equipment, p.equipment)}</div><div class="card"><div class="eyebrow">03 · PREFERINȚE</div><label>Grupe prioritare · cel mult 3</label>${checks("priorities", catalog.muscles, p.priorities)}<label>Limitări de respectat</label>${checks("limitations", catalog.limitations, p.limitations)}<details><summary>Exerciții pe care vrei să le excluzi</summary>${checks("excluded", Object.fromEntries(catalog.exercises.map((e) => [e.id, e.name])), p.excluded)}</details><p class="fine-print">Trei programe de 8 săptămâni. Tu alegi unul; jurnalul existent se păstrează.</p><button class="primary" type="submit">Arată-mi cele 3 variante →</button><p class="error" role="alert"></p></div></form>`,
  );
}
function choices() {
  page(
    `${head("Alege varianta ta.", "Toate respectă același obiectiv, aceleași zile și același echipament.", `<a href="#generate" class="ghost">Schimbă preferințele</a>`)}<div class="grid">${generation.map((g, i) => `<article class="card"><span class="pill">VARIANTA ${i + 1}</span><h2 class="section-title">${["Ritmul tău", "Un alt echilibru", "O nouă combinație"][i]}</h2><p class="muted">${g.days.map((d) => d.name).join(" · ")}<br>8 săptămâni · încălzire inclusă</p>${g.days.map((d) => `<details><summary>${d.name} · ${d.minutes} min</summary>${d.items.map((item) => `<p><strong>${escape(item.name)}</strong><br><small>${prescription(item)}</small></p>`).join("")}</details>`).join("")}${button("Aleg această variantă →", "choose", "primary", `data-index="${i}"`)}</article>`).join("")}</div><div class="notice">Diferența este în exerciții și combinații. Alegerea unui program nou păstrează istoricul programului anterior.</div>`,
  );
}
function prescription(i) {
  return `${i.sets} serii × ${i.repetitions || i.duration_seconds} ${i.duration_seconds ? "secunde" : "repetări"} · pauză ${i.rest_seconds}s`;
}
function dayCard(p, day, w) {
  const date = dateFor(p, w, day.weekday),
    log = p.logs.find((l) => l.week === w && l.weekday === day.weekday);
  return `<article class="card"><div class="day-head"><div><h3>${day.name}</h3><small>${formatDate(date)} · aproximativ ${day.minutes} min</small></div><span class="pill ${log ? "" : "soft"}">${log ? "Finalizat" : date > today() ? "Planificat" : "De înregistrat"}</span></div><div class="warmup"><strong>Încălzire · 5 minute</strong><br>${day.warmup.map((b) => escape(b.name)).join(" · ")}</div>${day.items.map((i) => `<div class="exercise"><strong>${escape(i.name)}</strong><p>${prescription(i)}${i.per_side ? " · pe fiecare parte" : ""}${p.weeks[w - 1].loads[day.weekday + ":" + i.exercise_id] ? ` · ${p.weeks[w - 1].loads[day.weekday + ":" + i.exercise_id]} kg orientativ` : ""}</p><details><summary>Cum se execută</summary>${movementMedia(i)}<p>${escape(i.instructions)}</p>${i.retired ? '<p class="fine-print">Mișcare dintr-un program anterior, retrasă din catalogul actual.</p>' : ""}</details></div>`).join("")}<div class="actions">${log ? button("Vezi înregistrarea", "show-log", "ghost", `data-id="${log.id}"`) : date <= today() ? `<a class="button" href="#workout/${p.id}/${w}/${day.weekday}">Înregistrează antrenamentul →</a>` : "<small>Înregistrezi începând cu ziua programată.</small>"}</div></article>`;
}
async function plans() {
  const p = active();
  if (!p) {
    page(
      head("Planurile mele.") +
        empty(
          "Rutina ta începe aici.",
          "Generează trei variante și păstrează-o pe cea potrivită.",
        ),
    );
    return;
  }
  const retiredIds = new Set((catalog.archived_exercises || []).map((e) => e.id));
  const retiredInProgram = p.weeks.some((week) => week.plan.days.some((day) => day.items.some((i) => retiredIds.has(i.exercise_id))));
  const catalogNotice = retiredInProgram ? '<section class="notice"><strong>Catalogul a fost actualizat.</strong><p>Programul anterior conține mișcări retrase din catalog. Jurnalul și prescripțiile originale se păstrează. Poți genera un program nou sau solicita o înlocuire pentru săptămânile viitoare.</p><a href="#generate" class="button ghost">Generează un program actualizat</a></section>' : "";
  const token = routeToken;
  const descriptions = await rpc("describe", { weeks: p.weeks });
  if (token !== routeToken) return;
  const w = (selectedWeek = Math.max(1, Math.min(8, selectedWeek))),
    prop = p.proposal;
  page(
    `${head("Programul meu.", "8 săptămâni · " + catalog.goals[p.profile.goal] + " · început pe " + formatDate(p.starts_on), '<a href="#generate" class="ghost">Program nou</a>')}${catalogNotice}${prop ? `<section class="notice"><h3>O ajustare pentru următoarele antrenamente</h3><p>Se aplică din săptămâna ${prop.effective_week}. Antrenamentele înregistrate se păstrează.</p>${prop.changes.map((c) => `<p><strong>${escape(c.exercise)}</strong><br>${escape(c.before)} → ${escape(c.after)}<br>${escape(c.reason)}</p>`).join("")}<div class="actions">${button("Accept modificările", "accept")}${button("Păstrez programul actual", "reject", "ghost")}</div></section>` : ""}<div class="week-tabs" role="tablist" aria-label="Săptămânile programului">${Array.from({ length: 8 }, (_, i) => `<button role="tab" aria-selected="${i + 1 === w}" data-action="week" data-week="${i + 1}">Săpt. ${i + 1}</button>`).join("")}</div><div class="grid two view-enter">${descriptions[
      w - 1
    ]
      .sort((a, b) =>
        dateFor(p, w, a.weekday).localeCompare(dateFor(p, w, b.weekday)),
      )
      .map((day) => dayCard(p, day, w))
      .join(
        "",
      )}</div><div class="grid two"><div class="card"><h3>Cum a fost săptămâna?</h3><p class="muted">După primul antrenament poți trimite feedback. Ajustările apar ca recomandări, cu motivul explicat.</p>${button("Completează feedbackul", "review", "ghost", `data-week="${w}"`)}</div><div class="card"><h3>Adaptăm în ritmul tău.</h3><p class="muted">După minimum 3 antrenamente, verificăm dificultatea și seriile finalizate. Poți cere și o înlocuire.</p><div class="actions">${button("Verifică recomandările", "recommend", "ghost")}${button("Înlocuiește un exercițiu", "replace", "ghost")}</div></div></div>`,
  );
}
function exerciseScreen() {
  page(
    `${head("Mișcări pe înțelesul tău.", "Instrucțiuni clare pentru cele " + catalog.exercises.length + " de exerciții din catalog.")}<div class="filter-row"><input id="exercise-search" type="search" placeholder="Caută un exercițiu…" aria-label="Caută un exercițiu"><select id="muscle-filter" aria-label="Grupa musculară"><option value="">Toate grupele</option>${Object.entries(
      catalog.muscles,
    )
      .map(([id, name]) => `<option value="${id}">${name}</option>`)
      .join(
        "",
      )}</select></div><div id="exercise-results" class="grid two"></div>`,
  );
  filterExercises();
}
function filterExercises() {
  const query = $("#exercise-search").value.toLocaleLowerCase("ro"),
    muscle = $("#muscle-filter").value;
  const rows = catalog.exercises.filter(
    (e) =>
      e.name.toLocaleLowerCase("ro").includes(query) &&
      (!muscle || e.muscle === muscle),
  );
  $("#exercise-results").innerHTML =
    rows
      .map(
        (e) =>
          `<article class="card"><span class="pill">${catalog.muscles[e.muscle]}</span><h3 class="section-title">${escape(e.name)}</h3><p class="muted">${escape(e.instructions)}</p><small>${catalog.levels[e.level]} · ${e.equipment.length ? e.equipment.map((k) => catalog.equipment[k]).join(", ") : "Fără echipament"}${e.per_side ? " · pe fiecare parte" : ""}</small><details><summary>Vezi animația</summary>${movementMedia(e)}</details></article>`,
      )
      .join("") ||
    '<p class="muted">Nu am găsit exerciții pentru acest filtru.</p>';
  mountExerciseMedia();
}
function prefsForm() {
  const prefs = data().nutrition;
  return `<form data-form="nutrition"><div class="form-row">${select("Obiectiv alimentar", "goal", nutritionGoals, prefs.goal)}${select("Stil alimentar", "diet", dietNames, prefs.diet)}</div><div class="form-row">${field("Ingrediente excluse · separate prin virgulă", "excluded", prefs.excluded, "text", 'maxlength="300" placeholder="de exemplu: ciuperci, ton"')}${field("Reper caloric zilnic · opțional", "target", prefs.target ?? "", "number", 'min="1200" max="5000" step="50" placeholder="stabilit de tine sau cu un specialist"')}</div><p class="fine-print">Programul ales stabilește zilele de antrenament; în acele zile preferăm la prânz preparate mai consistente dintre rețetele compatibile. Valorile sunt aproximative, pentru o porție din document. Meniul nu calculează necesarul tău și nu schimbă automat cantitatea ingredientelor. Excluderile caută termenii scriși în rețetă; verifică etichetele ingredientelor pentru alergeni.</p><button class="primary">Propune 3 meniuri săptămânale →</button><p class="error" role="alert"></p></form>`;
}
function recipeCard(r) {
  return `<article class="card recipe-card"><button data-action="recipe" data-id="${r.id}"><img src="${r.image}" alt="${escape(r.name)}" loading="lazy"><div class="body"><span class="pill soft">${dietNames[r.diet]}</span><h3>${escape(r.name)}</h3><div class="meta">≈ ${r.kcal} kcal / porție · ${r.minutes} min</div></div></button></article>`;
}
function menuHTML(menu) {
  return `<div class="grid two">${menu.days
    .map(
      (d, di) =>
        `<div class="card meal-day"><h3>${formatDate(d.date)} <span class="pill ${d.training ? "" : "soft"}">${d.training ? "Antrenament" : "Odihnă"}</span></h3>${d.meals
          .map((id, mi) => {
            const r = recipes.find((r) => r.id === id);
            return `<div class="meal"><img src="${r.image}" alt="" loading="lazy"><div><small>${mealNames[mi]}</small><strong><a href="#nutrition" data-action="recipe" data-id="${r.id}">${escape(r.name)}</a></strong><small>≈ ${r.kcal} kcal · ${r.minutes} min</small></div>${button("Schimbă", "swap", "ghost", `data-day="${di}" data-meal="${mi}"`)}</div>`;
          })
          .join(
            "",
          )}<p class="fine-print">Total mese: ≈ ${d.meals.reduce((sum, id) => sum + recipes.find((r) => r.id === id).kcal, 0)} kcal${menu.prefs.target ? ` · reper ales: ${menu.prefs.target} kcal. Diferență: ${d.meals.reduce((s, id) => s + recipes.find((r) => r.id === id).kcal, 0) - menu.prefs.target} kcal` : ""}. O porție pentru fiecare preparat.</p></div>`,
    )
    .join("")}</div>`;
}
function nutrition() {
  const d = data(),
    p = active(),
    menu = d.menu,
    outdated =
      menu &&
      p &&
      (menu.program_id !== p.id ||
        menu.program_version !== p.version ||
        menu.starts_on < today());
  page(
    `${head("Mănâncă bine. Simplifică săptămâna.", "Idei pentru mesele tale, cu ingrediente și preparare pas cu pas.")}<div class="card"><h2>Un meniu potrivit preferințelor tale.</h2>${p ? prefsForm() : '<p class="muted">Poți explora rețetele acum. Pentru meniul legat de zilele de antrenament, alege întâi un program.</p><a class="button" href="#generate">Alege programul →</a>'}</div>${outdated ? '<div class="notice section-title">Programul sau perioada meniului s-a schimbat. Poți propune un meniu nou; tu alegi dacă îl păstrezi.</div>' : ""}${menus.length ? `<h2 class="section-title">Trei propuneri. Tu alegi.</h2><div class="grid">${menus.map((m, i) => `<div class="card"><span class="pill">MENIU ${i + 1}</span><div class="menu-preview">${m.days[0].meals.map((id) => `<img src="${recipes.find((r) => r.id === id).image}" alt="">`).join("")}</div><h3>7 zile · 21 de mese</h3><p class="muted">${dietNames[m.prefs.diet]} · ${nutritionGoals[m.prefs.goal]}</p><p class="fine-print">Zilele de antrenament sunt preluate din programul ales. Schimbarea preferințelor nu modifică meniul curent.</p><div class="actions">${button("Vezi cele 7 zile", "preview-menu", "ghost", `data-index="${i}"`)}${button("Aleg meniul", "choose-menu", "primary", `data-index="${i}"`)}</div></div>`).join("")}</div>` : ""}${menu ? `<div class="section-title row"><h2>Meniul tău · ${formatDate(menu.starts_on)}</h2><span class="pill">7 zile · 3 mese/zi</span></div>${menuHTML(menu)}` : ""}<h2 class="section-title">Toate rețetele</h2><div class="filter-row"><input id="recipe-search" type="search" placeholder="Caută o rețetă sau un ingredient…" aria-label="Caută o rețetă"><select id="diet-filter" aria-label="Stil alimentar"><option value="">Toate rețetele</option>${Object.entries(
      dietNames,
    )
      .map(([id, n]) => `<option value="${id}">${n}</option>`)
      .join(
        "",
      )}</select></div><div id="recipe-results" class="grid recipe-grid"></div>`,
  );
  filterRecipes();
}
function filterRecipes() {
  const query = $("#recipe-search").value.toLocaleLowerCase("ro"),
    diet = $("#diet-filter").value;
  const rows = recipes.filter(
    (r) =>
      (r.name + " " + r.ingredients).toLocaleLowerCase("ro").includes(query) &&
      (!diet || r.diet === diet),
  );
  $("#recipe-results").innerHTML =
    rows.map(recipeCard).join("") ||
    '<p class="muted">Nu am găsit rețete pentru acest filtru.</p>';
}
function showRecipe(id) {
  const r = recipes.find((r) => r.id === Number(id));
  modal(
    `<article class="recipe-detail"><img src="${r.image}" alt="${escape(r.name)}"><span class="pill">${dietNames[r.diet]}</span><h2 class="section-title">${escape(r.name)}</h2><p class="muted">≈ ${r.kcal} kcal / porție · ${r.minutes} min</p><h3>Ingrediente · 1 porție</h3><p>${escape(r.ingredients)}</p><h3>Preparare</h3><p>${escape(r.preparation)}</p><p class="fine-print">Rețetă și fotografie din Retete_fitness.docx. Calorii aproximative. Pentru preparatele care se răcesc sau se hidratează, timpul complet este descris în instrucțiuni.</p></article>`,
  );
}
function progress() {
  const legacy = data().legacy_progress || [];
  const programs = data().programs,
    logs = programs
      .flatMap((p) => p.logs.map((l) => ({ ...l, program: p.name })))
      .sort((a, b) => a.data.performed_on.localeCompare(b.data.performed_on)),
    weights = logs.filter((l) => l.data.weight_kg !== null);
  const minutes = logs.reduce((s, l) => s + l.data.duration_minutes, 0);
  let chart = "";
  if (weights.length) {
    const vals = weights.map((l) => l.data.weight_kg),
      low = Math.min(...vals) - 1,
      high = Math.max(...vals) + 1;
    const points = weights.map((l, i) => [
      30 + (i * 540) / Math.max(1, weights.length - 1),
      140 - (110 * (l.data.weight_kg - low)) / (high - low),
    ]);
    chart = `<div class="card"><h3>Greutatea corpului · kg</h3><svg class="chart" viewBox="0 0 600 180" role="img" aria-label="Măsurători reale ale greutății"><polyline points="${points.map((p) => p.join(",")).join(" ")}"/>${points.map(([x, y], i) => `<circle cx="${x}" cy="${y}" r="4"><title>${weights[i].data.performed_on}: ${vals[i]} kg</title></circle>`).join("")}<text x="20" y="175" fill="currentColor" font-size="11">${formatDate(weights[0].data.performed_on)}</text><text x="480" y="175" fill="currentColor" font-size="11">${formatDate(weights.at(-1).data.performed_on)}</text></svg></div>`;
  }
  page(
    `${head("Fiecare antrenament contează.", "Jurnalul tău, din datele pe care le-ai înregistrat.")}<div class="grid stats"><div class="card"><strong>${logs.length}</strong><p>Antrenamente</p></div><div class="card"><strong>${minutes}</strong><p>Minute de mișcare</p></div><div class="card"><strong>${programs.length}</strong><p>Programe alese</p></div></div>${chart}<h2 class="section-title">Istoricul antrenamentelor</h2>${
      logs.length
        ? `<div class="timeline">${logs
            .toReversed()
            .map(
              (l) =>
                `<article class="card"><div><strong>${formatDate(l.data.performed_on)} · ${catalog.days[l.weekday]}</strong><small>Săpt. ${l.week} · ${l.data.duration_minutes} minute · ${l.data.exercises.filter((e) => !e.skipped).length} exerciții efectuate</small></div>${button("Vezi detaliile", "show-log", "ghost", `data-id="${l.id}"`)}</article>`,
            )
            .join("")}</div>`
        : empty(
            "Primul pas se va vedea aici.",
            "După antrenament, notează seriile, repetările, greutatea și dificultatea.",
            "#plans",
          )
    }${legacy.length ? `<h2 class="section-title">Înregistrări din versiunea veche</h2><div class="timeline">${legacy.map((r) => `<article class="card"><div><strong>${formatDate(r.performed_on)}</strong><small>${r.data.duration_minutes || 0} minute${r.data.weight_kg ? " · " + r.data.weight_kg + " kg" : ""}</small><p class="muted">${escape(r.data.notes || "")}</p></div></article>`).join("")}</div>` : ""}`,
  );
}
async function workoutForm(pid, week, weekday) {
  const p = data().programs.find((p) => p.id === pid);
  if (!p || pid !== data().active_program)
    throw Error("Alege programul activ.");
  week = Number(week);
  weekday = Number(weekday);
  if (!Number.isInteger(week) || week < 1 || week > 8)
    throw Error("Săptămână inexistentă.");
  const day = p.weeks[week - 1].plan.days.find((d) => d.weekday === weekday);
  if (!day || dateFor(p, week, weekday) > today())
    throw Error("Acest antrenament nu poate fi înregistrat încă.");
  if (p.logs.some((l) => l.week === week && l.weekday === weekday))
    throw Error("Antrenamentul este deja înregistrat.");
  page(
    `${head("Cum a fost antrenamentul?", "Săpt. " + week + " · " + catalog.days[weekday] + " · " + formatDate(dateFor(p, week, weekday)), `<a href="#plans" class="ghost">Înapoi</a>`)}<form data-form="log" data-program="${pid}" data-week="${week}" data-weekday="${weekday}" class="stack"><div class="card"><div class="form-row">${field("Data", "performed_on", today(), "date", `required min="${dateFor(p, week, weekday)}" max="${today()}"`)}${field("Durata · minute", "duration_minutes", 45, "number", 'required min="1" max="300"')}</div>${field("Greutatea corpului · opțional (kg)", "weight_kg", "", "number", 'min="30" max="250" step="0.1"')}</div>${day.items
      .map((item, index) => {
        const ex = exerciseById(item.exercise_id),
          load = p.weeks[week - 1].loads[weekday + ":" + ex.id] ?? "";
        return `<section class="card log-exercise" data-exercise="${ex.id}" data-index="${index}"><div class="day-head"><div><h3>${escape(ex.name)}</h3><p class="muted">${prescription(item)}</p></div></div><details><summary>Cum se execută</summary>${movementMedia(ex)}<p>${escape(ex.instructions)}</p></details><label class="inline-check"><input type="checkbox" name="skip_${index}">Am omis acest exercițiu</label><div class="set-row set-head"><span>Seria</span><span>${ex.timed ? "Secunde" : "Repetări"}</span><span>${ex.equipment.length ? "Greutate · kg" : "Fără greutate externă"}</span><span>✓</span></div><div data-sets="${index}">${Array.from({ length: item.sets }, (_, si) => setRow(index, si, ex, item, load)).join("")}</div>${button("＋ Serie", "add-set", "ghost", `data-index="${index}" data-id="${ex.id}"`)}<div class="divider"></div><div class="form-row">${field("Dificultate · 1 foarte ușor, 10 maxim", "difficulty_" + index, 6, "number", 'min="1" max="10"')}${field("Observații pentru exercițiu", "notes_" + index, "", "text", 'maxlength="500"')}</div></section>`;
      })
      .join(
        "",
      )}<div class="card"><label>Observații generale<textarea name="notes" maxlength="1000" placeholder="Cum te-ai simțit?"></textarea></label><button class="primary">Salvează antrenamentul →</button><p class="error" role="alert"></p></div></form>`,
  );
}
function setRow(index, si, ex, item, load = "") {
  return `<div class="set-row"><span>${si + 1}</span><input aria-label="${ex.timed ? "Secunde" : "Repetări"}, seria ${si + 1}" name="amount_${index}_${si}" type="number" min="1" max="${ex.timed ? 600 : 100}" value="${item.repetitions || item.duration_seconds}"><input aria-label="Greutate, seria ${si + 1}" name="load_${index}_${si}" type="number" min="0" max="500" step="0.25" value="${load}" ${ex.equipment.length ? "" : 'disabled placeholder="—"'}><input type="checkbox" aria-label="Seria ${si + 1} efectuată" name="done_${index}_${si}" checked></div>`;
}
function showLog(id) {
  const log = data()
    .programs.flatMap((p) => p.logs)
    .find((l) => l.id === id);
  if (!log) throw Error("Înregistrare inexistentă.");
  modal(
    `<h2>Antrenament · ${formatDate(log.data.performed_on)}</h2><p class="muted">${log.data.duration_minutes} minute${log.data.weight_kg ? " · corp: " + log.data.weight_kg + " kg" : ""}</p>${log.data.exercises.map((e) => `<div class="exercise"><strong>${escape(exerciseById(e.exercise_id).name)}</strong>${e.skipped ? "<p>Exercițiu omis.</p>" : `<p>Dificultate: ${e.difficulty}/10</p>${e.sets.map((s, i) => `<p>Seria ${i + 1}: ${s.repetitions || s.duration_seconds} ${s.duration_seconds ? "sec" : "rep"}${s.load_kg != null ? " · " + s.load_kg + " kg" : ""}</p>`).join("")}`}<p>${escape(e.notes)}</p></div>`).join("")}<p>${escape(log.data.notes)}</p><p class="fine-print">Păstrat cu prescripția originală, versiunea ${log.version}.</p>`,
  );
}
function reviewForm(week) {
  const p = active(),
    old = p.reviews.find((r) => r.week === week)?.data;
  modal(
    `<h2>Feedback · săptămâna ${week}</h2><form data-form="review" data-week="${week}">${select("Cât de mulțumit ești?", "satisfaction", { 1: "1 · Deloc", 2: "2", 3: "3 · Acceptabil", 4: "4", 5: "5 · Foarte mulțumit" }, old?.satisfaction || 4)}${select("Cum ai simțit volumul?", "workload", { easy: "Ușor", right: "Potrivit", hard: "Prea greu" }, old?.workload || "right")}<label class="inline-check"><input type="checkbox" name="time_fit" ${old?.time_fit === false ? "" : "checked"}>M-am încadrat în timpul disponibil</label><label>Ce ai schimba?<textarea name="notes" maxlength="1000">${escape(old?.notes || "")}</textarea></label><button class="primary">Salvează feedbackul</button><p class="error" role="alert"></p></form>`,
  );
}
function settings() {
  page(
    `${head("Preferințele tale.", "Profil local, fără cont online.")}<div class="grid two"><div class="card"><h2>Date care rămân cu tine.</h2><p class="muted">Exportă periodic o copie de siguranță. O poți importa pe alt telefon sau calculator folosind PIN-ul profilului.</p>${button("Exportă profilul", "export")}${button("Importă o copie", "import", "ghost")}${button("Importă din versiunea veche", "legacy", "ghost")}<p class="fine-print">Copia conține programul, meniul și jurnalul, criptate. Nu există sincronizare automată.</p></div><div class="card"><h2>PIN de acces</h2><form data-form="pin">${field("PIN actual", "old", "", "password", 'required inputmode="numeric" pattern="[0-9]{6}" maxlength="6"')}${field("PIN nou · 6 cifre", "pin", "", "password", 'required inputmode="numeric" pattern="[0-9]{6}" maxlength="6"')}${field("Repetă PIN-ul nou", "repeat", "", "password", 'required inputmode="numeric" pattern="[0-9]{6}" maxlength="6"')}<button class="ghost">Schimbă PIN-ul</button><p class="error" role="alert"></p></form></div></div><div class="card"><h2>Schimbă profilul</h2><p class="muted">Până la 4 profiluri pe dispozitiv, fiecare cu propriul PIN, program și istoric.</p>${button("Blochează și alege alt profil", "lock", "ghost")}</div>`,
  );
}
async function render() {
  const token = ++routeToken;
  header();
  mobileNavigation.close();
  const route = location.hash.slice(1) || "home";
  $("#navigation").innerHTML = navItems
    .map(
      ([id, name]) =>
        `<a href="#${id}" class="${route.split("/")[0] === id ? "active" : ""}"><span>${name}</span></a>`,
    )
    .join("");
  mobileNavigation.updateLinks($("#navigation").innerHTML);
  if (!data()) {
    await profileScreen();
    return;
  }
  if (!catalog) {
    loading("Pornim calculele locale…");
    catalog = await rpc("catalog");
  }
  if (token !== routeToken) return;
  if (!recipes) recipes = await (await fetch("recipes.json")).json();
  if (token !== routeToken) return;
  if (route === "profiles") {
    await profileScreen();
    return;
  }
  if (route === "home") home();
  else if (route === "generate") generateForm();
  else if (route === "choices") generation.length ? choices() : generateForm();
  else if (route === "plans") await plans();
  else if (route === "exercises") exerciseScreen();
  else if (route === "nutrition") nutrition();
  else if (route === "progress") progress();
  else if (route === "settings") settings();
  else if (route.startsWith("workout/"))
    await workoutForm(...route.split("/").slice(1));
  else home();
}
window.addEventListener("hashchange", () =>
  render().catch((e) => {
    page(
      head("Nu putem deschide această pagină.") +
        `<div class="notice">${escape(errorText(e))}</div><a class="button" href="#home">Acasă</a>`,
    );
  }),
);
document.addEventListener("input", (e) => {
  if (["exercise-search", "muscle-filter"].includes(e.target.id))
    filterExercises();
  if (["recipe-search", "diet-filter"].includes(e.target.id)) filterRecipes();
});
document.addEventListener("change", (e) => {
  if (["muscle-filter"].includes(e.target.id)) filterExercises();
  if (["diet-filter"].includes(e.target.id)) filterRecipes();
  if (e.target.name?.startsWith("skip_")) {
    const section = e.target.closest(".log-exercise");
    section
      .querySelectorAll("input:not([type=checkbox]), input[name^=done_],button")
      .forEach((el) => {
        el.disabled =
          e.target.checked ||
          (el.name?.startsWith("load_") &&
            !exerciseById(section.dataset.exercise).equipment.length);
      });
  }
});
async function recommend(ids = []) {
  const p = active();
  const proposal = await rpc("propose", {
    program: p,
    profile: data().profile,
    today: today(),
    replace_ids: ids,
  });
  const d = copy(data());
  active(d).proposal = proposal;
  await persist(d);
  toast("Recomandarea este gata. Tu decizi dacă o accepți.");
  await render();
}
async function exportBackup() {
  const text = store.backup(),
    filename =
      "GetFit-" +
      store.current().row.name.replace(/[^\p{L}\p{N}_-]/gu, "_") +
      "-" +
      today() +
      ".getfit";
  if (window.GetFitAndroid) {
    window.GetFitAndroid.exportBackup(filename, text);
    return;
  }
  const blob = new Blob([text], { type: "application/json" }),
    url = URL.createObjectURL(blob),
    a = document.createElement("a");
  a.href = url;
  a.download = filename;
  document.body.append(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 30000);
  toast("Copia de siguranță a fost pregătită.");
}
function legacyForm() {
  modal(
    `<h2>Profil din versiunea veche</h2><p class="muted">Folosește fișierul JSON creat cu export_legacy.py din baza ta veche. Alege contul și stabilește un PIN nou.</p><form data-form="legacy"><label>Export GetFit vechi<input type="file" name="file" accept=".json" required></label><label>E-mailul contului din export<input name="email" type="email" required></label>${field("PIN nou · 6 cifre", "pin", "", "password", 'required inputmode="numeric" pattern="[0-9]{6}" maxlength="6"')}${field("Repetă PIN-ul", "repeat", "", "password", 'required inputmode="numeric" pattern="[0-9]{6}" maxlength="6"')}<button class="primary">Importă profilul vechi</button><p class="error" role="alert"></p></form>`,
  );
}
function importForm() {
  modal(
    `<h2>Importă un profil</h2><p class="muted">Alege copia .getfit și PIN-ul cu care a fost exportată. Se creează un profil separat, fără a înlocui date existente.</p><form data-form="import"><label>Copia de siguranță<input type="file" name="file" accept=".getfit,.json,application/json" required></label>${field("PIN-ul copiei · 6 cifre", "pin", "", "password", 'required inputmode="numeric" pattern="[0-9]{6}" maxlength="6"')}<button class="primary">Importă profilul</button><p class="error" role="alert"></p></form>`,
  );
}
document.addEventListener("click", async (e) => {
  const target = e.target.closest("[data-action]");
  if (!target) return;
  e.preventDefault();
  const action = target.dataset.action;
  if (busy) return toast("Așteaptă finalizarea operației.");
  try {
    if (action === "new-profile") {
      profileForm();
      return;
    }
    if (action === "unlock") {
      unlockForm(target.dataset.id, target.dataset.name);
      return;
    }
    if (action === "lock") {
      $("#profile-button").click();
      return;
    }
    if (action === "legacy") {
      legacyForm();
      return;
    }
    if (action === "import") {
      importForm();
      return;
    }
    if (action === "recipe") {
      showRecipe(target.dataset.id);
      return;
    }
    if (action === "show-log") {
      showLog(target.dataset.id);
      return;
    }
    if (action === "export") {
      await exportBackup();
      return;
    }
    if (action === "week") {
      selectedWeek = Number(target.dataset.week);
      await plans();
      return;
    }
    if (action === "review") {
      reviewForm(Number(target.dataset.week));
      return;
    }
    if (action === "add-set") {
      const index = Number(target.dataset.index),
        rows = $(`[data-sets="${index}"]`),
        count = rows.children.length;
      if (count >= 10) return toast("Cel mult 10 serii pentru un exercițiu.");
      const ex = exerciseById(target.dataset.id),
        p = active(),
        form = target.closest("form"),
        item = p.weeks[Number(form.dataset.week) - 1].plan.days
          .find((d) => d.weekday === Number(form.dataset.weekday))
          .items.find((i) => i.exercise_id === ex.id);
      rows.insertAdjacentHTML("beforeend", setRow(index, count, ex, item));
      return;
    }
    if (action === "replace") {
      const p = active(),
        ids = [
          ...new Set(
            p.weeks.flatMap((w) =>
              w.plan.days.flatMap((d) => d.items.map((i) => i.exercise_id)),
            ),
          ),
        ];
      modal(
        `<h2>O altă mișcare, același obiectiv.</h2><p class="muted">Căutăm o alternativă compatibilă pentru săptămânile viitoare. Vei vedea propunerea înainte de a o accepta.</p><form data-form="replace">${select("Exercițiul de înlocuit", "id", Object.fromEntries(ids.map((id) => [id, exerciseById(id).name])), ids[0])}<button class="primary">Caută o alternativă</button><p class="error" role="alert"></p></form>`,
      );
      return;
    }
    if (action === "preview-menu") {
      const menu = menus[Number(target.dataset.index)];
      modal(
        `<h2>Propunere pentru 7 zile</h2>${menu.days.map((d) => `<div class="exercise"><strong>${formatDate(d.date)} · ${d.training ? "Antrenament" : "Odihnă"}</strong>${d.meals.map((id, mi) => `<p>${mealNames[mi]}: ${escape(recipes.find((r) => r.id === id).name)}</p>`).join("")}</div>`).join("")}`,
      );
      return;
    }
    if (action === "swap") {
      const menu = data().menu,
        di = Number(target.dataset.day),
        mi = Number(target.dataset.meal);
      if (menu.days[di].date < today())
        throw Error(
          "Mesele din zilele trecute rămân în istoric. Propune un meniu nou.",
        );
      const options = replacements(
        recipes,
        menu.prefs,
        mi,
        menu.days[di].meals[mi],
      );
      modal(
        `<h2>Ce preferi în schimb?</h2><form data-form="swap" data-day="${di}" data-meal="${mi}">${select("Preparat", "id", Object.fromEntries(options.map((r) => [r.id, r.name + " · ≈ " + r.kcal + " kcal"])), options[0]?.id)}<button class="primary" ${options.length ? "" : "disabled"}>Accept înlocuirea</button><p class="error" role="alert"></p></form>`,
      );
      return;
    }
    busy = true;
    target.disabled = true;
    if (action === "choose") {
      const choice = generation[Number(target.dataset.index)],
        d = copy(data());
      const p = await rpc("start", {
        profile: d.profile,
        plan: choice.plan,
        today: today(),
        id: uid(),
      });
      d.programs.push(p);
      d.active_program = p.id;
      await persist(d);
      generation = [];
      menus = [];
      selectedWeek = 1;
      location.hash = "#plans";
      toast("Program ales. Urmează-l în ritmul tău.");
    } else if (action === "recommend") await recommend();
    else if (action === "accept") {
      const d = copy(data()),
        p = active(d);
      const updated = await rpc("accept", {
        program: p,
        profile: d.profile,
        today: today(),
      });
      d.programs[d.programs.findIndex((x) => x.id === p.id)] = updated;
      await persist(d);
      await render();
      toast(
        "Modificările au fost acceptate pentru săptămânile viitoare. Verifică și meniul alimentar.",
      );
    } else if (action === "reject") {
      const d = copy(data());
      active(d).proposal = null;
      await persist(d);
      await render();
      toast("Programul actual a fost păstrat.");
    } else if (action === "choose-menu") {
      const d = copy(data()),
        menu = menus[Number(target.dataset.index)];
      if (
        menu.program_id !== d.active_program ||
        menu.program_version !== active(d).version
      )
        throw Error("Programul s-a schimbat. Propune meniuri noi.");
      if (d.menu) d.archivedMenus.push(d.menu);
      d.menu = menu;
      d.nutrition = copy(menu.prefs);
      await persist(d);
      menus = [];
      nutrition();
      toast("Meniul a fost ales. Poți înlocui preparatele.");
    }
  } catch (err) {
    toast(errorText(err));
  } finally {
    busy = false;
    target.disabled = false;
  }
});
document.addEventListener("submit", async (e) => {
  const form = e.target.closest("form[data-form]");
  if (!form) return;
  e.preventDefault();
  if (busy) return;
  busy = true;
  const submit = form.querySelector("button[type=submit],button:not([type])");
  if (submit) submit.disabled = true;
  const f = new FormData(form),
    kind = form.dataset.form;
  try {
    if (kind === "create-profile") {
      if (f.get("pin") !== f.get("repeat"))
        throw Error("PIN-urile nu coincid.");
      const d = initialData();
      d.profile = await rpc("profile", {});
      await store.createProfile(f.get("name"), f.get("pin"), d);
      catalog ??= await rpc("catalog");
      dialog.close();
      location.hash = "#generate";
      await render();
    } else if (kind === "unlock") {
      await store.unlock(form.dataset.id, f.get("pin"));
      theme(data().theme || "light");
      dialog.close();
      location.hash = "#home";
      await render();
    } else if (kind === "generate") {
      const old = data().profile;
      const profile = await rpc("profile", {
        ...old,
        goal: f.get("goal"),
        level: Number(f.get("level")),
        age: Number(f.get("age")),
        height_cm: Number(f.get("height_cm")),
        weight_kg: f.get("weight_kg") ? Number(f.get("weight_kg")) : null,
        frequency: Number(f.get("frequency")),
        environment: f.get("environment"),
        availability: f.getAll("days").map((day) => ({
          weekday: Number(day),
          minutes: Number(f.get("minutes")),
        })),
        equipment: f.getAll("equipment"),
        priorities: f.getAll("priorities"),
        limitations: f.getAll("limitations"),
        excluded: f.getAll("excluded"),
        preferred: old.preferred.filter(
          (id) => !f.getAll("excluded").includes(id),
        ),
      });
      const d = copy(data());
      d.profile = profile;
      await persist(d);
      loading("Construim trei variante pe acest dispozitiv…");
      generation = await rpc("generate", {
        profile,
        seed: crypto.getRandomValues(new Uint32Array(1))[0] % 2147483647,
      });
      location.hash = "#choices";
      choices();
    } else if (kind === "nutrition") {
      const prefs = {
        goal: f.get("goal"),
        diet: f.get("diet"),
        excluded: f.get("excluded").trim(),
        target: f.get("target") ? Number(f.get("target")) : null,
      };
      const p = active();
      menus = [0, 1, 2].map((i) =>
        buildMenu(recipes, prefs, p, today(), Date.now() % 2147483647, i),
      );
      nutrition();
      toast(
        "Trei meniuri pregătite. Preferințele se salvează când alegi unul.",
      );
    } else if (kind === "log") {
      const p = active(),
        week = Number(form.dataset.week),
        weekday = Number(form.dataset.weekday),
        day = p.weeks[week - 1].plan.days.find((d) => d.weekday === weekday);
      const exercises = day.items.map((item, i) => {
        const skipped = f.get("skip_" + i) === "on",
          ex = exerciseById(item.exercise_id),
          sets = [];
        if (!skipped) {
          for (let si = 0; si < 10; si++) {
            if (f.get(`done_${i}_${si}`) !== "on") continue;
            const n = Number(f.get(`amount_${i}_${si}`)),
              load = f.get(`load_${i}_${si}`);
            sets.push({
              repetitions: ex.timed ? null : n,
              duration_seconds: ex.timed ? n : null,
              load_kg: load ? Number(load) : null,
            });
          }
        }
        return {
          exercise_id: ex.id,
          skipped,
          difficulty: skipped ? null : Number(f.get("difficulty_" + i)),
          sets,
          notes: f.get("notes_" + i) || "",
        };
      });
      const log = await rpc("log", {
        program: p,
        week,
        weekday,
        today: today(),
        id: uid(),
        data: {
          performed_on: f.get("performed_on"),
          duration_minutes: Number(f.get("duration_minutes")),
          weight_kg: f.get("weight_kg") ? Number(f.get("weight_kg")) : null,
          notes: f.get("notes"),
          exercises,
        },
      });
      const d = copy(data());
      active(d).logs.push(log);
      active(d).proposal = null;
      await persist(d);
      try {
        const prop = await rpc("propose", {
          program: active(),
          profile: data().profile,
          today: today(),
        });
        const updated = copy(data());
        active(updated).proposal = prop;
        await persist(updated);
      } catch {}
      location.hash = "#plans";
      toast("Antrenament salvat. Bravo pentru consecvență!");
    } else if (kind === "review") {
      const week = Number(form.dataset.week),
        review = await rpc("review", {
          program: active(),
          week,
          data: {
            satisfaction: Number(f.get("satisfaction")),
            workload: f.get("workload"),
            time_fit: f.get("time_fit") === "on",
            notes: f.get("notes"),
            replace_ids: [],
          },
        });
      const d = copy(data()),
        p = active(d);
      p.reviews = p.reviews.filter((r) => r.week !== week);
      p.reviews.push(review);
      p.proposal = null;
      await persist(d);
      dialog.close();
      toast("Feedback salvat. Verificăm dacă putem propune o ajustare.");
      try {
        await recommend();
      } catch {
        await render();
      }
    } else if (kind === "replace") {
      await recommend([f.get("id")]);
      dialog.close();
    } else if (kind === "swap") {
      const d = copy(data()),
        menu = d.menu,
        di = Number(form.dataset.day),
        mi = Number(form.dataset.meal),
        id = Number(f.get("id"));
      if (
        !replacements(recipes, menu.prefs, mi, menu.days[di].meals[mi]).some(
          (r) => r.id === id,
        )
      )
        throw Error("Preparatul nu este compatibil.");
      d.archivedMenus.push(copy(menu));
      menu.days[di].meals[mi] = id;
      await persist(d);
      dialog.close();
      nutrition();
      toast("Preparat înlocuit. Totalul caloric a fost actualizat.");
    } else if (kind === "pin") {
      if (f.get("pin") !== f.get("repeat"))
        throw Error("PIN-urile nu coincid.");
      await store.changePin(f.get("old"), f.get("pin"));
      form.reset();
      toast(
        "PIN schimbat. Exportă o copie nouă; copiile vechi păstrează PIN-ul vechi.",
      );
    } else if (kind === "legacy") {
      if (f.get("pin") !== f.get("repeat"))
        throw Error("PIN-urile nu coincid.");
      const file = f.get("file");
      if (file.size > 20000000) throw Error("Fișier prea mare.");
      const transfer = JSON.parse(await file.text());
      if (
        transfer.format !== "getfit-legacy-transfer" ||
        transfer.version !== 1 ||
        !Array.isArray(transfer.profiles)
      )
        throw Error("Alege un export GetFit vechi compatibil.");
      const row = transfer.profiles.find(
        (p) => p.label.toLowerCase() === f.get("email").trim().toLowerCase(),
      );
      if (!row) throw Error("Contul nu există în acest export.");
      row.data.profile = await rpc("profile", row.data.profile);
      await store.createProfile(row.name, f.get("pin"), row.data);
      dialog.close();
      location.hash = "#home";
      await render();
      toast(
        "Profil vechi importat. Baza SQLite originală nu a fost modificată.",
      );
    } else if (kind === "import") {
      const file = f.get("file");
      if (file.size > 20000000) throw Error("Fișier prea mare.");
      await store.importProfile(await file.text(), f.get("pin"));
      dialog.close();
      location.hash = "#home";
      await render();
      toast("Profil importat. Datele existente au fost păstrate.");
    }
  } catch (err) {
    if (form.isConnected) formError(form, err);
    else {
      toast(errorText(err));
      await render();
    }
  } finally {
    busy = false;
    if (submit) submit.disabled = false;
  }
});
let lastActivity = Date.now();
for (const event of ["pointerdown", "keydown"])
  window.addEventListener(event, () => (lastActivity = Date.now()));
setInterval(() => {
  if (data() && !busy && Date.now() - lastActivity > 15 * 60 * 1000) {
    store.lock();
    generation = [];
    menus = [];
    dialog.close();
    header();
    location.hash = "#profiles";
    render();
    toast("Profil blocat după 15 minute de inactivitate.");
  }
}, 30000);
window.addEventListener("pagehide", () => store.lock());
const initialView = render().catch((e) => {
  page(
    `<div class="card"><h2>Nu am putut porni GetFit.</h2><p class="error">${escape(errorText(e))}</p><p>Închide aplicația și deschide-o din nou. Datele rămân pe dispozitiv.</p></div>`,
  );
});

finishStartup(initialView);
