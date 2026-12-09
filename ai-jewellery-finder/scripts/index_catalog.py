"""Batch-index the company jewellery catalog into Pinecone using CLIP image embeddings."""
from __future__ import annotations

import json
import sys
from pathlib import Path
from urllib.parse import quote

from PIL import Image

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

from app.clip_embedder import CLIPEmbedder
from app.config import get_settings
from app.pinecone_store import PineconeJewelleryStore


def main() -> None:
    settings = get_settings()
    if not settings.catalog_path.exists():
        raise FileNotFoundError(f"Catalog file not found: {settings.catalog_path}")

    catalog = json.loads(settings.catalog_path.read_text(encoding="utf-8"))
    if not catalog:
        print("Catalog is empty. Nothing to index.")
        return

    embedder = CLIPEmbedder(model_name=settings.clip_model_name)
    store = PineconeJewelleryStore(
        api_key=settings.pinecone_api_key,
        index_name=settings.pinecone_index_name,
        cloud=settings.pinecone_cloud,
        region=settings.pinecone_region,
        namespace=settings.pinecone_namespace,
        dimension=embedder.embedding_dim,
        catalog_path=settings.catalog_path,
    )
    store.ensure_index_exists()

    batch_size = 16
    records = []

    for start in range(0, len(catalog), batch_size):
        chunk = catalog[start : start + batch_size]
        images = []
        valid_items = []
        for item in chunk:
            img_path = settings.images_dir / item["image_file"]
            if not img_path.exists():
                print(f"[SKIP] Missing image for {item['sku']}: {img_path}")
                continue
            images.append(Image.open(img_path).convert("RGB"))
            valid_items.append(item)

        if not images:
            continue

        vectors = embedder.embed_images_batch(images)
        for item, vector in zip(valid_items, vectors):
            records.append(
                {
                    "id": item["sku"],
                    "values": vector,
                    "metadata": {
                        "sku": item["sku"],
                        "name": item["name"],
                        "category": item["category"],
                        "metal": item["metal"],
                        "gemstone": item.get("gemstone", "None"),
                        "price": float(item.get("price", 0.0)),
                        "currency": item.get("currency", "INR"),
                        "description": item.get("description", ""),
                        "image_file": item["image_file"],
                        "image_url": f"/images/{quote(item['image_file'])}",
                    },
                }
            )

    if records:
        upserted = store.upsert_items(records)
        mode = "Pinecone serverless" if store.is_pinecone_enabled else "local vector cache (Pinecone fallback)"
        print(f"Successfully indexed {upserted} KISNA jewellery items into {mode} ('{settings.pinecone_index_name}').")
    else:
        print("No valid items found to index.")


if __name__ == "__main__":
    main()
