"""Construiește activele offline; descărcările sunt verificate, fără servicii în aplicație."""

import argparse
import ast
import base64
import hashlib
import io
import json
import re
import shutil
import tarfile
import urllib.request
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DEVICE = ROOT / "device"
OUT = ROOT / "dist" / "device" / "web"
CACHE = ROOT.parent / ".getfit-build"
VERSION = "314.0.8"
INTEGRITY = "74Wq1kXOC+CCEzAfxuRAO701nAcCMLjf8NrwvWpu8S41dVMXwXmLQ05dYB+F4e46AdnGo0oq7YHSVUpHsoarLQ=="


def fetch(url, path, expected=None, algorithm="sha256"):
    path = Path(path)
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        with urllib.request.urlopen(url, timeout=120) as response:
            data = response.read()
        if expected and hashlib.new(algorithm, data).hexdigest() != expected:
            raise ValueError("Integritatea descărcării nu corespunde: " + url)
        path.write_bytes(data)
    data = path.read_bytes()
    if expected and hashlib.new(algorithm, data).hexdigest() != expected:
        raise ValueError("Fișierul din cache nu este valid: " + str(path))
    return data


def recipes(document):
    ns = {
        "w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main",
        "a": "http://schemas.openxmlformats.org/drawingml/2006/main",
        "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
    }
    target = DEVICE / "web" / "food"
    target.mkdir(exist_ok=True)
    rows, current, category = [], None, None
    with zipfile.ZipFile(document) as z:
        rels = {
            r.attrib["Id"]: r.attrib["Target"] for r in ET.fromstring(z.read("word/_rels/document.xml.rels"))
        }
        for paragraph in ET.fromstring(z.read("word/document.xml")).findall(".//w:body/w:p", ns):
            text = "".join(t.text or "" for t in paragraph.findall(".//w:t", ns)).strip()
            if " — " in text and ("Slăbire" in text or "Creștere" in text):
                category = text
            title = re.match(r"^(\d+)\.\s+(.+)", text)
            if title:
                current = {
                    "id": int(title[1]),
                    "name": title[2],
                    "category": category,
                    "diet": "vegan"
                    if category.startswith("Vegan")
                    else "lactosefree"
                    if category.startswith("Fără")
                    else "general",
                    "goal": "lose" if "Slăbire" in category else "gain",
                }
                rows.append(current)
            elif current:
                if text.startswith("≈"):
                    nums = re.findall(r"\d+", text)
                    current.update(kcal=int(nums[0]), minutes=int(nums[1]))
                elif text.startswith("Ingrediente"):
                    current["ingredients"] = text.split(":", 1)[1].strip()
                elif text.startswith("Preparare:"):
                    current["preparation"] = text.split(":", 1)[1].strip()
            for blip in paragraph.findall(".//a:blip", ns):
                rid = blip.get("{" + ns["r"] + "}embed")
                if current and rid:
                    data = z.read("word/" + rels[rid])
                    filename = f"{current['id']:02}.jpg"
                    (target / filename).write_bytes(data)
                    current["image"] = "food/" + filename
    assert len(rows) == 78 and len({r["id"] for r in rows}) == 78
    for row in rows:
        assert all(k in row for k in ["image", "ingredients", "preparation", "kcal", "minutes"])
    (DEVICE / "web" / "recipes.json").write_text(
        json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf8"
    )
    print("Rețete și fotografii:", len(rows))


def bundle_engine():
    files = [
        "__init__.py",
        "domain.py",
        "catalog.py",
        "exercise_media.py",
        "services.py",
        "presentation.py",
        "consumer.py",
    ]
    files += [str(p.relative_to(ROOT / "getfit")) for p in (ROOT / "getfit" / "optimization").glob("*.py")]
    bundle = {f"getfit/{name}": (ROOT / "getfit" / name).read_text() for name in files}
    base = bundle["getfit/optimization/base.py"]
    base = base.replace("import psutil\n", "")
    base = base.replace("baseline = psutil.Process().memory_info().rss", "baseline = 0")
    base = base.replace("psutil.Process().memory_info().rss", "0")
    # Emscripten nu oferă măsurarea memoriei de proces; căutarea și validarea sunt identice.
    start = base.index("        if tracemalloc.is_tracing():")
    end = base.index("        elapsed = ", start)
    base = (
        base[:start]
        + "        if not diagnostics:\n            self.run(search)\n        peak = 0\n"
        + base[end:]
    )
    bundle["getfit/optimization/base.py"] = base
    tree = ast.parse((ROOT / "getfit/program_engine.py").read_text())
    replacement = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "replace_in_plan")
    bundle["replacements.py"] = (
        "from getfit.catalog import BY_ID\nfrom getfit.domain import WorkoutPlan\n"
        "from getfit.optimization.constraints import validate\n"
        "from getfit.optimization.problem import options, item_seconds, make_day\n\n"
        + ast.unparse(replacement)
    )
    bundle["device_engine.py"] = (DEVICE / "engine" / "engine.py").read_text()
    (OUT / "engine.json").write_text(json.dumps(bundle, ensure_ascii=False), encoding="utf8")


def prepare():
    OUT.mkdir(parents=True, exist_ok=True)
    shutil.copytree(DEVICE / "web", OUT, dirs_exist_ok=True)
    for name in ["exercise-media.mjs", "exercise-media.css"]:
        shutil.copyfile(ROOT / "getfit" / "static" / name, OUT / name)
    bundle_engine()
    runtime = CACHE / "pyodide"
    runtime.mkdir(parents=True, exist_ok=True)
    archive = fetch(f"https://registry.npmjs.org/pyodide/-/pyodide-{VERSION}.tgz", runtime / "runtime.tgz")
    if base64.b64encode(hashlib.sha512(archive).digest()).decode() != INTEGRITY:
        raise ValueError("Runtime Python nevalid")
    with tarfile.open(fileobj=io.BytesIO(archive), mode="r:gz") as tar:
        for member in tar:
            parts = Path(member.name).parts
            if member.isfile() and len(parts) == 2 and parts[0] == "package":
                (runtime / parts[1]).write_bytes(tar.extractfile(member).read())
    dest = OUT / "runtime"
    dest.mkdir(exist_ok=True)
    for name in [
        "pyodide.js",
        "pyodide.mjs",
        "pyodide.asm.mjs",
        "pyodide.asm.wasm",
        "python_stdlib.zip",
        "pyodide-lock.json",
    ]:
        shutil.copyfile(runtime / name, dest / name)
    lock = json.loads((runtime / "pyodide-lock.json").read_text())
    pending, seen = ["pydantic"], set()
    while pending:
        name = pending.pop().replace("_", "-")
        if name in seen:
            continue
        package = lock["packages"][name]
        filename = package["file_name"]
        data = fetch(
            f"https://cdn.jsdelivr.net/pyodide/v{VERSION}/full/{filename}",
            runtime / filename,
            package["sha256"],
        )
        (dest / filename).write_bytes(data)
        pending.extend(package["depends"])
        seen.add(name)
    manifest = {
        str(p.relative_to(OUT)): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in OUT.rglob("*")
        if p.is_file() and p.name != "asset-manifest.json"
    }
    (OUT / "asset-manifest.json").write_text(json.dumps(manifest, indent=2))
    print(
        "Active offline:",
        len(manifest),
        "fișiere;",
        sum(p.stat().st_size for p in OUT.rglob("*") if p.is_file()),
        "octeți",
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--recipes", type=Path)
    args = parser.parse_args()
    if args.recipes:
        recipes(args.recipes)
    prepare()
