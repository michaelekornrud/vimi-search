"""Local semantic search across project folders."""
from vimi_search.graph import build_graph, get_backlinks, load_graph
from vimi_search.indexer import index_project
from vimi_search.query import list_projects, search, search_hybrid

__all__ = [
    "index_project",
    "list_projects",
    "search",
    "search_hybrid",
    "build_graph",
    "load_graph",
    "get_backlinks",
]
