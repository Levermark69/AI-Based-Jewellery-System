import json
import os
from pathlib import Path
from urllib.parse import quote

SRC_DIR = Path(r"C:\Users\bkc.acct110\Downloads\Jewellery Images")
CATALOG_PATH = Path(r"C:\Users\bkc.acct110\.gemini\antigravity\scratch\ai-jewellery-finder\data\catalog.json")

ITEMS = [
    {
        "file": "images.jpg",
        "sku": "KISNA-SET-101",
        "name": "Antique Gold & Pearl Bridal Necklace Set",
        "category": "Necklace",
        "metal": "22K Yellow Gold",
        "gemstone": "Pearl & Ruby",
        "price": 185000.0,
        "description": "Antique-finish 22K gold collar necklace with scalloped floral motifs and a circular centerpiece, paired with matching pearl-drop jhumka earrings.",
    },
    {
        "file": "images (1).jpg",
        "sku": "KISNA-NCK-102",
        "name": "Graduated Diamond Tennis Collar Necklace",
        "category": "Necklace",
        "metal": "18K White Gold",
        "gemstone": "Diamond",
        "price": 345000.0,
        "description": "Sleek graduated collar necklace set with brilliant-cut round and marquise diamonds in a luminous 18K white gold mounting.",
    },
    {
        "file": "images (2).jpg",
        "sku": "KISNA-SET-103",
        "name": "Heritage Temple Gold Haram & Jhumka Set",
        "category": "Necklace",
        "metal": "22K Yellow Gold",
        "gemstone": "Pearl",
        "price": 295000.0,
        "description": "Traditional South Indian multi-strand gold bead haram featuring an ornate circular temple medallion and matching pearl-drop jhumkas.",
    },
    {
        "file": "images (3).jpg",
        "sku": "KISNA-EAR-104",
        "name": "Kundan Pearl Drop Dome Jhumkas",
        "category": "Earrings",
        "metal": "22K Yellow Gold",
        "gemstone": "Pearl & Kundan",
        "price": 78000.0,
        "description": "Handcrafted antique gold dome jhumkas studded with uncut Kundan stones and finished with clustered freshwater pearl drops.",
    },
    {
        "file": "images (4).jpg",
        "sku": "KISNA-SET-105",
        "name": "Royal Gold Bridal Necklace & Earrings Suite",
        "category": "Necklace",
        "metal": "22K Yellow Gold",
        "gemstone": "None",
        "price": 360000.0,
        "description": "Complete 22K pure yellow gold bridal suite showcasing a sculpted sunburst collar necklace with matching chandbali drops and floral studs.",
    },
    {
        "file": "images (5).jpg",
        "sku": "KISNA-SET-106",
        "name": "Turquoise & Kundan Bridal Choker Set",
        "category": "Necklace",
        "metal": "22K Yellow Gold",
        "gemstone": "Kundan & Turquoise",
        "price": 240000.0,
        "description": "Regal Kundan polki choker fringed with pastel turquoise beads, complete with matching heavy jhumka earrings and maang tikka.",
    },
    {
        "file": "images (6).jpg",
        "sku": "KISNA-NCK-107",
        "name": "Kisna Sculpted Gold Collar Necklace",
        "category": "Necklace",
        "metal": "22K Yellow Gold",
        "gemstone": "None",
        "price": 215000.0,
        "description": "Intricately textured 22K yellow gold collar necklace crafted with delicate filigree links and a traditional temple centerpiece.",
    },
    {
        "file": "images (7).jpg",
        "sku": "KISNA-RNG-108",
        "name": "Vibrant Ruby Solitaire Gold Ring",
        "category": "Ring",
        "metal": "18K Yellow Gold",
        "gemstone": "Ruby",
        "price": 54000.0,
        "description": "Faceted oval-cut crimson ruby held in a refined four-prong 18K yellow gold solitaire band.",
    },
    {
        "file": "images (8).jpg",
        "sku": "KISNA-RNG-109",
        "name": "Classic 22K Gold Couple Wedding Bands",
        "category": "Ring",
        "metal": "22K Yellow Gold",
        "gemstone": "None",
        "price": 68000.0,
        "description": "Pair of mirror-polish comfort-fit 22K yellow gold wedding bands designed for timeless everyday wear.",
    },
    {
        "file": "images (9).jpg",
        "sku": "KISNA-RNG-110",
        "name": "Imperial Pavé Diamond Crown Ring",
        "category": "Ring",
        "metal": "18K Yellow Gold",
        "gemstone": "Diamond",
        "price": 145000.0,
        "description": "Ornate royal cocktail ring featuring a prominent round solitaire diamond elevated over an openwork pavé-set yellow gold band.",
    },
    {
        "file": "images (10).jpg",
        "sku": "KISNA-NCK-111",
        "name": "Antique Temple Floral Gold Collar",
        "category": "Necklace",
        "metal": "22K Yellow Gold",
        "gemstone": "Ruby",
        "price": 320000.0,
        "description": "Heirloom-style antique gold collar necklace densely carved with intricate floral, paisley, and temple motifs.",
    },
    {
        "file": "images (11).jpg",
        "sku": "KISNA-EAR-112",
        "name": "Meenakari Emerald & Pearl Chandbali Drops",
        "category": "Earrings",
        "metal": "22K Yellow Gold",
        "gemstone": "Emerald & Pearl",
        "price": 92000.0,
        "description": "Festive gold floral chandbali earrings centered with rich green emerald cabochons and edged with delicate pearl clusters.",
    },
    {
        "file": "images (12).jpg",
        "sku": "KISNA-NCK-113",
        "name": "Maharani Bridal Kundan & Ruby Choker",
        "category": "Necklace",
        "metal": "22K Yellow Gold",
        "gemstone": "Kundan & Ruby",
        "price": 410000.0,
        "description": "Opulent bridal Kundan polki choker embellished with floral gold medallions and lush ruby bead fringes.",
    },
    {
        "file": "images (13).jpg",
        "sku": "KISNA-NCK-114",
        "name": "Ruby Teardrop Filigree Gold Necklace",
        "category": "Necklace",
        "metal": "22K Yellow Gold",
        "gemstone": "Ruby",
        "price": 275000.0,
        "description": "Openwork antique 22K gold statement necklace studded with cabochon rubies and cascading teardrop pendants.",
    },
    {
        "file": "images (14).jpg",
        "sku": "KISNA-EAR-115",
        "name": "Classic Polished 18K Gold Hoop Earrings",
        "category": "Earrings",
        "metal": "18K Yellow Gold",
        "gemstone": "None",
        "price": 42000.0,
        "description": "Sleek medium-sized everyday hoop earrings sculpted in high-polish 18K yellow gold with hinged snap closures.",
    },
    {
        "file": "images (15).jpg",
        "sku": "KISNA-NCK-116",
        "name": "Delicate Diamond Cluster Chain Necklace",
        "category": "Necklace",
        "metal": "18K White Gold",
        "gemstone": "Diamond",
        "price": 165000.0,
        "description": "Graceful 18K white gold chain necklace sparkling with graduated floral and round-cut diamond clusters.",
    },
    {
        "file": "images (16).jpg",
        "sku": "KISNA-BNG-117",
        "name": "Rajwada Carved Gold & Ruby Kada Bangle",
        "category": "Bangle",
        "metal": "22K Yellow Gold",
        "gemstone": "Ruby & Emerald",
        "price": 195000.0,
        "description": "Hand-engraved broad heritage 22K gold kada bangle featuring sculpted peacock and floral motifs with ruby and emerald highlights.",
    },
    {
        "file": "images (17).jpg",
        "sku": "KISNA-NCK-118",
        "name": "Traditional Gold Bead & Emerald Pendant Necklace",
        "category": "Necklace",
        "metal": "22K Yellow Gold",
        "gemstone": "Emerald & Ruby",
        "price": 260000.0,
        "description": "Tiered 22K gold bead necklace accented with a ruby floral clasp and a suspended emerald-and-pearl medallion pendant.",
    },
    {
        "file": "images (18).jpg",
        "sku": "KISNA-SET-119",
        "name": "Oxidized Silver Tribal Hasli & Jhumka Set",
        "category": "Necklace",
        "metal": "Sterling Silver",
        "gemstone": "None",
        "price": 18500.0,
        "description": "Artisanal oxidized sterling silver statement collar necklace with ghungroo fringes, paired with matching filigree jhumka earrings.",
    },
    {
        "file": "images (19).jpg",
        "sku": "KISNA-NCK-120",
        "name": "Navratna Inspired Turquoise & Ruby Gold Collar",
        "category": "Necklace",
        "metal": "22K Yellow Gold",
        "gemstone": "Turquoise & Ruby",
        "price": 285000.0,
        "description": "Vibrant handcrafted 22K gold filigree collar highlighted with sky-blue turquoise cabochons and a central pear-shaped ruby.",
    },
    {
        "file": "images (20).jpg",
        "sku": "KISNA-EAR-121",
        "name": "Pear-Cut Blue Sapphire Gold Drop Earrings",
        "category": "Earrings",
        "metal": "18K Yellow Gold",
        "gemstone": "Sapphire & Diamond",
        "price": 112000.0,
        "description": "Open teardrop 18K yellow gold earrings cradling deep blue pear-shaped sapphires accented with pavé diamonds.",
    },
    {
        "file": "images (21).jpg",
        "sku": "KISNA-SET-122",
        "name": "Classic Gold Fluted Necklace & Earring Set",
        "category": "Necklace",
        "metal": "22K Yellow Gold",
        "gemstone": "Ruby & Emerald",
        "price": 250000.0,
        "description": "Fluted 22K yellow gold collar necklace featuring a ruby-and-emerald centerpiece and matching ornate drop earrings.",
    },
    {
        "file": "images (22).jpg",
        "sku": "KISNA-EAR-123",
        "name": "Rose Gold Teardrop Halo Diamond Earrings",
        "category": "Earrings",
        "metal": "18K Rose Gold",
        "gemstone": "Diamond",
        "price": 64000.0,
        "description": "Modern 18K rose gold pear-shaped drop earrings framed by a delicate sparkling pavé diamond halo.",
    },
    {
        "file": "images (23).jpg",
        "sku": "KISNA-RNG-124",
        "name": "Timeless Four-Prong Solitaire Diamond Ring",
        "category": "Ring",
        "metal": "18K Yellow Gold",
        "gemstone": "Diamond",
        "price": 128000.0,
        "description": "Classic round brilliant diamond solitaire raised in a four-prong setting on a sleek 18K yellow gold band.",
    },
    {
        "file": "images (24).jpg",
        "sku": "KISNA-EAR-125",
        "name": "South Sea Pearl & Diamond Halo Drop Earrings",
        "category": "Earrings",
        "metal": "18K White Gold",
        "gemstone": "Pearl & Diamond",
        "price": 135000.0,
        "description": "Lustrous round white pearls encircled by sparkling double diamond halos on 18K white gold leverback drops.",
    },
    {
        "file": "images (25).jpg",
        "sku": "KISNA-SET-126",
        "name": "Rani Bridal Gold & Pearl Choker Suite",
        "category": "Necklace",
        "metal": "22K Yellow Gold",
        "gemstone": "Pearl & Ruby",
        "price": 315000.0,
        "description": "Festive 22K gold bridal necklace set featuring pearl-fringed geometric motifs, matching jhumka earrings, and statement ring.",
    },
]


def main() -> None:
    if not SRC_DIR.exists():
        raise FileNotFoundError(f"Source directory not found: {SRC_DIR}")

    catalog_data = []
    for item in ITEMS:
        img_path = SRC_DIR / item["file"]
        if not img_path.exists():
            raise FileNotFoundError(f"Missing image: {img_path}")

        catalog_data.append(
            {
                "sku": item["sku"],
                "name": item["name"],
                "category": item["category"],
                "metal": item["metal"],
                "gemstone": item["gemstone"],
                "price": item["price"],
                "currency": "INR",
                "description": item["description"],
                "image_file": item["file"],
                "image_url": f"/images/{quote(item['file'])}",
            }
        )

    CATALOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    CATALOG_PATH.write_text(json.dumps(catalog_data, indent=2), encoding="utf-8")
    print(f"Built KISNA catalog with {len(catalog_data)} verified items pointing to {SRC_DIR}")


if __name__ == "__main__":
    main()
