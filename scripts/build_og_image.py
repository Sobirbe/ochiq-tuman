#!/usr/bin/env python3
"""Render og-image.png (1200x630) for social previews.

Facebook/X/Telegram do not render SVG og:images, so the site points
at a PNG. The PNG is binary and cannot be pushed through the GitHub
App; CI should regenerate it (docs/DATA_CENTRE.md workflow lines):
    pip install pillow
    python scripts/build_og_image.py
and stage og-image.png alongside og-image.svg. Locally the same
command writes ./og-image.png for inspection.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

def main():
    from PIL import Image, ImageDraw, ImageFont
    img = Image.new("RGB", (1200, 630), "#15344e")
    d = ImageDraw.Draw(img)
    d.rectangle([0, 560, 1200, 630], fill="#287a86")
    def font(size, bold=False):
        names = (["DejaVuSans-Bold.ttf"] if bold else ["DejaVuSans.ttf"])
        for base in ("/usr/share/fonts/truetype/dejavu/",
                     "/usr/share/fonts/TTF/", ""):
            for n in names:
                try:
                    return ImageFont.truetype(base + n, size)
                except OSError:
                    continue
        return ImageFont.load_default()
    d.text((80, 150), "OCHIQ TUMAN", font=font(92, True), fill="#ffffff")
    d.text((82, 270), "Open District Data for Uzbekistan",
           font=font(44), fill="#bfe0f2")
    d.text((82, 360), "206 districts · 135 indicators (81 district-level)",
           font=font(36), fill="#ffffff")
    d.text((82, 425), "Every figure with its year, unit and source · five languages",
           font=font(32), fill="#dbe6ee")
    d.text((82, 578), "sobirbe.github.io/ochiq-tuman",
           font=font(30), fill="#ffffff")
    out = ROOT / "og-image.png"
    img.save(out, "PNG", optimize=True)
    print(f"wrote {out} ({out.stat().st_size} bytes)")

if __name__ == "__main__":
    main()
