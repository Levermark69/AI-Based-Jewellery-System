from __future__ import annotations

import json
import logging
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any
from urllib.parse import quote

from fastapi import FastAPI, File, Form, HTTPException, Query, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from PIL import Image, UnidentifiedImageError

from app.clip_embedder import CLIPEmbedder
from app.config import get_settings
from app.models import SearchResponse, TextSearchRequest
from app.pinecone_store import PineconeJewelleryStore

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
logger = logging.getLogger(__name__)

settings = get_settings()
embedder: CLIPEmbedder | None = None
vector_store: PineconeJewelleryStore | None = None

TEXT_CATEGORY_KEYWORDS: list[tuple[str, tuple[str, ...]]] = [
    ("Ring", ("ring", "rings", "solitaire band", "wedding band")),
    ("Necklace", ("necklace", "choker", "haram", "haar", "mangalsutra", "collar")),
    ("Earrings", ("earring", "earrings", "jhumka", "jhumkas", "stud", "studs", "chandbali", "hoop", "hoops")),
    ("Bangle", ("bangle", "bangles", "kada", "kadas")),
    ("Bracelet", ("bracelet", "bracelets", "tennis bracelet")),
    ("Pendant", ("pendant", "pendants", "locket")),
]


def infer_category_from_text(query: str) -> str | None:
    lowered = query.lower()
    for category, keywords in TEXT_CATEGORY_KEYWORDS:
        if any(kw in lowered for kw in keywords):
            return category
    return None


def get_embedder() -> CLIPEmbedder:
    global embedder
    if embedder is None:
        embedder = CLIPEmbedder(model_name=settings.clip_model_name)
    return embedder


def get_vector_store() -> PineconeJewelleryStore:
    global vector_store
    if vector_store is None:
        clip = get_embedder()
        vector_store = PineconeJewelleryStore(
            api_key=settings.pinecone_api_key,
            index_name=settings.pinecone_index_name,
            cloud=settings.pinecone_cloud,
            region=settings.pinecone_region,
            namespace=settings.pinecone_namespace,
            dimension=clip.embedding_dim,
            catalog_path=settings.catalog_path,
        )
    return vector_store


def load_catalog_items() -> list[dict[str, Any]]:
    if not settings.catalog_path.exists():
        return []
    try:
        items = json.loads(settings.catalog_path.read_text(encoding="utf-8"))
        return [{k: v for k, v in item.items() if k != "_vector"} for item in items]
    except Exception as exc:
        logger.warning("Could not read catalog: %s", exc)
        return []


@asynccontextmanager
async def lifespan(_: FastAPI):
    settings.images_dir.mkdir(parents=True, exist_ok=True)
    settings.static_dir.mkdir(parents=True, exist_ok=True)
    clip = get_embedder()
    clip._ensure_category_prototypes()
    store = get_vector_store()
    if store.is_pinecone_enabled:
        try:
            store.ensure_index_exists()
        except Exception as exc:
            logger.warning("Pinecone initialization deferred: %s", exc)
    else:
        logger.info("Using local vector store fallback with %d indexed items.", store.local_store.get_stats()["total_vectors"])
    yield


