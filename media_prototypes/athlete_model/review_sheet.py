"""Planșă de verificare cu vederile originale ale aceluiași model 3D."""

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps

OUT = Path("/workspace/artifacts/athlete-model")
ARTIFACT = OUT.parent / "GetFit-personaj-detaliat.png"
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
sheet = Image.new("RGB", (2400, 1080), "#FFFFFF")
draw = ImageDraw.Draw(sheet)
draw.polygon([(48, 53), (85, 53), (95, 37), (58, 37)], fill="#A8DCE7")
draw.polygon([(43, 76), (80, 76), (90, 60), (53, 60)], fill="#A8DCE7")
draw.text((110, 32), "GetFit", font=ImageFont.truetype(BOLD, 48), fill="#101422")
draw.text((370, 40), "PERSONAJ 3D", font=ImageFont.truetype(FONT, 34), fill="#272B3B")
draw.text(
    (48, 110),
    "Păr scurt · Sprâncene și gene · Piele detaliată · Ținută sport",
    font=ImageFont.truetype(FONT, 25),
    fill="#596374",
)
views = [("portret", "Portret"), ("fata", "Față"), ("lateral", "Profil"), ("spate", "Spate")]
for index, (name, title) in enumerate(views):
    x = 40 + index * 590
    draw.rounded_rectangle((x, 170, x + 550, 1010), radius=20, fill="#F2F5F7")
    source = Image.open(OUT / (name + ".png")).convert("RGB")
    source = ImageOps.contain(source, (550, 750), Image.Resampling.LANCZOS)
    sheet.paste(source, (x + (550 - source.width) // 2, 180 + (750 - source.height) // 2))
    draw.text((x + 26, 955), title, font=ImageFont.truetype(BOLD, 28), fill="#101422")
draw.text(
    (48, 1036),
    "Același model, patru vederi statice pentru alegerea aspectului.",
    font=ImageFont.truetype(FONT, 19),
    fill="#596374",
)
sheet.save(ARTIFACT)
print(ARTIFACT)
