"""Pictograma cerută este inclusă în resursele native, nu doar în pagina HTML."""

import importlib.util
import struct
import zipfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def icon_tools():
    spec = importlib.util.spec_from_file_location(
        "getfit_windows_icon", ROOT / "device/tools/windows_icon.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_launcher_mark_has_two_cyan_paths_and_no_letter():
    import xml.etree.ElementTree as E

    ns = {"a": "http://schemas.android.com/apk/res/android"}
    svg = E.fromstring((ROOT / "device/web/icon.svg").read_text())
    assert not any(n.tag.endswith("text") for n in svg)
    path = list(svg)[0]
    assert path.attrib["fill"] == "#A8DCE7" and path.attrib["d"].count("M") + path.attrib["d"].count("m") == 2
    manifest = (ROOT / "device/android/AndroidManifest.xml").read_text()
    assert 'android:icon="@mipmap/ic_launcher"' in manifest
    assert 'android:roundIcon="@mipmap/ic_launcher"' in manifest
    foreground = E.fromstring((ROOT / "device/android/res/drawable/icon_foreground.xml").read_text())
    colored = [n for n in foreground.iter() if n.get("{" + ns["a"] + "}fillColor") == "#A8DCE7"]
    assert len(colored) == 1
    assert colored[0].get("{" + ns["a"] + "}pathData").count("M") == 2
    assert "g." not in (ROOT / "device/web/index.html").read_text()


def test_raster_icon_has_two_separate_cyan_stripes():
    from PIL import Image

    with Image.open(ROOT / "device/web/icon-512.png") as source:
        image = source.convert("RGBA")
        active_rows = [
            any(image.getpixel((x, y))[3] > 128 for x in range(image.width)) for y in range(image.height)
        ]
        starts = sum(active and (y == 0 or not active_rows[y - 1]) for y, active in enumerate(active_rows))
        assert starts == 2
        colors = {
            image.getpixel((x, y))[:3]
            for y in range(image.height)
            for x in range(image.width)
            if image.getpixel((x, y))[3] == 255
        }
        assert colors == {(168, 220, 231)}


def test_pe_patch_preserves_layout_and_sets_each_native_icon(tmp_path):
    original = ROOT.parent / ".getfit-build/electron-v42.0.0-win32-x64.zip"
    if not original.exists():
        pytest.skip("Runtime-ul Windows se pregătește separat.")
    target = tmp_path / "GetFit.exe"
    with zipfile.ZipFile(original) as z:
        target.write_bytes(z.read("electron.exe"))
    tools = icon_tools()
    before = target.read_bytes()
    old_resources, _, _ = tools.resources(before)
    tools.patch_executable_icon(target, ROOT / "device/web/app.ico")
    after = target.read_bytes()
    rows, optional, directory = tools.resources(after)
    assert len(after) == len(before)
    assert [(r["path"], r["offset"]) for r in rows] == [(r["path"], r["offset"]) for r in old_resources]
    images = tools.icon_images(ROOT / "device/web/app.ico")
    changed = []
    for group in [r for r in rows if r["path"][0] == 14]:
        count = struct.unpack_from("<H", after, group["offset"] + 4)[0]
        for i in range(count):
            w, h, _c, _r, _p, _b, size, rid = struct.unpack_from(
                "<BBBBHHIH", after, group["offset"] + 6 + 14 * i
            )
            row = next(r for r in rows if r["path"] == (3, rid, group["path"][2]))
            expected = images[(w or 256, h or 256)][0]
            assert row["size"] == size == len(expected)
            assert after[row["offset"] : row["offset"] + row["size"]] == expected
            changed.append(rid)
    assert len(changed) == 4
    assert struct.unpack_from("<II", after, directory + 32) == (0, 0)
    assert after[: optional + 64] == before[: optional + 64]
    # O a doua aplicare cu aceeași pictogramă nu schimbă rezultatul.
    tools.patch_executable_icon(target, ROOT / "device/web/app.ico")
    assert target.read_bytes() == after
