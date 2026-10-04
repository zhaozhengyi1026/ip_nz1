"""Historical proposal-deck utility; not part of the research pipeline."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from pptx import Presentation
from pptx.util import Inches

ROOT = Path(r"D:\HKUST\ip_nz1\human_on_demand_defense")
SRC = ROOT / "origin_image"
OUT_IMG = ROOT / "revised_images"
OUT_IMG.mkdir(exist_ok=True)

W, H = 1680, 945
font_reg = r"C:\Windows\Fonts\arial.ttf"
font_bold = r"C:\Windows\Fonts\arialbd.ttf"

def f(path, size):
    return ImageFont.truetype(path, size)

def save_slide1():
    im = Image.open(SRC / "slide_01.png").convert("RGB")
    d = ImageDraw.Draw(im)
    # Cover the two original metadata lines while preserving the white background.
    d.rectangle((35, 585, 965, 765), fill=(255, 255, 255))
    d.text((50, 635), "ZHAO Zhengyi 21313723", font=f(font_reg, 34), fill=(48, 62, 91))
    im.save(OUT_IMG / "slide_01.png")

def save_slide10():
    im = Image.open(SRC / "slide_10.png").convert("RGB")
    d = ImageDraw.Draw(im)
    # Replace the hardware-specific sentence with hardware-neutral wording.
    d.rectangle((55, 215, 930, 275), fill=(231, 241, 255))
    d.text((67, 224), "Two open 7B–14B VLM judges; sequential loading.", font=f(font_reg, 29), fill=(28, 42, 73))
    im.save(OUT_IMG / "slide_10.png")

def save_others():
    for i in range(1, 13):
        if i not in (1, 10):
            Image.open(SRC / f"slide_{i:02d}.png").convert("RGB").save(OUT_IMG / f"slide_{i:02d}.png")

def save_thank_you():
    im = Image.new("RGB", (W, H), (250, 252, 255))
    d = ImageDraw.Draw(im)
    blue = (20, 72, 164)
    dark = (48, 62, 91)
    d.text((90, 225), "Thank You", font=f(font_bold, 92), fill=blue)
    d.text((95, 350), "Questions and discussion", font=f(font_reg, 42), fill=dark)
    d.line((95, 445, 420, 445), fill=(130, 184, 239), width=5)
    d.text((95, 505), "ZHAO Zhengyi 21313723", font=f(font_reg, 34), fill=dark)
    d.text((1570, 875), "13", font=f(font_reg, 25), fill=blue)
    im.save(OUT_IMG / "slide_13.png")

def build_pptx():
    prs = Presentation()
    prs.slide_width = Inches(13.333333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]
    for i in range(1, 14):
        slide = prs.slides.add_slide(blank)
        slide.shapes.add_picture(str(OUT_IMG / f"slide_{i:02d}.png"), 0, 0, width=prs.slide_width, height=prs.slide_height)
    out = ROOT / "human_on_demand_defense_revised.pptx"
    prs.save(out)
    return out

save_slide1(); save_slide10(); save_others(); save_thank_you()
print(build_pptx())
