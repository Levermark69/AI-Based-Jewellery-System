from __future__ import annotations

import io
import logging
from typing import Any, Iterable

import numpy as np
import torch
from PIL import Image
from transformers import CLIPModel, CLIPProcessor

logger = logging.getLogger(__name__)

CATEGORY_PROMPT_GROUPS: dict[str, list[str]] = {
    "Ring": [
        "a photo of a finger ring",
        "a diamond or gold engagement ring",
        "a wedding band ring jewellery",
    ],
    "Necklace": [
        "a photo of a necklace around a neck or bust",
        "a gold or diamond bridal choker necklace worn on neck",
        "a necklace and earring jewellery set",
        "a gold haram or collar necklace",
    ],
    "Earrings": [
        "a pair of earrings without a necklace",
        "gold jhumka drop earrings or stud earrings",
        "a close-up photo of two matching earrings",
    ],
    "Bangle": [
        "a single rigid round gold bangle placed on a stone or stand",
        "a thick circular Indian gold kada bangle wristwear",
    ],
    "Bracelet": [
        "a flexible chain bracelet or tennis bracelet",
        "a wrist link bracelet jewellery",
    ],
    "Pendant": [
        "a single pendant locket without a heavy collar",
    ],
    "NonJewellery": [
        "a photo of an everyday object that is not jewellery",
        "a person face, landscape, food, animal, or vehicle",
    ],
}


class CLIPEmbedder:
    """Generates L2-normalized CLIP embeddings and predicts jewellery type."""

    def __init__(self, model_name: str = "openai/clip-vit-base-patch32") -> None:
        self.model_name = model_name
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        logger.info("Loading CLIP model '%s' on device '%s'...", model_name, self.device)
        self.model = CLIPModel.from_pretrained(model_name).to(self.device)
        self.processor = CLIPProcessor.from_pretrained(model_name)
        self.model.eval()
        self.embedding_dim = int(self.model.config.projection_dim)
        self._category_names: list[str] = []
        self._category_matrix: np.ndarray | None = None
        logger.info("CLIP model ready (embedding_dim=%d).", self.embedding_dim)

    @staticmethod
    def _extract_tensor(features: Any) -> torch.Tensor:
        if isinstance(features, torch.Tensor):
            return features
        if hasattr(features, "pooler_output") and features.pooler_output is not None:
            return features.pooler_output
        if hasattr(features, "last_hidden_state") and features.last_hidden_state is not None:
            return features.last_hidden_state[:, 0, :]
        if hasattr(features, "logits") and features.logits is not None:
            return features.logits
        if hasattr(features, "to_tuple"):
            return features.to_tuple()[0]
        return torch.as_tensor(features)

    @classmethod
    def _l2_normalize(cls, features: Any) -> np.ndarray:
        tensor = cls._extract_tensor(features)
        tensor = tensor / tensor.norm(p=2, dim=-1, keepdim=True).clamp(min=1e-12)
        return tensor.detach().cpu().numpy().astype(np.float32)

    @staticmethod
    def load_image_from_bytes(image_bytes: bytes) -> Image.Image:
        return Image.open(io.BytesIO(image_bytes)).convert("RGB")

    def embed_image(self, image: Image.Image) -> list[float]:
        rgb_image = image.convert("RGB")
        inputs = self.processor(images=rgb_image, return_tensors="pt").to(self.device)
        with torch.no_grad():
            features = self.model.get_image_features(**inputs)
        normalized = self._l2_normalize(features)[0]
        return normalized.tolist()

    def embed_images_batch(self, images: Iterable[Image.Image]) -> list[list[float]]:
        rgb_images = [img.convert("RGB") for img in images]
        if not rgb_images:
            return []
        inputs = self.processor(images=rgb_images, return_tensors="pt", padding=True).to(self.device)
        with torch.no_grad():
            features = self.model.get_image_features(**inputs)
        normalized = self._l2_normalize(features)
        return [row.tolist() for row in normalized]

    def embed_text(self, text: str) -> list[float]:
        inputs = self.processor(text=[text], return_tensors="pt", padding=True, truncation=True).to(self.device)
        with torch.no_grad():
            features = self.model.get_text_features(**inputs)
        normalized = self._l2_normalize(features)[0]
        return normalized.tolist()

    def _ensure_category_prototypes(self) -> None:
        if self._category_matrix is not None:
            return
        names: list[str] = []
        proto_vecs: list[np.ndarray] = []
        for cat_name, prompts in CATEGORY_PROMPT_GROUPS.items():
            vecs = np.array([self.embed_text(p) for p in prompts], dtype=np.float32)
            mean_vec = vecs.mean(axis=0)
            norm = float(np.linalg.norm(mean_vec))
            if norm > 0:
                mean_vec = mean_vec / norm
            names.append(cat_name)
            proto_vecs.append(mean_vec)
        self._category_names = names
        self._category_matrix = np.array(proto_vecs, dtype=np.float32)

    def detect_jewellery_category(self, image_vector: list[float]) -> tuple[str, float]:
        """Classify an image embedding into its jewellery type (or NonJewellery) with softmax confidence."""
        self._ensure_category_prototypes()
        assert self._category_matrix is not None
        q = np.array(image_vector, dtype=np.float32)
        q_norm = float(np.linalg.norm(q))
        if q_norm > 0:
            q = q / q_norm
        scores = self._category_matrix @ q
        logits = scores * 100.0
        exp = np.exp(logits - np.max(logits))
        probs = exp / exp.sum()
        best_idx = int(np.argmax(probs))
        return self._category_names[best_idx], float(probs[best_idx])
