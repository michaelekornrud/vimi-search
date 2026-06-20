"""
Indexer — walks a project folder, chunks files, embeds and stores in Chroma.
Supports incremental re-indexing: unchanged files are skipped and deleted
files are removed from the collection automatically.
"""
from __future__ import annotations

import hashlib
from pathlib import Path

import chromadb
from sentence_transformers import SentenceTransformer

from vimi_search.config import CHROMA_DIR, EMBED_MODEL, EXTENSIONS

_model: SentenceTransformer | None = None

_SKIP_DIRS = {
    "venv", "node_modules", "site-packages", "__pycache__",
    "dist", "build",
    "graphify-out",   # graphify analysis cache
    "var",            # raw data storage
}

# Files that are never worth indexing (boilerplate/empty by convention)
_SKIP_FILES = {
    "__init__.py",
    "__main__.py",
}


def _skip_path(p: Path) -> bool:
    return (
        any(part.startswith(".") for part in p.parts)
        or any(part in _SKIP_DIRS for part in p.parts)
        or any(part.endswith(".egg-info") for part in p.parts)
        or p.name in _SKIP_FILES
    )


def _get_model() -> SentenceTransformer:
    global _model
    if _model is None:
        _model = SentenceTransformer(EMBED_MODEL)
    return _model


def _chunk(text: str, size: int = 400, overlap: int = 80) -> list[str]:
    """Split text into overlapping word-chunks."""
    words = text.split()
    chunks = []
    i = 0
    while i < len(words):
        chunks.append(" ".join(words[i : i + size]))
        i += size - overlap
    return chunks or [""]


def _file_id(project: str, path: Path, chunk_idx: int) -> str:
    h = hashlib.md5(f"{project}:{path}:{chunk_idx}".encode()).hexdigest()[:12]
    return f"{project}:{path.name}:{chunk_idx}:{h}"


def index_project(project_dir: Path, project_name: str | None = None) -> int:
    """
    Incrementally index all supported files in *project_dir*.

    - New or modified files are embedded and stored.
    - Unchanged files are skipped (hash comparison).
    - Files that no longer exist are removed from the index.

    Returns the total number of active chunks in the collection.
    """
    project_dir = project_dir.resolve()
    name = project_name or project_dir.name

    client = chromadb.PersistentClient(path=str(CHROMA_DIR))
    collection = client.get_or_create_collection(
        name=name,
        metadata={"hnsw:space": "cosine"},
    )

    files = [
        p
        for ext in EXTENSIONS
        for p in project_dir.rglob(f"*{ext}")
        if not _skip_path(p)
    ]

    # Build a map of what's already indexed: rel_path -> {ids, hash}
    existing = collection.get(include=["metadatas"])
    indexed: dict[str, dict] = {}
    for chunk_id, meta in zip(existing["ids"], existing["metadatas"]):
        rel = meta["file"]
        stored_hash = meta.get("file_hash", "")
        if rel not in indexed:
            indexed[rel] = {"ids": [], "hash": stored_hash}
        indexed[rel]["ids"].append(chunk_id)

    current_rels: set[str] = set()
    total = 0

    for file in files:
        try:
            text = file.read_text(errors="replace")
        except Exception:
            continue

        rel = str(file.relative_to(project_dir))
        current_rels.add(rel)
        file_hash = hashlib.md5(text.encode()).hexdigest()

        # Skip files that haven't changed
        if rel in indexed and indexed[rel]["hash"] == file_hash:
            total += len(indexed[rel]["ids"])
            continue

        # Remove old chunks for modified files before re-indexing
        if rel in indexed:
            collection.delete(ids=indexed[rel]["ids"])

        chunks = _chunk(text)
        ids = [_file_id(name, file, i) for i in range(len(chunks))]
        embeddings = _get_model().encode(chunks, show_progress_bar=False).tolist()
        metadatas = [
            {
                "file": rel,
                "chunk": i,
                "project": name,
                "file_hash": file_hash,
                "file_stem": Path(rel).stem.lower(),
            }
            for i in range(len(chunks))
        ]

        batch = 100
        for start in range(0, len(ids), batch):
            collection.upsert(
                ids=ids[start : start + batch],
                embeddings=embeddings[start : start + batch],
                documents=chunks[start : start + batch],
                metadatas=metadatas[start : start + batch],
            )
        total += len(chunks)

    # Remove chunks for files that have been deleted from disk
    stale_ids = [
        chunk_id
        for rel, info in indexed.items()
        if rel not in current_rels
        for chunk_id in info["ids"]
    ]
    if stale_ids:
        collection.delete(ids=stale_ids)

    return total
