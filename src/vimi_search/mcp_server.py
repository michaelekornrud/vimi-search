"""
Vimi MCP server — exposes semantic search to Claude Code and VS Code Copilot.

Run via:  vimi-mcp
Or:       python -m vimi_search.mcp_server
"""
from __future__ import annotations

from mcp.server.fastmcp import FastMCP

mcp = FastMCP("vimi-search")


def _auto_project() -> str | None:
    """Return the sole indexed project name, or None if there are 0 or >1."""
    from vimi_search.query import list_projects
    projects = list_projects()
    return projects[0] if len(projects) == 1 else None


def _format_hits(hits: list[dict], query: str, mode: str) -> str:
    if not hits:
        return f"No results found for: {query}"
    lines = [f"Vimi {mode} search results for: {query}\n"]
    for i, h in enumerate(hits, 1):
        score_pct = round(h["score"] * 100, 1)
        lines.append(f"[{i}] {h['file']} (relevance: {score_pct}%)")
        lines.append(h["text"][:500])
        lines.append("")
    return "\n".join(lines)


@mcp.tool()
def vimi_search(
    query: str,
    project: str = "",
    top_k: int = 5,
) -> str:
    """
    Semantic search across an indexed project. Returns the most relevant
    code and documentation chunks for the given natural-language query.

    Args:
        query:   Natural language question or description.
        project: Vimi project name. Leave empty to auto-select if only one
                 project is indexed.
        top_k:   Number of results to return (default 5, max 20).
    """
    from vimi_search.query import search

    resolved = project or _auto_project()
    if not resolved:
        from vimi_search.query import list_projects
        return f"Multiple projects indexed — specify one: {list_projects()}"

    top_k = min(top_k, 20)
    hits = search(query, project=resolved, top_k=top_k)
    return _format_hits(hits, query, "semantic")


@mcp.tool()
def vimi_search_hybrid(
    query: str,
    project: str = "",
    top_k: int = 5,
) -> str:
    """
    Hybrid BM25 + semantic search. Better than pure semantic search when the
    query contains exact symbol names, function names, or specific keywords.

    Args:
        query:   Natural language question, or exact symbol/term to find.
        project: Vimi project name. Leave empty to auto-select.
        top_k:   Number of results to return (default 5, max 20).
    """
    from vimi_search.query import search_hybrid

    resolved = project or _auto_project()
    if not resolved:
        from vimi_search.query import list_projects
        return f"Multiple projects indexed — specify one: {list_projects()}"

    top_k = min(top_k, 20)
    hits = search_hybrid(query, project=resolved, top_k=top_k)
    return _format_hits(hits, query, "hybrid")


@mcp.tool()
def vimi_list_projects() -> str:
    """List all projects currently indexed in vimi."""
    from vimi_search.query import list_projects
    projects = list_projects()
    if not projects:
        return "No projects indexed yet. Run: vimi index <path>"
    return "Indexed projects:\n" + "\n".join(f"  • {p}" for p in projects)


def main() -> None:
    mcp.run()


if __name__ == "__main__":
    main()
