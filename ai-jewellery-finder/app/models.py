from __future__ import annotations

from typing import Any
from pydantic import BaseModel, Field


class JewelleryMetadata(BaseModel):
    sku: str
    name: str
    category: str
    metal: str
    gemstone: str = "None"
    price: float = 0.0
    currency: str = "INR"
    description: str = ""
    image_url: str = ""


class SearchMatch(BaseModel):
    id: str
    similarity: float
    match_percent: float
    metadata: dict[str, Any]


class SearchResponse(BaseModel):
    query_type: str
    top_k: int
    total_matches: int
    detected_category: str | None = None
    applied_category: str | None = None
    message: str | None = None
    matches: list[SearchMatch]


class TextSearchRequest(BaseModel):
    query: str = Field(..., min_length=2, max_length=300)
    top_k: int = Field(default=5, ge=1, le=20)
    category: str | None = None
    metal: str | None = None
    max_price: float | None = None
