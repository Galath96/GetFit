"""Exportă geometria logoului 06 în SVG, HTML și pictograma adaptivă Android."""

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WEB = ROOT / "device/web"
GEOMETRY = ROOT / "device/design/logo06/geometry.json"


def paths(shape, ink="currentColor", animated=False):
    return "".join(
        f'<path d="{layer["path"]}" fill="{ink if layer["color"] == "ink" else "#A8DCE7"}" fill-rule="evenodd"'
        + (' pathLength="1"' if animated else "")
        + "/>"
        for layer in shape["layers"]
    )


def svg(shape, css="", ink=None, animated=False):
    attrs = f' class="{css}" aria-hidden="true"' if css else ""
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {shape["width"]} {shape["height"]}"{attrs}'
        + (f' color="{ink}"' if ink else "")
        + ">"
        + paths(shape, animated=animated)
        + "</svg>"
    )


def fit(shape, size, width):
    scale = width / shape["width"]
    return (size - width) / 2, (size - shape["height"] * scale) / 2, scale


def render():
    shapes = json.loads(GEOMETRY.read_text())
    word, mark = shapes["wordmark"], shapes["symbol"]
    (WEB / "brand-wordmark.svg").write_text(svg(word, ink="#101422"))
    (WEB / "brand-wordmark-inverse.svg").write_text(svg(word, ink="#FFFFFF"))
    (WEB / "brand-mark.svg").write_text(svg(mark))
    x, y, scale = fit(mark, 64, 53)
    (WEB / "icon.svg").write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><rect width="64" height="64" rx="14" fill="#272B3B"/><g transform="translate({x:.5f} {y:.5f}) scale({scale:.8f})">'
        + paths(mark)
        + "</g></svg>"
    )
    x, y, scale = fit(mark, 108, 60)
    native = f'<vector xmlns:android="http://schemas.android.com/apk/res/android" android:width="108dp" android:height="108dp" android:viewportWidth="108" android:viewportHeight="108"><group android:translateX="{x:.5f}" android:translateY="{y:.5f}" android:scaleX="{scale:.8f}" android:scaleY="{scale:.8f}">'
    for layer in mark["layers"]:
        native += f'<path android:fillColor="#A8DCE7" android:fillType="evenOdd" android:pathData="{layer["path"]}"/>'
    native += "</group></vector>"
    (ROOT / "device/android/res/drawable/icon_foreground.xml").write_text(native)
    legacy = native.replace(
        "<group", '<path android:fillColor="#272B3B" android:pathData="M0,0h108v108h-108z"/><group', 1
    )
    (ROOT / "device/android/res/drawable/icon.xml").write_text(legacy)
    html = (WEB / "index.html").read_text()
    for name, markup in {
        "header-symbol": svg(mark, "brand-mark"),
        "header-wordmark": svg(word, "brand-wordmark"),
        "footer-wordmark": svg(word, "brand-wordmark"),
        "startup-symbol": svg(mark, "startup-symbol", animated=True),
        "startup-wordmark": svg(word, "brand-wordmark startup-wordmark"),
    }.items():
        start, end = f"<!-- brand:{name} -->", f"<!-- /brand:{name} -->"
        html, count = re.subn(
            re.escape(start) + r".*?" + re.escape(end), lambda _: start + markup + end, html, flags=re.S
        )
        assert count == 1, name
    (WEB / "index.html").write_text(html)
    print("Logo 06: SVG, HTML și Android sincronizate din aceeași geometrie.")


if __name__ == "__main__":
    render()
