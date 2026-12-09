from __future__ import annotations

import json
import logging
import time
from pathlib import Path
from typing import Any

import numpy as np

logger = logging.getLogger(__name__)


def calibrate_match_percent(raw_score: float, query_type: str = "image") -> float:
    """Map raw CLIP cosine similarity into an accurate 0.0% - 100.0% match score.

    Raw CLIP image-to-image cosine scores naturally sit above ~0.60 even for unrelated
    jewellery items; calibrating from [0.62, 1.00] ensures inaccurate items never show >80%
    while identical/near-identical pieces score 90%-100%.
    """
    if query_type == "text":
        floor, ceil, gamma = 0.18, 0.38, 1.1
    else:
        floor, ceil, gamma = 0.62, 1.00, 1.35

    if raw_score <= floor:
        return 0.0
    norm = min(1.0, (raw_score - floor) / (ceil - floor))
    return round(100.0 * (norm ** gamma), 1)


class LocalVectorStore:
    """Offline cosine-similarity vector store fallback for instant local testing without an API key."""

    def __init__(self, catalog_path: Path, dimension: int = 512) -> None:
        self.catalog_path = catalog_path
        self.dimension = dimension
        self.items: list[dict[str, Any]] = []
        self._load()

    def _load(self) -> None:
        if self.catalog_path.exists():
            try:
                self.items = json.loads(self.catalog_path.read_text(encoding="utf-8"))
            except Exception:
                self.items = []

    def save(self) -> None:
        self.catalog_path.parent.mkdir(parents=True, exist_ok=True)
        self.catalog_path.write_text(json.dumps(self.items, indent=2), encoding="utf-8")

    def upsert_items(self, records: list[dict[str, Any]]) -> int:
        for rec in records:
            item_id = rec["id"]
            vector = rec["values"]
            meta = rec.get("metadata", {})
            existing = next((it for it in self.items if it.get("sku") == item_id), None)
            if existing:
                existing.update(meta)
                existing["_vector"] = vector
            else:
                self.items.append({**meta, "sku": item_id, "_vector": vector})
        self.save()
        return len(records)

    def search_top_k(
        self,
        query_vector: list[float],
        top_k: int = 5,
        category: str | None = None,
        metal: str | None = None,
        max_price: float | None = None,
        query_type: str = "image",
        min_match_percent: float = 18.0,
    ) -> list[dict[str, Any]]:
        self._load()
        q = np.array(query_vector, dtype=np.float32)
        q_norm = np.linalg.norm(q)
        if q_norm > 0:
            q = q / q_norm

        scored = []
        for item in self.items:
            if category and category.lower() != "all" and item.get("category") != category:
                continue
            if metal and metal.lower() != "all" and item.get("metal") != metal:
                continue
            if max_price is not None and max_price > 0 and float(item.get("price", 0)) > float(max_price):
                continue

            vec = item.get("_vector")
            if vec is None:
                continue

            v = np.array(vec, dtype=np.float32)
            v_norm = np.linalg.norm(v)
            if v_norm > 0:
                v = v / v_norm

            sim = float(np.dot(q, v))
            pct = calibrate_match_percent(sim, query_type=query_type)
            if pct < min_match_percent:
                continue
            scored.append((sim, pct, item))

        scored.sort(key=lambda x: x[0], reverse=True)
        top = scored[:top_k]

        matches = []
        for sim, pct, item in top:
            clean_meta = {k: v for k, v in item.items() if k != "_vector"}
            matches.append(
                {
                    "id": item.get("sku", ""),
                    "similarity": round(sim, 4),
                    "match_percent": pct,
                    "metadata": clean_meta,
                }
            )
        return matches

    def get_stats(self) -> dict[str, Any]:
        count = sum(1 for it in self.items if "_vector" in it)
        return {
            "mode": "local_vector_cache",
            "dimension": self.dimension,
            "total_vectors": count,
            "namespace_vectors": count,
        }


