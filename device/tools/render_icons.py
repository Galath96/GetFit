"""Exportă pictograma vectorială aprobată în PNG și ICO pentru platforme."""

import os
import subprocess
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
WEB = ROOT / "device/web"


def render():
    profile = ROOT.parent / ".getfit-build/inkscape-profile"
    profile.mkdir(parents=True, exist_ok=True)
    environment = {**os.environ, "INKSCAPE_PROFILE_DIR": str(profile)}
    for size in (192, 512):
        subprocess.run(
            [
                "inkscape",
                str(WEB / "icon.svg"),
                "--export-type=png",
                f"--export-width={size}",
                f"--export-height={size}",
                f"--export-filename={WEB / f'icon-{size}.png'}",
            ],
            check=True,
            env=environment,
        )
    with Image.open(WEB / "icon-512.png") as image:
        image.save(WEB / "app.ico", format="ICO", sizes=[(16, 16), (32, 32), (48, 48), (256, 256)])


if __name__ == "__main__":
    render()
