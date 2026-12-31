"""NumPy direct-scan hybrid retriever with Reciprocal Rank Fusion (RRF).

30 float32 vectors of 384 dims = 46,080 bytes -> direct NumPy dot-product scan
runs in microseconds with zero vector-DB infrastructure.

RRF formula (1-indexed ranks):
    RRF = 1 / (60 + keyword_rank) + 1 / (60 + semantic_rank)
"""

from __future__ import annotations

import json
import math
import re
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, List, Optional, Set, Tuple

import numpy as np

from ..config import QUESTION_EXAMPLES_PATH, RRF_K, TOP_K_EXAMPLES

TOKEN_RE = re.compile(r"[a-z0-9]+")


@dataclass(frozen=True)
class QuestionExample:
    id: str
    field_id: str
    question: str
    keywords: Tuple[str, ...]
    tags: Tuple[str, ...]
    intent: str


@dataclass(frozen=True)
class RetrievedExample:
    example: QuestionExample
    keyword_rank: Optional[int]
    semantic_rank: Optional[int]
    keyword_score: float
    semantic_score: Optional[float]
    rrf_score: float


def compute_rrf(
    keyword_rank: Optional[int],
    semantic_rank: Optional[int],
    k: int = RRF_K,
) -> float:
    """Compute Reciprocal Rank Fusion score using 1-indexed ranks."""
    score = 1.0 / (k + keyword_rank) if keyword_rank is not None else 0.0
    if semantic_rank is not None:
        score += 1.0 / (k + semantic_rank)
    return score


def _tokenize(text: str) -> Set[str]:
    return set(TOKEN_RE.findall(text.lower()))


class BM25Index:
    """Immutable after construction. Only example text is indexed."""

    def __init__(self, examples: List[QuestionExample]):
        self.docs = [
            Counter(TOKEN_RE.findall(" ".join((e.question, *e.keywords, e.intent)).lower()))
            for e in examples
        ]
        self.df = Counter(t for doc in self.docs for t in doc)
        self.avg_length = sum(d.total() for d in self.docs) / max(len(self.docs), 1)

    def score(self, idx: int, terms: Set[str]) -> float:
        counts = self.docs[idx]
        k1, b = 1.2, 0.75
        norm = k1 * (1 - b + b * counts.total() / (self.avg_length or 1))
        score = 0.0
        for token in sorted(terms.intersection(counts)):
            df = self.df[token]
            idf = math.log1p((len(self.docs) - df + 0.5) / (df + 0.5))
            freq = counts[token]
            score += idf * (k1 + 1) * freq / (freq + norm)
        return score