class PineconeJewelleryStore:
    """Manages Pinecone vector index operations with graceful local fallback if API key is not configured."""

    def __init__(
        self,
        api_key: str,
        index_name: str,
        cloud: str = "aws",
        region: str = "us-east-1",
        namespace: str = "company-catalog",
        dimension: int = 512,
        catalog_path: Path | None = None,
    ) -> None:
        self.api_key = api_key.strip() if api_key else ""
        self.index_name = index_name
        self.cloud = cloud
        self.region = region
        self.namespace = namespace
        self.dimension = dimension
        self.catalog_path = catalog_path or (Path(__file__).resolve().parent.parent / "data" / "catalog.json")
        self.local_store = LocalVectorStore(self.catalog_path, dimension=dimension)
        self.is_pinecone_enabled = bool(self.api_key and self.api_key != "your_pinecone_api_key_here")
        self.pc = None
        self._index = None

        if self.is_pinecone_enabled:
            from pinecone import Pinecone

            self.pc = Pinecone(api_key=self.api_key)

    def ensure_index_exists(self) -> None:
        if not self.is_pinecone_enabled:
            return

        from pinecone import ServerlessSpec

        existing = {idx.name for idx in self.pc.list_indexes()}
        if self.index_name not in existing:
            logger.info("Creating Pinecone serverless index '%s'...", self.index_name)
            self.pc.create_index(
                name=self.index_name,
                dimension=self.dimension,
                metric="cosine",
                spec=ServerlessSpec(cloud=self.cloud, region=self.region),
            )
            while not self.pc.describe_index(self.index_name).status["ready"]:
                time.sleep(1)

    @property
    def index(self):
        if not self.is_pinecone_enabled:
            return None
        if self._index is None:
            self.ensure_index_exists()
            self._index = self.pc.Index(self.index_name)
        return self._index

    def upsert_items(self, records: list[dict[str, Any]], batch_size: int = 100) -> int:
        self.local_store.upsert_items(records)

        if self.is_pinecone_enabled and self.index:
            for start in range(0, len(records), batch_size):
                batch = records[start : start + batch_size]
                pinecone_batch = [
                    {
                        "id": r["id"],
                        "values": r["values"],
                        "metadata": {k: v for k, v in r.get("metadata", {}).items() if not k.startswith("_")},
                    }
                    for r in batch
                ]
                self.index.upsert(vectors=pinecone_batch, namespace=self.namespace)
        return len(records)

    def search_top_k(
        self,
        query_vector: list[float],
        top_k: int = 5,
        category: str | None = None,
        metal: str | None = None,
        max_price: float | None = None,
        query_type: str = "image",
        min_match_percent: float = 18.0,
    ) -> list[dict[str, Any]]:
        if self.is_pinecone_enabled and self.index:
            try:
                metadata_filter: dict[str, Any] = {}
                if category and category.lower() != "all":
                    metadata_filter["category"] = {"$eq": category}
                if metal and metal.lower() != "all":
                    metadata_filter["metal"] = {"$eq": metal}
                if max_price is not None and max_price > 0:
                    metadata_filter["price"] = {"$lte": float(max_price)}

                query_kwargs: dict[str, Any] = {
                    "namespace": self.namespace,
                    "vector": query_vector,
                    "top_k": top_k,
                    "include_metadata": True,
                }
                if metadata_filter:
                    query_kwargs["filter"] = metadata_filter

                response = self.index.query(**query_kwargs)
                matches = []
                for match in response.get("matches", []):
                    score = float(match.get("score", 0.0))
                    pct = calibrate_match_percent(score, query_type=query_type)
                    if pct < min_match_percent:
                        continue
                    matches.append(
                        {
                            "id": match["id"],
                            "similarity": round(score, 4),
                            "match_percent": pct,
                            "metadata": match.get("metadata", {}),
                        }
                    )
                return matches
            except Exception as exc:
                logger.warning("Pinecone query failed, falling back to local cosine search: %s", exc)

        return self.local_store.search_top_k(
            query_vector=query_vector,
            top_k=top_k,
            category=category,
            metal=metal,
            max_price=max_price,
            query_type=query_type,
            min_match_percent=min_match_percent,
        )

    def get_stats(self) -> dict[str, Any]:
        if self.is_pinecone_enabled and self.index:
            try:
                stats = self.index.describe_index_stats()
                namespaces = stats.get("namespaces", {})
                ns_count = namespaces.get(self.namespace, {}).get("vector_count", 0)
                return {
                    "mode": "pinecone_serverless",
                    "index_name": self.index_name,
                    "namespace": self.namespace,
                    "dimension": stats.get("dimension", self.dimension),
                    "total_vectors": stats.get("total_vector_count", 0),
                    "namespace_vectors": ns_count,
                }
            except Exception as exc:
                logger.warning("Could not fetch Pinecone stats: %s", exc)

        return self.local_store.get_stats()
