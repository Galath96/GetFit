"""Livrare prin text: reconstruiește exact APK-ul semnat, fără a include cheia privată."""

import base64
import hashlib
import io
import json
import struct
import zipfile
import zlib

from prepare import CACHE, DEVICE, OUT, ROOT, VERSION


def build():
    apk = ROOT / "dist/device/GetFit-Android.apk"
    blob = bytearray(apk.read_bytes())
    segments = []
    with zipfile.ZipFile(apk) as z:
        for entry in z.infolist():
            if not entry.filename.startswith("assets/web/"):
                continue
            assert entry.compress_type == zipfile.ZIP_STORED
            _, _, _, _, _, _, _, _, _, name_len, extra_len = struct.unpack_from(
                "<IHHHHHIIIHH", blob, entry.header_offset
            )
            offset = entry.header_offset + 30 + name_len + extra_len
            path = entry.filename.removeprefix("assets/web/")
            assert bytes(blob[offset : offset + entry.file_size]) == (OUT / path).read_bytes(), path
            segments.append({"path": path, "offset": offset, "length": entry.file_size})
            blob[offset : offset + entry.file_size] = b"\0" * entry.file_size
    lock = json.loads((OUT / "runtime/pyodide-lock.json").read_text())
    wheels = []
    for file in (OUT / "runtime").glob("*.whl"):
        package = next(p for p in lock["packages"].values() if p["file_name"] == file.name)
        wheels.append(
            {
                "name": file.name,
                "sha256": package["sha256"],
                "url": f"https://cdn.jsdelivr.net/pyodide/v{VERSION}/full/{file.name}",
            }
        )
    filename = "electron-v42.0.0-win32-x64.zip"
    sha = next(
        line.split()[0]
        for line in (CACHE / "electron-42.0.0-checks.txt").read_text().splitlines()
        if line.split()[-1].lstrip("*") == filename
    )
    config = {
        "photos": {
            str(p.relative_to(OUT)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in (OUT / "food").glob("*.jpg")
        },
        "python": {
            "url": f"https://registry.npmjs.org/pyodide/-/pyodide-{VERSION}.tgz",
            "sha512": hashlib.sha512((CACHE / "pyodide/runtime.tgz").read_bytes()).hexdigest(),
            "files": [
                "pyodide.js",
                "pyodide.mjs",
                "pyodide.asm.mjs",
                "pyodide.asm.wasm",
                "python_stdlib.zip",
                "pyodide-lock.json",
            ],
        },
        "wheels": wheels,
        "android": {"sha256": hashlib.sha256(apk.read_bytes()).hexdigest(), "segments": segments},
        "windows": {
            "url": f"https://github.com/electron/electron/releases/download/v42.0.0/{filename}",
            "sha256": sha,
        },
    }
    payload = io.BytesIO()
    with zipfile.ZipFile(payload, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for file in OUT.rglob("*"):
            if (
                file.is_file()
                and "runtime" not in file.relative_to(OUT).parts
                and "food" not in file.relative_to(OUT).parts
            ):
                z.write(file, "app/web/" + str(file.relative_to(OUT)))
        for name in ["main.cjs", "startup.cjs", "package.json"]:
            z.write(DEVICE / "windows" / name, "app/" + name)
        z.write(DEVICE / "tools/export_legacy.py", "export_legacy.py")
        z.write(DEVICE / "tools/windows_icon.py", "windows_icon.py")
        z.writestr("android-template.bin", blob)
        z.writestr("distribution.json", json.dumps(config, ensure_ascii=False))
    data = payload.getvalue()
    template = (DEVICE / "tools/installer_runtime.py").read_text()
    text = base64.b64encode(zlib.compress(data, 9)).decode()
    # Linear-time chunking; textwrap repeatedly sliced the entire remaining
    # string for large, whitespace-free media payloads.
    encoded = "\n".join(text[i : i + 100] for i in range(0, len(text), 100))
    script = template.replace("PAYLOAD = None", 'PAYLOAD = """\n' + encoded + '\n"""').replace(
        "PAYLOAD_SHA256 = None", "PAYLOAD_SHA256 = " + repr(hashlib.sha256(data).hexdigest())
    )
    for path in [
        ROOT.parent / "instaleaza_getfit_aplicatie.py",
        ROOT.parent / "instaleaza_getfit_aplicatie.txt",
    ]:
        path.write_text(script, encoding="utf8")
    print("Instalator prin text:", len(script.encode()), "octeți. APK:", config["android"]["sha256"])


if __name__ == "__main__":
    build()
