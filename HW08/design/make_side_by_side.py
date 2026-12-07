"""Build design/side_by_side_growth.png: Assignment 7 Power BI Page 1 next to the Streamlit Growth Overview.

Run from hw08/:  python design/make_side_by_side.py
Inputs: design/powerbi_page1_growth_drivers.png and screenshots/growth_overview.png
(Pillow comes with Streamlit; it is not used by the app itself.)
"""

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
POWERBI = HERE / "powerbi_page1_growth_drivers.png"
STREAMLIT = HERE.parent / "screenshots" / "growth_overview.png"
OUT = HERE / "side_by_side_growth.png"

HEIGHT = 1100      # both panels scaled to this height
BAR = 70           # label band above each panel
GAP = 30


def font(size):
    for name in ["segoeuib.ttf", "arialbd.ttf", "DejaVuSans-Bold.ttf"]:
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default()


def panel(path, crop_box, label):
    img = Image.open(path).convert("RGB")
    if crop_box:
        img = img.crop(crop_box)
    scale = HEIGHT / img.height
    img = img.resize((round(img.width * scale), HEIGHT), Image.LANCZOS)
    out = Image.new("RGB", (img.width, HEIGHT + BAR), "white")
    out.paste(img, (0, BAR))
    ImageDraw.Draw(out).text((10, 18), label, fill="#1F2933", font=font(30))
    return out


pbi = Image.open(POWERBI)
# Power BI: drop the Filters pane on the right. Streamlit: the top of the page,
# from the sidebar to the caveat under the split charts (same content as Page 1).
left = panel(POWERBI, (0, 0, int(pbi.width * 0.875), pbi.height),
             "Assignment 7: Power BI, Growth Drivers (2024)")
right = panel(STREAMLIT, (0, 0, 1600, 1190),
              "Assignment 8: Streamlit, Growth Overview (2024)")

canvas = Image.new("RGB", (left.width + GAP + right.width, HEIGHT + BAR), "white")
canvas.paste(left, (0, 0))
canvas.paste(right, (left.width + GAP, 0))
ImageDraw.Draw(canvas).line([(left.width + GAP // 2, 0), (left.width + GAP // 2, HEIGHT + BAR)],
                            fill="#C8CED6", width=3)
canvas.save(OUT, optimize=True)
print(f"saved {OUT.name} ({canvas.width} x {canvas.height})")
