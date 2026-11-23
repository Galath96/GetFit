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


def test_launcher_monogram_matches_the_shared_brand_geometry():
    import json
    import xml.etree.ElementTree as E

    ns = {"a": "http://schemas.android.com/apk/res/android"}
    master = json.loads((ROOT / "device/design/logo06/geometry.json").read_text())["symbol"]
    expected = [layer["path"] for layer in master["layers"]]
    for filename in ["brand-mark.svg", "icon.svg"]:
        svg = E.fromstring((ROOT / "device/web" / filename).read_text())
        assert not any(n.tag.endswith("text") for n in svg)
        assert [n.attrib["d"] for n in svg.iter() if n.tag.endswith("path")] == expected
    foreground = E.fromstring((ROOT / "device/android/res/drawable/icon_foreground.xml").read_text())
    native = [n for n in foreground.iter() if n.tag == "path"]
    assert [n.get("{" + ns["a"] + "}pathData") for n in native] == expected
    assert all(n.get("{" + ns["a"] + "}fillColor") == "#A8DCE7" for n in native)
    manifest = (ROOT / "device/android/AndroidManifest.xml").read_text()
    assert 'android:icon="@mipmap/ic_launcher"' in manifest
    assert 'android:roundIcon="@mipmap/ic_launcher"' in manifest
    assert "#272B3B" in (ROOT / "device/android/res/values/colors.xml").read_text()


def test_raster_icon_uses_cyan_monogram_on_charcoal_with_transparent_corners():
    from collections import Counter

    from PIL import Image

    for size in [192, 512]:
        with Image.open(ROOT / f"device/web/icon-{size}.png") as source:
            image = source.convert("RGBA")
            assert image.getpixel((0, 0))[3] == 0
            pixels = list(getattr(image, "get_flattened_data", image.getdata)())
            common = [color for color, _ in Counter(pixels).most_common(2)]
            assert set(common) == {(39, 43, 59, 255), (168, 220, 231, 255)}
            # Ambele forme au o suprafață vizibilă, fără a confunda fundalul cu simbolul.
            assert sum(pixel[:3] == (168, 220, 231) for pixel in pixels) > size * size * 0.1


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
