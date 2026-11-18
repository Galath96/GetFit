const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const vm = require("node:vm");
const startup = require("../windows/startup.cjs");

function application(primary = true) {
  const calls = [];
  return {
    calls,
    commandLine: { appendSwitch: (...args) => calls.push(["switch", ...args]) },
    getPath() {
      assert.fail(
        "Pornirea nu trebuie să mute sau să sondeze datele profilurilor",
      );
    },
    setPath() {
      assert.fail("userData/sessionData nu trebuie mutate");
    },
    requestSingleInstanceLock() {
      calls.push(["lock"]);
      return primary;
    },
    quit() {
      calls.push(["quit"]);
    },
  };
}

test("a secondary instance quits before boot or session initialization", () => {
  const app = application(false);
  assert.equal(
    startup.startPrimary(app, () =>
      assert.fail("A doua instanță nu trebuie să creeze fereastra"),
    ),
    false,
  );
  assert.deepEqual(app.calls, [["lock"], ["quit"]]);
});

test("primary startup disables both disk caches before boot and preserves existing profiles", (t) => {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), "getfit-startup-test-"));
  t.after(() => fs.rmSync(root, { recursive: true, force: true }));
  const profile = path.join(root, "IndexedDB");
  fs.mkdirSync(profile);
  fs.writeFileSync(
    path.join(profile, "existing-profile"),
    "encrypted-profile-sentinel",
  );
  const cache = path.join(root, "GPUCache");
  fs.mkdirSync(cache);
  fs.writeFileSync(path.join(cache, "locked"), "old-cache");
  const app = application();
  let booted = false;
  assert.equal(
    startup.startPrimary(app, () => {
      booted = true;
      assert.deepEqual(app.calls, [
        ["lock"],
        ["switch", "disable-http-cache"],
        ["switch", "disable-gpu-shader-disk-cache"],
      ]);
    }),
    true,
  );
  assert.equal(booted, true);
  assert.equal(
    fs.readFileSync(path.join(profile, "existing-profile"), "utf8"),
    "encrypted-profile-sentinel",
  );
  assert.equal(
    fs.readFileSync(path.join(cache, "locked"), "utf8"),
    "old-cache",
  );
  assert.deepEqual(fs.readdirSync(root).sort(), ["GPUCache", "IndexedDB"]);
});

function entrypoint(primary) {
  const app = application(primary);
  app.setName = (name) => app.calls.push(["name", name]);
  app.on = () => {};
  app.whenReady = () => {
    app.calls.push(["whenReady"]);
    return { then: () => {} };
  };
  const protocol = {
    registerSchemesAsPrivileged() {
      app.calls.push(["protocol"]);
    },
  };
  vm.runInNewContext(
    fs.readFileSync(path.join(__dirname, "../windows/main.cjs"), "utf8"),
    {
      require(name) {
        if (name === "electron")
          return {
            app,
            protocol,
            net: {},
            session: {},
            BrowserWindow: class {
              constructor() {
                assert.fail("Fereastră prematură");
              }
            },
          };
        if (name === "./startup.cjs") return startup;
        return require(name);
      },
      __dirname: path.join(__dirname, "../windows"),
    },
  );
  return app.calls;
}

test("the real main entrypoint does not register Chromium startup for a secondary instance", () => {
  assert.deepEqual(entrypoint(false), [["name", "GetFit"], ["lock"], ["quit"]]);
});

test("the real main entrypoint applies cache switches before protocol and app readiness", () => {
  assert.deepEqual(entrypoint(true), [
    ["name", "GetFit"],
    ["lock"],
    ["switch", "disable-http-cache"],
    ["switch", "disable-gpu-shader-disk-cache"],
    ["protocol"],
    ["whenReady"],
  ]);
});