app = FastAPI(
    title="KISNA Diamond & Gold Jewellery — AI Finder",
    description="Visual jewellery search powered by CLIP embeddings and Pinecone TOP-K vector search.",
    version="1.2.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

settings.images_dir.mkdir(parents=True, exist_ok=True)
settings.static_dir.mkdir(parents=True, exist_ok=True)
app.mount("/images", StaticFiles(directory=str(settings.images_dir)), name="images")
app.mount("/static", StaticFiles(directory=str(settings.static_dir)), name="static")


@app.get("/", include_in_schema=False)
async def serve_frontend() -> FileResponse:
    return FileResponse(settings.static_dir / "index.html")


@app.get("/api/health")
async def health_check() -> dict[str, Any]:
    clip = get_embedder()
    store = get_vector_store()
    stats = store.get_stats()

    if store.is_pinecone_enabled and stats.get("mode") == "pinecone_serverless":
        pinecone_status = {"configured": True, "connected": True, **stats}
    else:
        pinecone_status = {
            "configured": store.is_pinecone_enabled,
            "connected": False,
            **stats,
        }

    return {
        "status": "ok",
        "company": "KISNA Diamond & Gold Jewellery",
        "images_dir": str(settings.images_dir),
        "clip_model": clip.model_name,
        "device": clip.device,
        "embedding_dim": clip.embedding_dim,
        "pinecone": pinecone_status,
    }


@app.get("/api/catalog")
async def get_catalog(
    category: str | None = Query(default=None),
    metal: str | None = Query(default=None),
    max_price: float | None = Query(default=None),
) -> dict[str, Any]:
    items = load_catalog_items()
    filtered = []
    for item in items:
        if category and category.lower() != "all" and item.get("category") != category:
            continue
        if metal and metal.lower() != "all" and item.get("metal") != metal:
            continue
        if max_price is not None and max_price > 0 and float(item.get("price", 0)) > float(max_price):
            continue
        filtered.append(item)

    return {
        "total": len(filtered),
        "images_dir": str(settings.images_dir),
        "items": filtered,
    }


@app.get("/api/catalog/filters")
async def get_catalog_filters() -> dict[str, list[str]]:
    categories: set[str] = {"Ring", "Necklace", "Earrings", "Bangle", "Bracelet", "Pendant"}
    metals: set[str] = set()

    for item in load_catalog_items():
        if item.get("category"):
            categories.add(item["category"])
        if item.get("metal"):
            metals.add(item["metal"])

    if not metals:
        metals = {"22K Yellow Gold", "18K Yellow Gold", "18K White Gold", "18K Rose Gold", "Platinum", "Sterling Silver"}

    return {
        "categories": sorted(categories),
        "metals": sorted(metals),
    }


@app.post("/api/search/image", response_model=SearchResponse)
async def search_by_image(
    file: UploadFile = File(...),
    top_k: int = Form(default=5),
    category: str | None = Form(default=None),
    metal: str | None = Form(default=None),
    max_price: float | None = Form(default=None),
) -> SearchResponse:
    clamped_k = max(1, min(top_k, settings.max_top_k))
    raw_bytes = await file.read()
    if not raw_bytes:
        raise HTTPException(status_code=400, detail="Uploaded image file is empty.")

    try:
        image = CLIPEmbedder.load_image_from_bytes(raw_bytes)
    except (UnidentifiedImageError, OSError) as exc:
        raise HTTPException(status_code=400, detail="Invalid image file. Please upload PNG, JPG, or WEBP.") from exc

    clip = get_embedder()
    query_vector = clip.embed_image(image)
    detected_category, confidence = clip.detect_jewellery_category(query_vector)
    logger.info("Detected jewellery type: %s (confidence=%.2f)", detected_category, confidence)

    if detected_category == "NonJewellery" and confidence >= 0.45:
        return SearchResponse(
            query_type="image",
            top_k=clamped_k,
            total_matches=0,
            detected_category="Non-Jewellery",
            applied_category=None,
            message="The uploaded image does not appear to be jewellery. Please upload a clear jewellery photo.",
            matches=[],
        )

    explicit_category = category if (category and category.lower() != "all") else None
    effective_category = explicit_category or (detected_category if detected_category != "NonJewellery" else None)

    try:
        store = get_vector_store()
        matches = store.search_top_k(
            query_vector=query_vector,
            top_k=clamped_k,
            category=effective_category,
            metal=metal,
            max_price=max_price,
            query_type="image",
            min_match_percent=18.0,
        )
    except ValueError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except Exception as exc:
        logger.exception("Pinecone TOP-K search failed")
        raise HTTPException(status_code=500, detail=f"Vector search failed: {exc}") from exc

    msg = None
    if not matches:
        cat_label = effective_category or "matching"
        msg = f"No accurate {cat_label} jewellery found in KISNA's database."

    return SearchResponse(
        query_type="image",
        top_k=clamped_k,
        total_matches=len(matches),
        detected_category=detected_category,
        applied_category=effective_category,
        message=msg,
        matches=matches,
    )


@app.post("/api/search/similar/{sku}", response_model=SearchResponse)
async def search_similar_by_sku(
    sku: str,
    top_k: int = Query(default=5, ge=1, le=20),
    category: str | None = Query(default=None),
    metal: str | None = Query(default=None),
    max_price: float | None = Query(default=None),
) -> SearchResponse:
    items = load_catalog_items()
    target = next((it for it in items if it.get("sku") == sku), None)
    if not target:
        raise HTTPException(status_code=404, detail=f"SKU '{sku}' not found in catalog.")

    img_path = settings.images_dir / target["image_file"]
    if not img_path.exists():
        raise HTTPException(status_code=404, detail=f"Image file missing: {img_path}")

    image = Image.open(img_path).convert("RGB")
    clip = get_embedder()
    query_vector = clip.embed_image(image)

    effective_category = category if (category and category.lower() != "all") else target.get("category")

    store = get_vector_store()
    matches = store.search_top_k(
        query_vector=query_vector,
        top_k=top_k,
        category=effective_category,
        metal=metal,
        max_price=max_price,
        query_type="image",
        min_match_percent=18.0,
    )
    msg = None if matches else f"No other matching {effective_category} items found."
    return SearchResponse(
        query_type="image",
        top_k=top_k,
        total_matches=len(matches),
        detected_category=target.get("category"),
        applied_category=effective_category,
        message=msg,
        matches=matches,
    )


@app.post("/api/search/text", response_model=SearchResponse)
async def search_by_text(payload: TextSearchRequest) -> SearchResponse:
    clamped_k = max(1, min(payload.top_k, settings.max_top_k))
    clip = get_embedder()
    query_vector = clip.embed_text(payload.query)

    explicit_category = payload.category if (payload.category and payload.category.lower() != "all") else None
    inferred_category = infer_category_from_text(payload.query)
    effective_category = explicit_category or inferred_category

    try:
        store = get_vector_store()
        matches = store.search_top_k(
            query_vector=query_vector,
            top_k=clamped_k,
            category=effective_category,
            metal=payload.metal,
            max_price=payload.max_price,
            query_type="text",
            min_match_percent=20.0,
        )
    except ValueError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except Exception as exc:
        logger.exception("Pinecone text search failed")
        raise HTTPException(status_code=500, detail=f"Vector search failed: {exc}") from exc

    msg = None
    if not matches:
        cat_label = effective_category or "matching"
        msg = f"No accurate {cat_label} jewellery found in KISNA's database for that description."

    return SearchResponse(
        query_type="text",
        top_k=clamped_k,
        total_matches=len(matches),
        detected_category=inferred_category,
        applied_category=effective_category,
        message=msg,
        matches=matches,
    )


@app.post("/api/catalog/add")
async def add_catalog_item(
    file: UploadFile = File(...),
    sku: str = Form(...),
    name: str = Form(...),
    category: str = Form(...),
    metal: str = Form(...),
    gemstone: str = Form(default="None"),
    price: float = Form(default=0.0),
    description: str = Form(default=""),
) -> dict[str, Any]:
    raw_bytes = await file.read()
    if not raw_bytes:
        raise HTTPException(status_code=400, detail="Product image is empty.")

    try:
        image = CLIPEmbedder.load_image_from_bytes(raw_bytes)
    except (UnidentifiedImageError, OSError) as exc:
        raise HTTPException(status_code=400, detail="Invalid product image.") from exc

    safe_sku = "".join(ch if ch.isalnum() or ch in ("-", "_") else "_" for ch in sku.strip())
    if not safe_sku:
        raise HTTPException(status_code=400, detail="SKU must contain alphanumeric characters.")

    ext = Path(file.filename or "item.png").suffix.lower()
    if ext not in {".png", ".jpg", ".jpeg", ".webp"}:
        ext = ".png"

    image_filename = f"{safe_sku}{ext}"
    image_path = settings.images_dir / image_filename
    image.save(image_path, quality=95)
    image_url = f"/images/{quote(image_filename)}"

    metadata = {
        "sku": safe_sku,
        "name": name.strip(),
        "category": category.strip(),
        "metal": metal.strip(),
        "gemstone": gemstone.strip(),
        "price": float(price),
        "currency": "INR",
        "description": description.strip(),
        "image_file": image_filename,
        "image_url": image_url,
    }

    clip = get_embedder()
    vector = clip.embed_image(image)

    try:
        store = get_vector_store()
        store.upsert_items([{"id": safe_sku, "values": vector, "metadata": metadata}])
    except ValueError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except Exception as exc:
        logger.exception("Failed to upsert item to Pinecone")
        raise HTTPException(status_code=500, detail=f"Pinecone upsert failed: {exc}") from exc

    return {"status": "indexed", "item": metadata}
