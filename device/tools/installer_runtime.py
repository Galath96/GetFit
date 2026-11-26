"""Instalator local GetFit. Fișierul de distribuție include sursele verificate."""

import argparse
import base64
import hashlib
import io
import json
import os
import subprocess
import sys
import tarfile
import urllib.request
import zipfile
import zlib
from pathlib import Path

# În fișierul livrat, datele sunt inserate mai jos de build_installer.py.
PAYLOAD = None
PAYLOAD_SHA256 = None


def digest(data):
    return hashlib.sha256(data).hexdigest()


def download(url, checksum, cache, algorithm="sha256"):
    target = cache / Path(url).name
    if target.exists():
        data = target.read_bytes()
    else:
        print("Descarc:", Path(url).name, flush=True)
        with urllib.request.urlopen(url, timeout=180) as response:
            data = response.read()
    if hashlib.new(algorithm, data).hexdigest() != checksum:
        raise ValueError("Descărcare nevalidă: " + url)
    if not target.exists():
        target.write_bytes(data)
    return data


def safe_extract(archive, destination):
    root = destination.resolve()
    with zipfile.ZipFile(io.BytesIO(archive)) as z:
        if z.testzip():
            raise ValueError("Arhivă deteriorată.")
        for member in z.infolist():
            target = (root / member.filename).resolve()
            if not target.is_relative_to(root):
                raise ValueError("Cale nepermisă în arhivă.")
        z.extractall(root)


def find_document(given):
    if given:
        path = Path(given).expanduser()
        if path.is_file():
            return path
        raise FileNotFoundError(path)
    folders = [
        Path(__file__).resolve().parent,
        Path.cwd(),
        Path.home() / "Downloads",
        Path.home() / "Desktop",
        Path.home() / "Documents",
    ]
    for folder in folders:
        if folder.is_dir():
            for f in folder.glob("Retete_fitness*.docx"):
                return f
    print("Pentru fotografii am nevoie de documentul Retete_fitness.docx pe care l-ai trimis în chat.")
    answer = input("Copiază aici calea completă a documentului: ").strip().strip('"')
    return find_document(answer)


def reconstruct_apk(template, layout, web, output):
    blob = bytearray(template)
    for segment in layout["segments"]:
        raw = (web / segment["path"]).read_bytes()
        if len(raw) != segment["length"]:
            raise ValueError("Lungime nevalidă pentru " + segment["path"])
        blob[segment["offset"] : segment["offset"] + segment["length"]] = raw
    if digest(blob) != layout["sha256"]:
        raise ValueError("Pachetul Android nu a trecut verificarea semnăturii de distribuție.")
    output.write_bytes(blob)


def resolve_video_sources(recipes, given=None):
    if not given:
        print("Alege dosarul cu videoclipurile MP4 originale trimise pentru exerciții.", flush=True)
        print("Dacă sunt într-o arhivă RAR, extrage mai întâi arhiva.", flush=True)
        if os.name == "nt":
            try:
                import tkinter
                from tkinter import filedialog

                root = tkinter.Tk()
                root.withdraw()
                root.attributes("-topmost", True)
                try:
                    given = filedialog.askdirectory(title="Alege dosarul cu videoclipurile MP4 GetFit")
                finally:
                    root.destroy()
                if not given:
                    raise ValueError("Selectarea dosarului a fost anulată.")
            except ImportError:
                given = input("Calea dosarului cu videoclipuri: ").strip().strip('"')
        else:
            given = input("Calea dosarului cu videoclipuri: ").strip().strip('"')
    folder = Path(given).expanduser()
    if not folder.is_dir():
        raise ValueError("Dosarul cu videoclipuri nu există: " + str(folder))
    candidates, files, checksums = {}, [], {}
    for path in folder.rglob("*"):
        if path.is_file() and path.suffix.lower() == ".mp4":
            files.append(path)
            candidates.setdefault(path.name.casefold(), []).append(path)

    def checksum(path):
        if path not in checksums:
            checksums[path] = digest(path.read_bytes())
        return checksums[path]

    by_hash = None
    sources, missing = {}, []
    for recipe in recipes:
        rows = candidates.get(recipe["source_name"].casefold(), [])
        source = next((p for p in rows if checksum(p) == recipe["source_sha256"]), None)
        if source is None:
            if by_hash is None:
                by_hash = {checksum(p): p for p in files}
            source = by_hash.get(recipe["source_sha256"])
        if source is None:
            missing.append(recipe["source_name"])
        else:
            sources[recipe["source_name"]] = source
    if missing:
        raise ValueError(
            "Lipsesc fișierele originale sau au fost modificate:\n"
            + "\n".join(missing)
            + "\nAlege dosarul care conține toate videoclipurile originale trimise în chat."
        )
    return sources


