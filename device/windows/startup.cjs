/** Aplicația offline păstrează IndexedDB; dezactivează doar cache-urile pe disc. */
function prepareCache(app) {
  // Comutatoare Electron/Chromium aplicate înainte de inițializarea sesiunii.
  app.commandLine.appendSwitch("disable-http-cache");
  app.commandLine.appendSwitch("disable-gpu-shader-disk-cache");
}

function startPrimary(app, boot) {
  if (!app.requestSingleInstanceLock()) {
    app.quit();
    return false;
  }
  prepareCache(app);
  boot();
  return true;
}

module.exports = { prepareCache, startPrimary };
