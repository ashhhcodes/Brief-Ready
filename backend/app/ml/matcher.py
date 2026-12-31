"""Lazy-loaded MiniLM paraphrase-to-field matcher with cosine + margin gating.

Core API startup and GET /health never import torch or sentence_transformers.
Close top-2 scores (top1 - top2 < min_margin) route to needs_review=True.
"""

from __future__ import annotations

import importlib.util
from typing import Callable, List, Optional, Tuple

import numpy as np

from ..config import (
    EMBEDDING_MODEL_NAME,
    EMBEDDING_REVISION,
    FIELD_PROTOTYPES,
    MIN_MATCH_MARGIN,
    MIN_MATCH_SCORE,
)
from ..engine.clause_splitter import Clause
from ..schemas import MLMatchCandidate, MLMatchRecord, Span

EmbedFn = Callable[[List[str]], np.ndarray]


def _l2_normalize(mat: np.ndarray) -> np.ndarray:
    norms = np.linalg.norm(mat, axis=1, keepdims=True)
    norms = np.where(norms == 0.0, 1.0, norms)
    return (mat / norms).astype(np.float32)


class LazyMiniLMMatcher:
    """Lazy wrapper around sentence-transformers/all-MiniLM-L6-v2 (384-dim)."""

    def __init__(
        self,
        model_name: str = EMBEDDING_MODEL_NAME,
        min_score: float = MIN_MATCH_SCORE,
        min_margin: float = MIN_MATCH_MARGIN,
        embed_fn: Optional[EmbedFn] = None,
    ) -> None:
        self.model_name = model_name
        self.min_score = min_score
        self.min_margin = min_margin
        self._embed_fn = embed_fn
        self._model = None
        self._field_ids: List[str] = list(FIELD_PROTOTYPES.keys())
        self._prototype_matrix: Optional[np.ndarray] = None

    def is_available(self) -> bool:
        """Check whether sentence_transformers is importable without loading weights."""
        if self._embed_fn is not None:
            return True
        return importlib.util.find_spec("sentence_transformers") is not None

    def is_loaded(self) -> bool:
        return self._model is not None or self._embed_fn is not None

    def ensure_loaded(self) -> Tuple[bool, Optional[str]]:
        if self._embed_fn is not None:
            return True, None
        if self._model is not None:
            return True, None
        if not self.is_available():
            return False, "sentence_transformers_not_installed"
        try:
            from sentence_transformers import SentenceTransformer  # type: ignore[import-not-found]

            revision = EMBEDDING_REVISION if self.model_name in {
                "all-MiniLM-L6-v2", "sentence-transformers/all-MiniLM-L6-v2"
            } else None
            self._model = SentenceTransformer(
                self.model_name, revision=revision, local_files_only=True
            )
            return True, None
        except Exception as exc:  # pragma: no cover - depends on local HF cache
            return False, f"model_load_failed:{type(exc).__name__}"

    def embed_texts(self, texts: List[str]) -> np.ndarray:
        """Return L2-normalized float32 embeddings of shape (len(texts), dim)."""
        if self._embed_fn is not None:
            arr = np.asarray(self._embed_fn(texts), dtype=np.float32)
            return _l2_normalize(arr)
        ok, reason = self.ensure_loaded()
        if not ok or self._model is None:
            raise RuntimeError(reason or "ml_unavailable")
        # Include special tokens. A truncated tail might reverse the meaning.
        encoded = self._model.tokenizer(
            texts, truncation=False, padding=False, verbose=False
        )
        if any(len(ids) > self._model.max_seq_length for ids in encoded["input_ids"]):
            raise OverflowError("minilm_sequence_too_long")
        vecs = self._model.encode(
            texts, convert_to_numpy=True, normalize_embeddings=True, show_progress_bar=False
        )
        return np.asarray(vecs, dtype=np.float32)

    def _ensure_prototypes(self) -> np.ndarray:
        if self._prototype_matrix is None:
            proto_texts = [FIELD_PROTOTYPES[fid] for fid in self._field_ids]
            self._prototype_matrix = self.embed_texts(proto_texts)
        return self._prototype_matrix

    def match_clauses(
        self, clauses: List[Clause]
    ) -> Tuple[List[MLMatchRecord], bool, Optional[str]]:
        """Score unmatched clauses against canonical field prototypes.

        Returns (match_records, ml_used, fallback_reason).
        Never auto-promotes uncertain/close matches to confirmed.
        """
        if not clauses:
            return [], self.is_loaded() and self.is_available(), (
                None if self.is_available() else "sentence_transformers_not_installed"
            )

        ok, reason = self.ensure_loaded()
        if not ok:
            return [], False, reason

        try:
            proto_mat = self._ensure_prototypes()
            clause_vecs = self.embed_texts([c.text for c in clauses])
            # Cosine similarity matrix: (num_clauses, num_fields)
            sims = clause_vecs @ proto_mat.T
        except OverflowError:
            return [], False, "minilm_sequence_too_long"
        except Exception as exc:
            return [], False, f"ml_inference_failed:{type(exc).__name__}"

        results: List[MLMatchRecord] = []
        for idx, clause in enumerate(clauses):
            scores = sims[idx]
            order = np.argsort(-scores)
            top_idx = int(order[0])
            second_idx = int(order[1]) if len(order) > 1 else top_idx

            top_score = float(scores[top_idx])
            second_score = float(scores[second_idx]) if len(order) > 1 else 0.0
            margin = top_score - second_score

            # Gate: require BOTH min_score and min_margin; otherwise route to needs_review
            accepted = (top_score >= self.min_score) and (margin >= self.min_margin)
            needs_review = not accepted

            candidates = [
                MLMatchCandidate(field_id=self._field_ids[int(i)], score=round(float(scores[int(i)]), 4))
                for i in order[:3]
            ]
            results.append(
                MLMatchRecord(
                    quote=clause.text,
                    span=Span(start=clause.start, end=clause.end),
                    source_index=clause.source_index,
                    top_field_id=self._field_ids[top_idx],
                    top_score=round(top_score, 4),
                    second_field_id=self._field_ids[second_idx],
                    second_score=round(second_score, 4),
                    margin=round(margin, 4),
                    accepted=accepted,
                    needs_review=needs_review,
                    candidates=candidates,
                )
            )

        return results, True, None
