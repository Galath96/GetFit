"""Pachete native, fără server. Cheia Android rămâne locală, în afara surselor."""

import argparse
import hashlib
import os
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from prepare import CACHE, DEVICE, OUT, ROOT, fetch, prepare
from windows_icon import patch_executable_icon

OUTPUT = ROOT / "dist" / "device"


def run(*args):
    subprocess.run([str(a) for a in args], check=True)


def windows():
    version = "42.0.0"
    filename = f"electron-v{version}-win32-x64.zip"
    checks = fetch(
        f"https://github.com/electron/electron/releases/download/v{version}/SHASUMS256.txt",
        CACHE / f"electron-{version}-checks.txt",
    ).decode()
    sha = next(line.split()[0] for line in checks.splitlines() if line.split()[-1].lstrip("*") == filename)
    binary = CACHE / filename
    fetch(f"https://github.com/electron/electron/releases/download/v{version}/{filename}", binary, sha)
    target = OUTPUT / "GetFit-Windows"
    target.mkdir(exist_ok=True)
    with zipfile.ZipFile(binary) as z:
        z.extractall(target)
    (target / "electron.exe").replace(target / "GetFit.exe")
    patch_executable_icon(target / "GetFit.exe", OUT / "app.ico")
    app = target / "resources" / "app"
    app.mkdir(parents=True, exist_ok=True)
    shutil.copytree(OUT, app / "web", dirs_exist_ok=True)
    for name in ["main.cjs", "startup.cjs", "package.json"]:
        shutil.copyfile(DEVICE / "windows" / name, app / name)
    (target / "CITESTE.txt").write_text(
        "GETFIT\n\nDeschide GetFit.exe. Nu necesită Python sau Internet.\nProfilurile sunt păstrate în datele utilizatorului Windows.\nExportă periodic o copie din Preferințe.\n\nAplicația portabilă nu are încă o semnătură comercială Windows.\nNu este necesar să dezactivezi antivirusul sau SmartScreen.\n",
        encoding="utf8",
    )
    shutil.make_archive(str(OUTPUT / "GetFit-Windows"), "zip", OUTPUT, "GetFit-Windows")
    print("Windows:", OUTPUT / "GetFit-Windows.zip", flush=True)


def android():
    sdk = CACHE / "android"
    metadata = fetch("https://dl.google.com/android/repository/repository2-3.xml", sdk / "repository.xml")
    import xml.etree.ElementTree as E

    for package in E.fromstring(metadata):
        if package.get("path") not in ["platforms;android-35", "build-tools;35.0.0"]:
            continue
        for archive in package.findall(".//archive"):
            if archive.findtext("host-os") not in [None, "linux"]:
                continue
            complete = archive.find("complete")
            url = complete.findtext("url")
            sha = complete.findtext("checksum")
            path = sdk / url
            fetch("https://dl.google.com/android/repository/" + url, path, sha, "sha1")
            with zipfile.ZipFile(path) as z:
                for item in z.infolist():
                    dest = sdk / item.filename
                    if not dest.exists():
                        z.extract(item, sdk)
                    if dest.is_file() and (item.external_attr >> 16) & 0o111:
                        dest.chmod(0o755)
    tools = sdk / "android-15"
    platform = sdk / "android-35" / "android.jar"
    build = CACHE / "android-build"
    if build.exists():
        shutil.rmtree(build)
    build.mkdir()
    (build / "classes").mkdir()
    (build / "dex").mkdir()
    (build / "assets").mkdir()
    shutil.copytree(OUT, build / "assets" / "web")
    run(tools / "aapt2", "compile", "--dir", DEVICE / "android" / "res", "-o", build / "resources.zip")
    run(
        tools / "aapt2",
        "link",
        "-o",
        build / "unsigned.apk",
        "-I",
        platform,
        "--manifest",
        DEVICE / "android" / "AndroidManifest.xml",
        "-A",
        build / "assets",
        "-0",
        "",
        "--auto-add-overlay",
        build / "resources.zip",
    )
    java_sources = list((DEVICE / "android" / "src").rglob("*.java"))
    run(
        "java",
        "--module",
        "jdk.compiler/com.sun.tools.javac.Main",
        "-source",
        "8",
        "-target",
        "8",
        "-bootclasspath",
        str(platform) + os.pathsep + str(tools / "core-lambda-stubs.jar"),
        "-d",
        build / "classes",
        *java_sources,
    )
    run(
        "java",
        "-cp",
        tools / "lib" / "d8.jar",
        "com.android.tools.r8.D8",
        "--lib",
        platform,
        "--min-api",
        "26",
        "--output",
        build / "dex",
        *list((build / "classes").rglob("*.class")),
    )
    with zipfile.ZipFile(build / "unsigned.apk", "a", compression=zipfile.ZIP_DEFLATED) as z:
        for dex in (build / "dex").glob("*.dex"):
            z.write(dex, dex.name)
    run(tools / "zipalign", "-f", "4", build / "unsigned.apk", build / "aligned.apk")
    keystore = Path(os.environ.get("GETFIT_KEYSTORE", str(CACHE / "getfit-local.keystore")))
    password = os.environ.get("GETFIT_KEYSTORE_PASSWORD", "getfit-local-build")
    env = {**os.environ, "GETFIT_KEYSTORE_PASSWORD": password}
    if not keystore.exists():
        subprocess.run(
            [
                "keytool",
                "-genkeypair",
                "-keystore",
                str(keystore),
                "-storepass:env",
                "GETFIT_KEYSTORE_PASSWORD",
                "-keypass:env",
                "GETFIT_KEYSTORE_PASSWORD",
                "-alias",
                "getfit",
                "-keyalg",
                "RSA",
                "-keysize",
                "3072",
                "-validity",
                "10000",
                "-dname",
                "CN=GetFit Local Build",
            ],
            check=True,
            env=env,
        )
    apk = OUTPUT / "GetFit-Android.apk"
    subprocess.run(
        [
            str(tools / "apksigner"),
            "sign",
            "--ks",
            str(keystore),
            "--ks-pass",
            "env:GETFIT_KEYSTORE_PASSWORD",
            "--ks-key-alias",
            "getfit",
            "--out",
            str(apk),
            str(build / "aligned.apk"),
        ],
        check=True,
        env=env,
    )
    run(tools / "apksigner", "verify", "--verbose", apk)
    run(tools / "aapt", "dump", "badging", apk)
    print("Android:", apk, flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--windows", action="store_true")
    p.add_argument("--android", action="store_true")
    args = p.parse_args()
    prepare()
    if args.windows:
        windows()
    if args.android:
        android()
    files = [f for f in OUTPUT.iterdir() if f.is_file() and f.suffix in [".apk", ".zip"]]
    (OUTPUT / "SHA256SUMS.txt").write_text(
        "".join(hashlib.sha256(f.read_bytes()).hexdigest() + "  " + f.name + "\n" for f in files)
    )
