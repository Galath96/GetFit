import { loadPyodide } from "./runtime/pyodide.mjs";
let engine;
async function initialize() {
  const py = await loadPyodide({
    indexURL: new URL("runtime/", self.location.href).href,
  });
  await py.loadPackage("pydantic");
  const bundle = await (await fetch("engine.json")).json();
  for (const [name, content] of Object.entries(bundle)) {
    const path = "/app/" + name;
    py.FS.mkdirTree(path.slice(0, path.lastIndexOf("/")));
    py.FS.writeFile(path, content);
  }
  await py.runPythonAsync(
    "import sys\nsys.path.insert(0, '/app')\nfrom device_engine import handle",
  );
  return py;
}
self.onmessage = async (e) => {
  const { id, action, payload } = e.data;
  try {
    engine ??= initialize();
    const py = await engine;
    py.globals.set("_request", JSON.stringify({ action, payload }));
    const result = JSON.parse(py.runPython("handle(_request)"));
    self.postMessage({ id, ...result });
  } catch (error) {
    self.postMessage({
      id,
      ok: false,
      error: "Motorul local nu a pornit. " + error.message,
    });
  }
};
