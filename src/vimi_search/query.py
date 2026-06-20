"""
Query — semantic search against an indexed project collection.
"""
from __future__ import annotations

import re
from pathlib import Path

import chromadb
from rank_bm25 import BM25Okapi
from sentence_transformers import SentenceTransformer

from vimi_search.config import CHROMA_DIR, EMBED_MODEL

_model: SentenceTransformer | None = None

# Matches Python/JS/TS symbol definitions
_DEF_RE = re.compile(
    r"(?:^|\s)(?:class|def|function|const|let|var|interface|type|async\s+function)\s+(\w+)",
    re.MULTILINE,
)


def _get_model() -> SentenceTransformer:
    global _model
    if _model is None:
        _model = SentenceTransformer(EMBED_MODEL)
    return _model


def list_projects() -> list[str]:
    client = chromadb.PersistentClient(path=str(CHROMA_DIR))
    return [c.name for c in client.list_collections()]


def _normalise_query(query: str) -> str:
    """Strip file extension if the user typed one, lowercase and strip whitespace.
    e.g. 'usaspending.py' -> 'usaspending', 'usaspending' -> 'usaspending'
    """
    return Path(query.strip()).stem.lower()


def _structural_boost(query: str, file: str, text: str) -> float:
    """
    Return a multiplier > 1.0 when the query matches structural signals
    (filename stem, class/function/const names) rather than just content.
    File extension is ignored in both query and filename, so searching
    'usaspending' ranks 'usaspending.py' and 'usaspending.yml' equally.

    Priority (highest first):
      3.5 — query is exactly the file stem  (ignoring extension)
      2.5 — query matches a symbol definition (class/def/function/const/…)
      2.0 — query is a substring of the file stem
      1.0 — no structural match (plain content hit)
    """
    q = _normalise_query(query)
    stem = Path(file).stem.lower()

    if q == stem:
        return 3.5

    # Check defined symbol names in the chunk text
    defined_names = {m.group(1).lower() for m in _DEF_RE.finditer(text)}
    if q in defined_names:
        return 2.5

    if q in stem:
        return 2.0

    return 1.0


def _dedup_by_file(
    hits: list[dict],
    top_k: int,
    must_include: set[str] | None = None,
) -> list[dict]:
    """Keep only the best-scoring chunk per file, return up to top_k results.

    Files in *must_include* are guaranteed to appear in the output even if
    they would otherwise be pushed out by the top_k cut-off.
    """
    seen: dict[str, dict] = {}
    for hit in hits:
        f = hit["file"]
        if f not in seen or hit["score"] > seen[f]["score"]:
            seen[f] = hit

    ranked = sorted(seen.values(), key=lambda h: h["score"], reverse=True)

    if not must_include:
        return ranked[:top_k]

    guaranteed = [h for h in ranked if h["file"] in must_include]
    regular = [h for h in ranked if h["file"] not in must_include]
    combined = guaranteed[:top_k] + regular[: max(0, top_k - len(guaranteed[:top_k]))]
    return sorted(combined, key=lambda h: h["score"], reverse=True)


