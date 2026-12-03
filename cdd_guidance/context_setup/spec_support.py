"""Fakes for the context index's two outside boundaries, so unit specs embed and search with neither the OpenAI API nor
the FAISS library: *HashEmbeddings* makes a vector from each text's hash, and *ListedVectors* keeps an index's vectors as
a JSON list and measures a query against every one by L2 distance, as a FAISS flat index does."""

from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

# Small vectors keep the fakes fast; nothing reads their size.
_DIMENSIONS = 16
# Each dimension takes four bits of the text's hash.
_BITS_PER_DIMENSION = 4
_LARGEST_NIBBLE = 15.0


class HashEmbeddings:
    """The same unit vector for the same text, made from its hash: an embedding provider that needs no API."""

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        return [self.embed_query(text) for text in texts]

    def embed_query(self, text: str) -> list[float]:
        digest = int(hashlib.sha256(text.encode()).hexdigest(), 16)
        values = [float((digest >> (dimension * _BITS_PER_DIMENSION)) & 0xF) / _LARGEST_NIBBLE for dimension in range(_DIMENSIONS)]
        length = math.sqrt(sum(value * value for value in values)) or 1.0
        return [value / length for value in values]


class ListedVectors:
    """An index's vectors as a plain list, saved as JSON: a vector kind for unit specs, which ranks as FAISS's flat index
    does without loading its library."""

    def __init__(self, vectors: list[list[float]]) -> None:
        self._vectors = vectors

    @classmethod
    def from_embeddings(cls, embeddings: list[list[float]]) -> ListedVectors:
        return cls([list(embedding) for embedding in embeddings])

    @classmethod
    def load(cls, path: Path) -> ListedVectors:
        return cls(json.loads(path.read_text(encoding="utf-8")))

    @property
    def count(self) -> int:
        return len(self._vectors)

    def nearest(self, query: list[float], top_k: int) -> list[tuple[float, int]]:
        """(squared L2 distance, position) of the top_k nearest vectors, as FAISS's flat index answers them."""
        measured = [(sum((left - right) ** 2 for left, right in zip(vector, query)), position) for position, vector in enumerate(self._vectors)]
        return sorted(measured)[:top_k]

    def save(self, path: Path) -> None:
        path.write_text(json.dumps(self._vectors), encoding="utf-8")
