"""Corectează pornirea GetFit Windows, cu copii ale surselor și fără acces la profiluri."""

import argparse
import base64
import hashlib
import json
import shutil
import sys
import uuid
import zlib
from datetime import datetime
from pathlib import Path

PAYLOAD = None
PAYLOAD_SHA256 = None


def is_application(folder):
    package = folder / "resources/app/package.json"
    try:
        data = json.loads(package.read_text(encoding="utf-8-sig"))
        return (
            (folder / "GetFit.exe").is_file()
            and data.get("name") == "getfit-device"
            and data.get("main") == "main.cjs"
        )
    except (OSError, ValueError):
        return False


def discover(base):
    base = Path(base).expanduser().resolve()
    if base.is_file():
        base = base.parent
    if is_application(base):
        return [base]
    candidates = [base / "GetFit-Windows", base / "GetFit-aplicatie" / "GetFit-Windows"]
    for folder in base.glob("GetFit*"):
        if folder.is_dir():
            candidates.extend([folder, folder / "GetFit-Windows"])
    return sorted({p.resolve() for p in candidates if is_application(p)})


def payload():
    raw = zlib.decompress(base64.b64decode(PAYLOAD))
    if hashlib.sha256(raw).hexdigest() != PAYLOAD_SHA256:
        raise ValueError("Scriptul a fost copiat incomplet sau modificat.")
    files = json.loads(raw)
    if set(files) != {"main.cjs", "startup.cjs"}:
        raise ValueError("Conținut de reparare nevalid.")
    return files


def patch_application(folder, files):
    folder = Path(folder).resolve()
    if not is_application(folder):
        raise ValueError("Folderul nu este aplicația GetFit pentru Windows.")
    app = folder / "resources/app"
    current = json.loads((app / "package.json").read_text(encoding="utf-8-sig"))
    current["version"] = "1.0.3"
    replacements = {name: text.encode("utf8") for name, text in files.items()}
    replacements["package.json"] = (json.dumps(current, ensure_ascii=False, indent=2) + "\n").encode("utf8")
    originals = {name: (app / name).read_bytes() if (app / name).exists() else None for name in replacements}
    if all(originals[name] == raw for name, raw in replacements.items()):
        return None
    backup = app / ("backup-pornire-" + datetime.now().strftime("%Y%m%d-%H%M%S") + "-" + uuid.uuid4().hex[:6])
    backup.mkdir()
    for name, raw in originals.items():
        if raw is not None:
            shutil.copy2(app / name, backup / name)
    staged = {}
    written = []
    try:
        for name, raw in replacements.items():
            stage = app / ("." + name + "." + uuid.uuid4().hex + ".tmp")
            stage.write_bytes(raw)  # Fișierul este închis înainte de replace, inclusiv pe Windows.
            staged[name] = stage
        # Mai întâi dependența, apoi punctul de pornire care o importă.
        for name in ["startup.cjs", "main.cjs", "package.json"]:
            staged[name].replace(app / name)
            written.append(name)
    except OSError:
        for name in reversed(written):
            old = originals[name]
            if old is None:
                (app / name).unlink(missing_ok=True)
            else:
                restore = app / (".restore-" + uuid.uuid4().hex + ".tmp")
                restore.write_bytes(old)
                restore.replace(app / name)
        raise
    finally:
        for stage in staged.values():
            stage.unlink(missing_ok=True)
    return backup


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--app", type=Path, help="Folderul cu GetFit.exe sau calea executabilului.")
    args = parser.parse_args()
    roots = [args.app] if args.app else [Path.cwd(), Path(__file__).resolve().parent]
    apps = sorted({app for root in roots for app in discover(root)})
    if not apps:
        raise FileNotFoundError(
            'Nu am găsit GetFit.exe. Pune scriptul lângă aplicație sau folosește --app "calea folderului cu GetFit.exe".'
        )
    if len(apps) == 1:
        chosen = apps[0]
    else:
        print("Am găsit mai multe versiuni. Alege aplicația pe care o folosești:")
        for n, app in enumerate(apps, 1):
            print(f"{n}. {app}")
        number = int(input("Numărul versiunii: "))
        if not 1 <= number <= len(apps):
            raise ValueError("Număr nevalid.")
        chosen = apps[number - 1]
    backup = patch_application(chosen, payload())
    print("Pornirea GetFit a fost corectată." if backup else "Această versiune are deja corecția.")
    print("Profilurile, PIN-urile și istoricul au rămas în locul lor.")
    if backup:
        print("Copia fișierelor de pornire:", backup)
    print("Închide complet versiunea veche, apoi deschide:", chosen / "GetFit.exe")


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print("Nu am putut aplica repararea:", error)
        sys.exit(1)