def restore_video(recipe, source, web):
    target = (web / recipe["target"]).resolve()
    if not target.is_relative_to(web.resolve()):
        raise ValueError("Cale video nepermisă.")
    original = Path(source).read_bytes()
    if digest(original) != recipe["source_sha256"]:
        raise ValueError("Videoclipul original s-a schimbat: " + recipe["source_name"])
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("wb") as output:
        for chunk in recipe["chunks"]:
            if isinstance(chunk, str):
                output.write(base64.b64decode(chunk, validate=True))
            elif isinstance(chunk, list) and len(chunk) == 2:
                offset, length = chunk
                if (
                    not isinstance(offset, int)
                    or not isinstance(length, int)
                    or offset < 0
                    or length < 0
                    or offset + length > len(original)
                ):
                    raise ValueError("Segment video nevalid.")
                output.write(original[offset : offset + length])
            else:
                raise ValueError("Instrucțiune video nevalidă.")
    if digest(target.read_bytes()) != recipe["sha256"]:
        target.unlink()
        raise ValueError("Reconstrucția animației a eșuat: " + recipe["source_name"])


def install(payload_bytes, output, document=None, no_start=False, prepare_only=False, videos=None):
    if output.exists():
        # Nu înlocuim un folder existent și nu atingem SQLite din versiunea veche.
        raise FileExistsError("Folderul există deja. Alege alt nume cu --output: " + str(output))
    with zipfile.ZipFile(io.BytesIO(payload_bytes)) as z:
        config = json.loads(z.read("distribution.json"))
        recipes = config.get("local_videos", [])
        sources = resolve_video_sources(recipes, videos) if recipes else {}
        output.mkdir(parents=True)
        cache = output / "download-cache"
        cache.mkdir()
        app = output / "GetFit-Windows" / "resources" / "app"
        web = app / "web"
        web.mkdir(parents=True)
        for item in z.infolist():
            if item.filename.startswith("app/"):
                target = app / item.filename.removeprefix("app/")
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(z.read(item))
        if not all((web / path).is_file() for path in config["photos"]):
            document = find_document(document)
            print("Fotografii din:", document, flush=True)
            with zipfile.ZipFile(document) as doc:
                photos = {
                    digest(doc.read(name)): name
                    for name in doc.namelist()
                    if name.startswith("word/media/") and not name.endswith("/")
                }
                for path, sha in config["photos"].items():
                    if sha not in photos:
                        raise ValueError("Documentul nu conține fotografia originală: " + path)
                    target = web / path
                    target.parent.mkdir(exist_ok=True)
                    target.write_bytes(doc.read(photos[sha]))
        for index, recipe in enumerate(recipes, 1):
            restore_video(recipe, sources[recipe["source_name"]], web)
            print(f"Animații pregătite: {index}/{len(recipes)}", flush=True)
        runtime = web / "runtime"
        runtime.mkdir(exist_ok=True)
        archive = download(config["python"]["url"], config["python"]["sha512"], cache, "sha512")
        with tarfile.open(fileobj=io.BytesIO(archive), mode="r:gz") as tar:
            for member in tar:
                parts = Path(member.name).parts
                if (
                    member.isfile()
                    and len(parts) == 2
                    and parts[0] == "package"
                    and parts[1] in config["python"]["files"]
                ):
                    (runtime / parts[1]).write_bytes(tar.extractfile(member).read())
        for wheel in config["wheels"]:
            (runtime / wheel["name"]).write_bytes(download(wheel["url"], wheel["sha256"], cache))
        manifest = json.loads((web / "asset-manifest.json").read_text())
        for path, sha in manifest.items():
            if digest((web / path).read_bytes()) != sha:
                raise ValueError("Activul nu este valid: " + path)
        print("Active offline verificate:", len(manifest), flush=True)
        reconstruct_apk(z.read("android-template.bin"), config["android"], web, output / "GetFit-Android.apk")
        print("APK Android pregătit:", output / "GetFit-Android.apk", flush=True)
        if not prepare_only:
            electron = download(config["windows"]["url"], config["windows"]["sha256"], cache)
            safe_extract(electron, output / "GetFit-Windows")
            executable = output / "GetFit-Windows" / "GetFit.exe"
            (output / "GetFit-Windows" / "electron.exe").rename(executable)
            icon_tools = {}
            exec(compile(z.read("windows_icon.py"), "windows_icon.py", "exec"), icon_tools)
            icon_tools["patch_executable_icon"](executable, web / "app.ico")
            (output / "Porneste GetFit.bat").write_text(
                '@echo off\r\nstart "GetFit" "%~dp0GetFit-Windows\\GetFit.exe"\r\n', encoding="utf8"
            )
        (output / "export_legacy.py").write_bytes(z.read("export_legacy.py"))
        (output / "CITESTE.txt").write_text(
            'GETFIT — APLICAȚIE LOCALĂ\n\nWindows: deschide GetFit-Windows/GetFit.exe.\nAndroid: copiază GetFit-Android.apk pe telefon și deschide-l pentru instalare.\n\nPrima pregătire descarcă runtime-uri oficiale. Aplicația funcționează apoi fără Internet.\nNu ai nevoie de server, Python sau browser pentru utilizarea aplicației.\n\nPână la 4 profiluri, PIN de 6 cifre. Exportă periodic o copie din Preferințe.\n\nDATELE VECHI\nBaza SQLite originală nu este modificată. Pentru transfer rulează:\npython export_legacy.py "calea\\veche\\var\\getfit.db" "profiluri-vechi.json"\nÎn GetFit: Preferințe → Importă din versiunea veche; alegi contul și un PIN nou.\nExportul JSON vechi este necriptat; păstrează-l într-un loc privat.\n\nPachetul Android este semnat pentru instalare locală, nu publicat în Play Store.\nWindows este o aplicație portabilă, fără semnătură comercială.\n',
            encoding="utf8",
        )
        if not no_start and not prepare_only and os.name == "nt":
            print(
                "Dacă GetFit este deja deschis, închide versiunea veche și pornește GetFit.exe din folderul nou."
            )
            subprocess.Popen([str(output / "GetFit-Windows" / "GetFit.exe")], cwd=output / "GetFit-Windows")
    print("\nGata. Folderul aplicației:", output, flush=True)
    print("Versiunea veche și baza sa de date au rămas la locul lor.")