def search(
    query: str,
    project: str,
    top_k: int = 5,
) -> list[dict]:
    """
    Returns a list of dicts with keys: file, chunk, score, text.
    One result per file (best-matching chunk).
    """
    client = chromadb.PersistentClient(path=str(CHROMA_DIR))
    collection = client.get_collection(name=project)

    # Fetch extra candidates so dedup still yields top_k unique files
    n_fetch = min(collection.count(), top_k * 8)
    embedding = _get_model().encode([query]).tolist()
    results = collection.query(
        query_embeddings=embedding,
        n_results=max(n_fetch, 1),
        include=["documents", "metadatas", "distances"],
    )

    hits = []
    for doc, meta, dist in zip(
        results["documents"][0],
        results["metadatas"][0],
        results["distances"][0],
    ):
        base_score = 1 - dist  # cosine similarity
        boost = _structural_boost(query, meta["file"], doc)
        hits.append(
            {
                "file": meta["file"],
                "chunk": meta["chunk"],
                "score": round(base_score * boost, 4),
                "text": doc,
            }
        )

    # Guarantee filename-matching files appear — fetch their chunks if not
    # already in the candidate pool (they may rank low semantically)
    q_norm = _normalise_query(query)
    stem_matches = collection.get(
        where={"file_stem": {"$eq": q_norm}},
        include=["documents", "metadatas"],
    )
    must_include: set[str] = set()
    existing_files = {h["file"] for h in hits}
    for doc, meta in zip(stem_matches["documents"], stem_matches["metadatas"]):
        must_include.add(meta["file"])
        if meta["file"] not in existing_files:
            # File matched by name but fell outside the semantic pool.
            # Give it a synthetic base score so the boost places it near the top.
            boost = _structural_boost(query, meta["file"], doc)
            hits.append(
                {
                    "file": meta["file"],
                    "chunk": meta["chunk"],
                    "score": round(0.5 * boost, 4),
                    "text": doc,
                }
            )

    return _dedup_by_file(hits, top_k, must_include)


def search_hybrid(
    query: str,
    project: str,
    top_k: int = 5,
    alpha: float = 0.5,
) -> list[dict]:
    client = chromadb.PersistentClient(path=str(CHROMA_DIR))
    collection = client.get_collection(name=project)

    all_data = collection.get(include=["documents", "metadatas"])
    all_docs = all_data["documents"]
    all_metas = all_data["metadatas"]

    if not all_docs:
        return []

    # BM25 ranking
    tokenized = [doc.lower().split() for doc in all_docs]
    bm25 = BM25Okapi(tokenized)
    bm25_scores = bm25.get_scores(query.lower().split())
    # rank by descending score (0-based)
    bm25_ranked = sorted(range(len(all_docs)), key=lambda i: bm25_scores[i], reverse=True)
    bm25_rank_map = {idx: rank for rank, idx in enumerate(bm25_ranked)}

    # Semantic ranking — fetch enough candidates so dedup still yields top_k unique files
    n_sem = min(len(all_docs), max(top_k * 8, 20))
    embedding = _get_model().encode([query]).tolist()
    sem_results = collection.query(
        query_embeddings=embedding,
        n_results=n_sem,
        include=["documents", "metadatas", "distances"],
    )
    sem_metas = sem_results["metadatas"][0]
    sem_dists = sem_results["distances"][0]

    # Map (file, chunk) -> semantic rank
    sem_rank_map: dict[tuple, int] = {}
    for rank, (meta, dist) in enumerate(zip(sem_metas, sem_dists)):
        key = (meta["file"], meta["chunk"])
        sem_rank_map[key] = rank

    n = len(all_docs)
    # Compute RRF scores over all documents
    scores: dict[int, float] = {}
    for i in range(n):
        meta = all_metas[i]
        key = (meta["file"], meta["chunk"])
        sem_rank = sem_rank_map.get(key, n)
        bm25_rank = bm25_rank_map[i]
        scores[i] = alpha / (60 + sem_rank) + (1 - alpha) / (60 + bm25_rank)

    # Sort all chunks by score, then dedup by file
    all_sorted = sorted(range(n), key=lambda i: scores[i], reverse=True)

    q_norm = _normalise_query(query)
    must_include: set[str] = set()
    hits = []
    for i in all_sorted:
        meta = all_metas[i]
        boost = _structural_boost(query, meta["file"], all_docs[i])
        if Path(meta["file"]).stem.lower() == q_norm:
            must_include.add(meta["file"])
        hits.append(
            {
                "file": meta["file"],
                "chunk": meta["chunk"],
                "score": round(scores[i] * boost, 6),
                "text": all_docs[i],
            }
        )
    return _dedup_by_file(hits, top_k, must_include)
