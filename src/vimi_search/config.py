"""
Shared config — paths and tunables.
"""
from pathlib import Path

# Where Chroma persists its index (one collection per project)
CHROMA_DIR = Path.home() / ".vimi" / "index"
CHROMA_DIR.mkdir(parents=True, exist_ok=True)

# Local embedding model (downloads ~90 MB on first run, then cached)
EMBED_MODEL = "all-MiniLM-L6-v2"

# File types to index
EXTENSIONS = [
    ".py", ".md", ".txt", ".toml", ".yaml", ".yml",
    ".json", ".rst", ".ts", ".tsx", ".js", ".jsx",
    ".html", ".css", ".sql",
]

GRAPHS_DIR = Path.home() / ".vimi" / "graphs"
GRAPHS_DIR.mkdir(parents=True, exist_ok=True)