def main():
    if not PAYLOAD:
        raise RuntimeError("Acesta este șablonul; folosește instaleaza_getfit_aplicatie.py generat.")
    parser = argparse.ArgumentParser(
        description="Instalare GetFit pentru Windows și pregătirea APK-ului Android."
    )
    parser.add_argument("--recipes")
    parser.add_argument(
        "--videos", type=Path, help="Dosarul cu videoclipurile MP4 originale ale exercițiilor"
    )
    parser.add_argument("--output", type=Path)
    parser.add_argument("--no-start", action="store_true")
    parser.add_argument("--prepare-only", action="store_true")
    args = parser.parse_args()
    raw = zlib.decompress(base64.b64decode(PAYLOAD))
    if digest(raw) != PAYLOAD_SHA256:
        raise ValueError("Codul instalatorului a fost copiat incomplet sau modificat.")
    target = args.output or Path(__file__).resolve().parent / "GetFit-aplicatie"
    if not args.output and target.exists():
        from datetime import datetime

        target = target.with_name("GetFit-aplicatie-" + datetime.now().strftime("%Y%m%d-%H%M%S"))
    install(raw, target.resolve(), args.recipes, args.no_start, args.prepare_only, args.videos)


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print("\nNu am putut încheia instalarea:", error)
        if os.name == "nt":
            input("Apasă Enter pentru a închide…")
        sys.exit(1)
