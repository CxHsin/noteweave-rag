from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Sequence

import httpx2 as httpx

from app.config import OPENAI_API_KEY, OPENAI_EMBEDDING_MODEL


@dataclass
class EmbeddingConfig:
    api_key: str = OPENAI_API_KEY
    model: str = OPENAI_EMBEDDING_MODEL


class EmbeddingService:
    def __init__(self, config: EmbeddingConfig | None = None) -> None:
        self.config = config or EmbeddingConfig()

    @property
    def enabled(self) -> bool:
        return bool(self.config.api_key)

    def embed_texts(self, texts: Sequence[str]) -> list[list[float]]:
        if not self.enabled:
            return []

        response = httpx.post(
            "https://api.openai.com/v1/embeddings",
            headers={
                "Authorization": f"Bearer {self.config.api_key}",
                "Content-Type": "application/json",
            },
            json={
                "input": list(texts),
                "model": self.config.model,
            },
            timeout=60.0,
        )
        response.raise_for_status()
        payload = response.json()
        return [item["embedding"] for item in payload["data"]]


def cosine_similarity(left: Sequence[float], right: Sequence[float]) -> float:
    if not left or not right or len(left) != len(right):
        return 0.0
    numerator = sum(a * b for a, b in zip(left, right))
    left_norm = math.sqrt(sum(a * a for a in left))
    right_norm = math.sqrt(sum(b * b for b in right))
    if left_norm == 0 or right_norm == 0:
        return 0.0
    return numerator / (left_norm * right_norm)
