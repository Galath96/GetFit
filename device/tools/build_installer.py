"""Livrare prin text: reconstruiește exact APK-ul semnat, fără a include cheia privată."""

import argparse
import base64
import hashlib
import io
import json
import struct
import subprocess
import zipfile
import zlib
from pathlib import Path

from prepare import CACHE, DEVICE, OUT, ROOT, VERSION


def video_packets(path):
    return json.loads(
        subprocess.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-select_streams",
                "v:0",
                "-show_packets",
                "-show_entries",
                "packet=pos,size",
                "-of",
                "json",
                str(path),
            ]
        )
    )["packets"]


def local_video_recipes(folder):
    """Referă mostrele video originale; include doar antetele MP4 mici."""
    manifest = json.loads((DEVICE / "media/exercise-media.json").read_text())
    sources = {}
    for path in Path(folder).rglob("*"):
        if path.is_file() and path.suffix.lower() == ".mp4":
            sources.setdefault(path.name.casefold(), []).append(path)
    recipes = []
    for row in manifest["items"]:
        candidates = sources.get(row["source_filename"].casefold(), [])
        source = next(
            (p for p in candidates if hashlib.sha256(p.read_bytes()).hexdigest() == row["source_sha256"]),
            None,
        )
        if source is None:
            raise ValueError("Lipsește fișierul original: " + row["source_filename"])
        target = OUT / row["video"]
        original, result = source.read_bytes(), target.read_bytes()
        before, after = video_packets(source), video_packets(target)
        if len(before) != len(after):
            raise ValueError("Număr diferit de cadre pentru: " + row["id"])
        chunks, cursor = [], 0
        for a, b in zip(before, after):
            pos, size, target_pos = int(a["pos"]), int(a["size"]), int(b["pos"])
            if size != int(b["size"]) or original[pos : pos + size] != result[target_pos : target_pos + size]:
                raise ValueError("Mostrele video nu sunt identice: " + row["id"])
            if target_pos < cursor:
                raise ValueError("Ordine MP4 nevalidă: " + row["id"])
            if target_pos > cursor:
                chunks.append(base64.b64encode(result[cursor:target_pos]).decode())
            chunks.append([pos, size])
            cursor = target_pos + size
        if cursor < len(result):
            chunks.append(base64.b64encode(result[cursor:]).decode())
        recipes.append(
            {
                "source_name": row["source_filename"],
                "source_sha256": row["source_sha256"],
                "target": row["video"],
                "sha256": row["sha256"],
                "chunks": chunks,
            }
        )
    return recipes


def build(local_videos=None, embed_photos=False):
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
    if local_videos:
        config["local_videos"] = local_video_recipes(local_videos)
    payload = io.BytesIO()
    with zipfile.ZipFile(payload, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for file in OUT.rglob("*"):
            if (
                file.is_file()
                and "runtime" not in file.relative_to(OUT).parts
                and (embed_photos or "food" not in file.relative_to(OUT).parts)
                and not (local_videos and file.suffix == ".mp4" and file.parent.name == "exercises")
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
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--local-videos", type=Path, help="Dosar cu fișierele MP4 originale ale utilizatorului"
    )
    parser.add_argument(
        "--embed-photos", action="store_true", help="Include fotografiile fără document Word extern"
    )
    args = parser.parse_args()
    build(args.local_videos, args.embed_photos)
