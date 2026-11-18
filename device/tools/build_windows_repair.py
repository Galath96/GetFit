"""Pregătește repararea mică pentru instalările deja existente pe Windows."""

import base64
import hashlib
import json
import textwrap
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def build():
    files = {
        name: (ROOT / "device/windows" / name).read_text(encoding="utf8")
        for name in ["main.cjs", "startup.cjs"]
    }
    data = json.dumps(files, ensure_ascii=False).encode("utf8")
    encoded = "\n".join(textwrap.wrap(base64.b64encode(zlib.compress(data, 9)).decode(), 100))
    source = (ROOT / "device/tools/windows_repair_runtime.py").read_text()
    source = source.replace("PAYLOAD = None", 'PAYLOAD = """\n' + encoded + '\n"""').replace(
        "PAYLOAD_SHA256 = None", "PAYLOAD_SHA256 = " + repr(hashlib.sha256(data).hexdigest())
    )
    for suffix in ["py", "txt"]:
        (ROOT.parent / f"repara_cache_getfit.{suffix}").write_text(source, encoding="utf8")
    print("Script de reparare:", len(source.encode()), "octeți")


if __name__ == "__main__":
    build()
