const { app, BrowserWindow, protocol, net, session } = require("electron");
const path = require("node:path"),
  { pathToFileURL } = require("node:url");
const { startPrimary } = require("./startup.cjs");
app.setName("GetFit");
startPrimary(app, () => {
  protocol.registerSchemesAsPrivileged([
    {
      scheme: "getfit",
      privileges: {
        standard: true,
        secure: true,
        supportFetchAPI: true,
        corsEnabled: true,
        stream: true,
      },
    },
  ]);
  let window;
  app.on("second-instance", () => {
    if (window) {
      if (window.isMinimized()) window.restore();
      window.focus();
    }
  });
  app.whenReady().then(() => {
    const root = path.resolve(__dirname, "web");
    protocol.handle("getfit", (request) => {
      const url = new URL(request.url);
      let name;
      try {
        name = decodeURIComponent(url.pathname);
      } catch {
        return new Response("Cale nevalidă", { status: 400 });
      }
      const file = path.resolve(root, "." + name);
      if (url.hostname !== "app" || !file.startsWith(root + path.sep))
        return new Response("Acces refuzat", { status: 403 });
      return net.fetch(pathToFileURL(file).toString(), { headers: request.headers });
    });
    session.defaultSession.setPermissionRequestHandler(
      (_wc, _permission, callback) => callback(false),
    );
    session.defaultSession.webRequest.onBeforeRequest(
      { urls: ["http://*/*", "https://*/*"] },
      (_d, callback) => callback({ cancel: true }),
    );
    window = new BrowserWindow({
      width: 1340,
      height: 900,
      minWidth: 390,
      minHeight: 650,
      title: "GetFit",
      show: false,
      icon: path.join(__dirname, "web", "app.ico"),
      backgroundColor: "#FFFFFF",
      autoHideMenuBar: true,
      webPreferences: {
        nodeIntegration: false,
        contextIsolation: true,
        sandbox: true,
        webSecurity: true,
        devTools: false,
      },
    });
    window.webContents.setWindowOpenHandler(() => ({ action: "deny" }));
    window.webContents.on("will-navigate", (event, url) => {
      if (!url.startsWith("getfit://app/")) event.preventDefault();
    });
    session.defaultSession.on("will-download", (_event, item) => {
      if (!item.getFilename().endsWith(".getfit")) {
        item.cancel();
        return;
      }
      item.setSaveDialogOptions({
        title: "Salvează copia de siguranță",
        defaultPath: path.join(app.getPath("documents"), item.getFilename()),
        filters: [{ name: "Profil GetFit", extensions: ["getfit"] }],
      });
    });
    window.once("ready-to-show", () => window.show());
    window.setMenu(null);
    window.loadURL("getfit://app/index.html");
  });
  app.on("window-all-closed", () => app.quit());
});