class HybridRRFRetriever:
    """Filters examples strictly by open field, then ranks via keyword + semantic RRF."""

    def __init__(
        self,
        corpus_path: Path = QUESTION_EXAMPLES_PATH,
        rrf_k: int = RRF_K,
        top_k: int = TOP_K_EXAMPLES,
        min_semantic_score: float = 0.20,
    ) -> None:
        self.corpus_path = corpus_path
        self.rrf_k = rrf_k
        self.top_k = top_k
        self.min_semantic_score = min_semantic_score
        self._index: Optional[BM25Index] = None
        self._examples: Optional[List[QuestionExample]] = None
        self._embeddings: Optional[np.ndarray] = None

    def load_examples(self) -> List[QuestionExample]:
        if self._examples is None:
            with self.corpus_path.open("r", encoding="utf-8") as fh:
                raw = json.load(fh)
            parsed: List[QuestionExample] = []
            for item in raw.get("examples", []):
                parsed.append(
                    QuestionExample(
                        id=str(item["id"]),
                        field_id=str(item["field_id"]),
                        question=str(item["question"]),
                        keywords=tuple(str(k).lower() for k in item.get("keywords", [])),
                        tags=tuple(str(t).lower() for t in item.get("tags", [])),
                        intent=str(item.get("intent", "")),
                    )
                )
            self._index = BM25Index(parsed)
            self._examples = parsed
        return self._examples

    def _ensure_embeddings(self, embed_fn: Callable[[List[str]], np.ndarray]) -> np.ndarray:
        if self._embeddings is None:
            examples = self.load_examples()
            texts = [f"{ex.field_id}: {ex.question} {' '.join(ex.keywords)}" for ex in examples]
            vecs = np.asarray(embed_fn(texts), dtype=np.float32)
            norms = np.linalg.norm(vecs, axis=1, keepdims=True)
            norms = np.where(norms == 0.0, 1.0, norms)
            self._embeddings = (vecs / norms).astype(np.float32)
        return self._embeddings

    def retrieve(
        self,
        *,
        field_id: str,
        query_text: str,
        open_fields: Set[str],
        reason: Optional[str] = None,
        embed_fn: Optional[Callable[[List[str]], np.ndarray]] = None,
    ) -> Tuple[List[RetrievedExample], str]:
        """Return (top_examples, retrieval_mode) strictly scoped to open_fields.

        Returns ([], "weak_retrieval") if field is closed or no meaningful match exists.
        """
        if field_id not in open_fields:
            return [], "field_closed"

        all_examples = self.load_examples()
        eligible_indices = [
            idx
            for idx, ex in enumerate(all_examples)
            if ex.field_id == field_id
            and (
                reason is None
                or (reason in ex.tags and ("conflict" not in ex.tags or reason == "conflict"))
            )
        ]
        if not eligible_indices:
            return [], "no_eligible_examples"

        query_tokens = _tokenize(query_text)
        # 1. Keyword scores & 1-indexed ranks
        assert self._index is not None
        kw_scores = [(idx, self._index.score(idx, query_tokens)) for idx in eligible_indices]
        # Zero scores are abstentions, not votes in arbitrary ID order.
        kw_sorted = sorted(
            (p for p in kw_scores if p[1] > 0), key=lambda pair: (-pair[1], all_examples[pair[0]].id)
        )
        kw_rank_map = {idx: rank for rank, (idx, _) in enumerate(kw_sorted, start=1)}
        kw_score_map = {idx: score for idx, score in kw_scores}

        # 2. Optional semantic scores via direct NumPy dot-product scan
        sem_rank_map: dict[int, int] = {}
        sem_score_map: dict[int, float] = {}
        mode = "keyword_only"

        if embed_fn is not None:
            try:
                emb_matrix = self._ensure_embeddings(embed_fn)
                q_vec = np.asarray(embed_fn([query_text]), dtype=np.float32)
                q_norm = np.linalg.norm(q_vec, axis=1, keepdims=True)
                q_norm = np.where(q_norm == 0.0, 1.0, q_norm)
                q_vec = q_vec / q_norm
                sub_mat = emb_matrix[eligible_indices]
                sims = (sub_mat @ q_vec[0]).astype(np.float32)
                sem_pairs = [(eligible_indices[i], float(sims[i])) for i in range(len(eligible_indices))]
                sem_sorted = sorted(
                    (p for p in sem_pairs if p[1] >= self.min_semantic_score),
                    key=lambda pair: (-pair[1], all_examples[pair[0]].id),
                )
                sem_rank_map = {idx: rank for rank, (idx, _) in enumerate(sem_sorted, start=1)}
                sem_score_map = {idx: score for idx, score in sem_pairs}
                mode = "hybrid_rrf"
            except Exception:
                mode = "keyword_only_fallback"

        # 3. Combine with RRF
        fused: List[RetrievedExample] = []
        for idx in eligible_indices:
            kw_rank = kw_rank_map.get(idx)
            sem_rank = sem_rank_map.get(idx)
            if kw_rank is None and sem_rank is None:
                continue
            rrf = compute_rrf(kw_rank, sem_rank, k=self.rrf_k)
            fused.append(
                RetrievedExample(
                    example=all_examples[idx],
                    keyword_rank=kw_rank,
                    semantic_rank=sem_rank,
                    keyword_score=round(kw_score_map[idx], 4),
                    semantic_score=(round(sem_score_map[idx], 4) if idx in sem_score_map else None),
                    rrf_score=round(rrf, 6),
                )
            )

        fused.sort(key=lambda r: (-r.rrf_score, r.example.id))
        top_hits = fused[: self.top_k]

        # Weak-retrieval guard: if zero keyword hits AND semantic missing or below threshold
        best_kw = max((h.keyword_score for h in top_hits), default=0.0)
        best_sem = max(
            (h.semantic_score for h in top_hits if h.semantic_score is not None), default=None
        )
        if best_kw == 0.0 and (best_sem is None or best_sem < self.min_semantic_score):
            return [], "weak_retrieval"

        return top_hits, mode
