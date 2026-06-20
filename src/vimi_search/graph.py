"""
Graph — build a file relationship graph for all indexed file types.
- .py  files: import / from-import statements resolved to project files
- .md  files: [[WikiLink]] and [text](file.md) links
Persists to GRAPHS_DIR/<project>.json
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from vimi_search.config import EXTENSIONS, GRAPHS_DIR

_WIKI_RE = re.compile(r"\[\[([^\]|#]+?)(?:[|#][^\]]*?)?\]\]")
_MD_LINK_RE = re.compile(r"\[(?:[^\]]*?)\]\(([^)#? ]+?\.md)\)")
_PY_FROM_RE = re.compile(r"^from\s+([\w.]+)\s+import", re.MULTILINE)
_PY_IMPORT_RE = re.compile(r"^import\s+([\w.]+)", re.MULTILINE)
# TS/JS: import ... from './foo' or require('./foo')
_JS_IMPORT_RE = re.compile(r"""(?:import\s.*?\sfrom|require)\s*\(\s*['"]([^'"]+)['"]\s*\)|import\s+['"]([^'"]+)['"]""", re.MULTILINE)

_JS_EXTS = {".ts", ".tsx", ".js", ".jsx"}

_SKIP_DIRS = {
    "venv", "node_modules", "__pycache__", "dist", "build",
    "graphify-out", "var",
}

_SKIP_FILES = {
    "__init__.py",
    "__main__.py",
}


def _skip_path(p: Path, project_dir: Path) -> bool:
    return (
        any(part.startswith(".") for part in p.parts)
        or any(part in _SKIP_DIRS for part in p.parts)
        or any(part.endswith(".egg-info") for part in p.parts)
        or p.name in _SKIP_FILES
    )


def _build_module_map(py_files: list[Path], project_dir: Path) -> dict[str, str]:
    """Map dotted Python module name -> relative file path."""
    m: dict[str, str] = {}
    for f in py_files:
        parts = list(f.relative_to(project_dir).parts)
        if parts[0] == "src":
            parts = parts[1:]
        module = ".".join(parts)
        if module.endswith(".__init__.py"):
            module = module[: -len(".__init__.py")]
        elif module.endswith(".py"):
            module = module[: -len(".py")]
        m[module] = str(f.relative_to(project_dir))
    return m


def _resolve_module(module: str, module_map: dict[str, str]) -> str | None:
    """Walk up dotted-name until we find a match, or return None."""
    candidate = module
    while candidate:
        if candidate in module_map:
            return module_map[candidate]
        dot = candidate.rfind(".")
        if dot == -1:
            break
        candidate = candidate[:dot]
    return None


def extract_links(text: str) -> list[str]:
    """Return [[WikiLink]] and [text](file.md) targets from a markdown string."""
    return _WIKI_RE.findall(text) + _MD_LINK_RE.findall(text)


def build_graph(project_dir: Path, project_name: str | None = None) -> dict:
    """
    Scan all indexed files in project_dir, build nodes + edges, persist JSON.
    Returns the graph dict.
    """
    project_dir = project_dir.resolve()
    name = project_name or project_dir.name

    all_files = sorted({
        p
        for ext in EXTENSIONS
        for p in project_dir.rglob(f"*{ext}")
        if not _skip_path(p, project_dir)
    })

    py_files = [f for f in all_files if f.suffix == ".py"]
    md_files = [f for f in all_files if f.suffix == ".md"]
    js_files = [f for f in all_files if f.suffix in _JS_EXTS]
    all_rels = {str(f.relative_to(project_dir)) for f in all_files}

    module_map = _build_module_map(py_files, project_dir)
    title_map = {f.stem.lower(): str(f.relative_to(project_dir)) for f in md_files}

    outlinks: dict[str, list[str]] = {r: [] for r in all_rels}
    backlinks: dict[str, list[str]] = {r: [] for r in all_rels}
    edges_set: set[tuple[str, str]] = set()

    def _add_edge(src: str, tgt: str) -> None:
        if not tgt or tgt == src or tgt not in all_rels:
            return
        if (src, tgt) in edges_set:
            return
        edges_set.add((src, tgt))
        outlinks[src].append(tgt)
        if src not in backlinks[tgt]:
            backlinks[tgt].append(src)

    # Python import edges
    for f in py_files:
        rel = str(f.relative_to(project_dir))
        try:
            text = f.read_text(errors="replace")
        except Exception:
            continue
        for m in _PY_FROM_RE.finditer(text):
            _add_edge(rel, _resolve_module(m.group(1), module_map))
        for m in _PY_IMPORT_RE.finditer(text):
            _add_edge(rel, _resolve_module(m.group(1), module_map))

    # Markdown link edges
    for f in md_files:
        rel = str(f.relative_to(project_dir))
        try:
            text = f.read_text(errors="replace")
        except Exception:
            continue
        for target in _WIKI_RE.findall(text):
            tgt = title_map.get(target.lower()) or title_map.get(Path(target).stem.lower())
            _add_edge(rel, tgt)
        for target in _MD_LINK_RE.findall(text):
            try:
                tgt = str((f.parent / target).resolve().relative_to(project_dir))
            except (ValueError, OSError):
                tgt = title_map.get(Path(target).stem.lower())
            _add_edge(rel, tgt)

    # TypeScript/JavaScript import edges
    for f in js_files:
        rel = str(f.relative_to(project_dir))
        try:
            text = f.read_text(errors="replace")
        except Exception:
            continue
        for m in _JS_IMPORT_RE.finditer(text):
            specifier = m.group(1) or m.group(2)
            if not specifier or not specifier.startswith("."):
                continue  # skip node_modules/external imports
            base = (f.parent / specifier).resolve()
            # Try exact match first, then with common extensions
            tgt = None
            for candidate in [base, *[base.with_suffix(ext) for ext in _JS_EXTS]]:
                try:
                    crel = str(candidate.relative_to(project_dir))
                    if crel in all_rels:
                        tgt = crel
                        break
                except ValueError:
                    continue
            _add_edge(rel, tgt)

    nodes = []
    for f in all_files:
        rel = str(f.relative_to(project_dir))
        try:
            word_count = len(f.read_text(errors="replace").split())
        except Exception:
            word_count = 0
        nodes.append({
            "id": rel,
            "label": f.name,
            "size": word_count,
            "ext": f.suffix,
        })

    graph = {
        "project": name,
        "project_dir": str(project_dir),
        "nodes": nodes,
        "edges": [{"from": s, "to": t} for s, t in edges_set],
        "backlinks": backlinks,
    }

    GRAPHS_DIR.mkdir(parents=True, exist_ok=True)
    (GRAPHS_DIR / f"{name}.json").write_text(json.dumps(graph, indent=2))
    return graph


def load_graph(project_name: str) -> dict | None:
    path = GRAPHS_DIR / f"{project_name}.json"
    if not path.exists():
        return None
    return json.loads(path.read_text())


def get_backlinks(file_rel: str, project_name: str) -> list[str]:
    graph = load_graph(project_name)
    if graph is None:
        return []
    return graph.get("backlinks", {}).get(file_rel, [])
