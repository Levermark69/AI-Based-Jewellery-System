"""Generate clean sample product images in data/images/ for local testing."""
from __future__ import annotations

import json
from pathlib import Path
from PIL import Image, ImageDraw

BASE_DIR = Path(__file__).resolve().parent.parent
CATALOG_PATH = BASE_DIR / "data" / "catalog.json"
IMAGES_DIR = BASE_DIR / "data" / "images"

METAL_COLORS = {
    "18K Yellow Gold": (212, 175, 55),
    "18K White Gold": (215, 220, 228),
    "18K Rose Gold": (224, 165, 148),
    "Platinum": (200, 206, 214),
    "Sterling Silver": (192, 196, 202),
}

GEM_COLORS = {
    "Diamond": (238, 246, 255),
    "Emerald": (35, 168, 102),
    "Sapphire": (42, 92, 212),
    "Ruby": (204, 34, 68),
    "Pearl": (248, 244, 236),
    "None": None,
}


def draw_jewellery_placeholder(item: dict, out_path: Path) -> None:
    img = Image.new("RGB", (512, 512), (20, 20, 25))
    draw = ImageDraw.Draw(img)

    metal_rgb = METAL_COLORS.get(item.get("metal", ""), (212, 175, 55))
    gem_rgb = GEM_COLORS.get(item.get("gemstone", "None"))
    cat = item.get("category", "Ring")

    if cat == "Ring":
        draw.ellipse((136, 170, 376, 410), outline=metal_rgb, width=22)
        if gem_rgb:
            draw.polygon([(256, 110), (306, 155), (256, 200), (206, 155)], fill=gem_rgb, outline=metal_rgb)
    elif cat == "Necklace":
        draw.arc((110, 90, 402, 380), start=15, end=165, fill=metal_rgb, width=10)
        if gem_rgb:
            draw.ellipse((232, 355, 280, 405), fill=gem_rgb, outline=metal_rgb, width=4)
    elif cat == "Earrings":
        for cx in (185, 327):
            draw.ellipse((cx - 32, 140, cx + 32, 204), outline=metal_rgb, width=10)
            if gem_rgb:
                draw.ellipse((cx - 26, 225, cx + 26, 305), fill=gem_rgb, outline=metal_rgb, width=4)
    elif cat == "Bracelet":
        draw.ellipse((116, 160, 396, 352), outline=metal_rgb, width=18)
        if gem_rgb:
            for x in range(170, 350, 36):
                draw.ellipse((x - 8, 150, x + 8, 166), fill=gem_rgb)
    else:  # Pendant
        draw.line([(160, 80), (256, 220), (352, 80)], fill=metal_rgb, width=6)
        draw.ellipse((206, 220, 306, 340), outline=metal_rgb, width=10)
        if gem_rgb:
            draw.ellipse((222, 240, 290, 320), fill=gem_rgb)

    img.save(out_path, format="PNG")


def main() -> None:
    IMAGES_DIR.mkdir(parents=True, exist_ok=True)
    catalog = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
    for item in catalog:
        out_path = IMAGES_DIR / item["image_file"]
        draw_jewellery_placeholder(item, out_path)
        print(f"Generated {out_path.name}")


if __name__ == "__main__":
    main()
