"""
vimi CLI

Commands:
    vimi index <path> [--name <project-name>]
    vimi search <query> --project <name> [--top <n>] [--hybrid]
    vimi projects
    vimi watch <path> [--name <name>]
    vimi web [--host HOST] [--port N]
    vimi graph <path> [--name <name>]
    vimi backlinks <file> --project <name>
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from rich.console import Console
from rich.table import Table

console = Console()


def _cmd_index(args: argparse.Namespace) -> int:
    from vimi_search.indexer import index_project

    project_dir = Path(args.path).resolve()
    if not project_dir.is_dir():
        console.print(f"[red]Error:[/red] {project_dir} is not a directory")
        return 1

    name = args.name or project_dir.name
    console.print(f"[bold cyan]Indexing[/bold cyan] [yellow]{project_dir}[/yellow] as [bold]{name}[/bold] …")

    with console.status("Embedding chunks (first run downloads ~90 MB model) …"):
        total = index_project(project_dir, project_name=name)

    console.print(f"[green]✓[/green] Done — {total} chunks indexed into collection [bold]{name}[/bold]")
    console.print(f"  Index stored in [dim]~/.vimi/index/[/dim]")
    return 0


def _cmd_search(args: argparse.Namespace) -> int:
    from vimi_search.query import list_projects, search, search_hybrid

    projects = list_projects()
    if not projects:
        console.print("[red]No projects indexed yet.[/red] Run: vimi index <path>")
        return 1

    project = args.project
    if project is None:
        if len(projects) == 1:
            project = projects[0]
        else:
            console.print(f"[red]Multiple projects found.[/red] Specify one with --project. Available: {', '.join(projects)}")
            return 1

    if project not in projects:
        console.print(f"[red]Project '{project}' not found.[/red] Available: {', '.join(projects)}")
        return 1

    if args.hybrid:
        hits = search_hybrid(args.query, project=project, top_k=args.top)
        title = f'Results for "{args.query}" in [bold]{project}[/bold] [hybrid]'
    else:
        hits = search(args.query, project=project, top_k=args.top)
        title = f'Results for "{args.query}" in [bold]{project}[/bold]'

    table = Table(title=title, show_lines=True)
    table.add_column("Score", style="cyan", width=7, justify="right")
    table.add_column("File", style="yellow")
    table.add_column("Excerpt")

    for h in hits:
        excerpt = h["text"][:300].replace("\n", " ")
        table.add_row(str(h["score"]), h["file"], excerpt)

    console.print(table)
    return 0


def _cmd_projects(_args: argparse.Namespace) -> int:
    from vimi_search.query import list_projects

    projects = list_projects()
    if not projects:
        console.print("[dim]No projects indexed yet.[/dim] Run: vimi index <path>")
        return 0

    console.print("[bold]Indexed projects:[/bold]")
    for p in projects:
        console.print(f"  [cyan]•[/cyan] {p}")
    return 0


def _cmd_drop(args: argparse.Namespace) -> int:
    import chromadb
    from vimi_search.config import CHROMA_DIR

    client = chromadb.PersistentClient(path=str(CHROMA_DIR))
    client.delete_collection(args.project)
    console.print(f"[green]✓[/green] Dropped collection [bold]{args.project}[/bold]")
    return 0


def _cmd_watch(args: argparse.Namespace) -> int:
    from vimi_search.watcher import watch

    project_dir = Path(args.path).resolve()
    if not project_dir.is_dir():
        console.print(f"[red]Error:[/red] {project_dir} is not a directory")
        return 1

    watch(project_dir, project_name=args.name)
    return 0


def _cmd_web(args: argparse.Namespace) -> int:
    from vimi_search.web import serve
    serve(host=args.host, port=args.port)
    return 0


def _cmd_graph(args: argparse.Namespace) -> int:
    from vimi_search.graph import build_graph

    project_dir = Path(args.path).resolve()
    if not project_dir.is_dir():
        console.print(f"[red]Error:[/red] {project_dir} is not a directory")
        return 1

    name = args.name or project_dir.name
    with console.status(f"Building graph for [bold]{name}[/bold] …"):
        g = build_graph(project_dir, project_name=name)

    console.print(f"[green]✓[/green] Graph built — {len(g['nodes'])} nodes, {len(g['edges'])} edges")
    return 0


def _cmd_backlinks(args: argparse.Namespace) -> int:
    from vimi_search.graph import get_backlinks

    links = get_backlinks(args.file, args.project)
    if not links:
        console.print(f"[dim]No backlinks found for[/dim] {args.file}")
        return 0

    console.print(f"[bold]Backlinks to[/bold] {args.file}:")
    for lnk in links:
        console.print(f"  [cyan]•[/cyan] {lnk}")
    return 0


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="vimi",
        description="Semantic search across local project folders",
    )
    sub = parser.add_subparsers(dest="cmd", required=True)

    # index
    p_index = sub.add_parser("index", help="Index a project folder")
    p_index.add_argument("path", help="Path to project root")
    p_index.add_argument("--name", help="Override collection name (default: folder name)")

    # search
    p_search = sub.add_parser("search", help="Search an indexed project")
    p_search.add_argument("query", help="Natural language query")
    p_search.add_argument("--project", "-p", help="Project name (required if >1 project indexed)")
    p_search.add_argument("--top", "-n", type=int, default=5, help="Number of results (default: 5)")
    p_search.add_argument("--hybrid", action="store_true", default=False, help="Use hybrid BM25+semantic search")

    # projects
    sub.add_parser("projects", help="List all indexed projects")

    # drop
    p_drop = sub.add_parser("drop", help="Remove a project from the index")
    p_drop.add_argument("project", help="Project name to remove")

    # watch
    p_watch = sub.add_parser("watch", help="Watch a project directory and auto re-index on changes")
    p_watch.add_argument("path", help="Path to project root")
    p_watch.add_argument("--name", help="Override collection name")

    # web
    p_web = sub.add_parser("web", help="Start the Vimi web UI server")
    p_web.add_argument("--host", default="127.0.0.1", help="Bind host (default: 127.0.0.1)")
    p_web.add_argument("--port", type=int, default=7070, help="Port (default: 7070)")

    # graph
    p_graph = sub.add_parser("graph", help="Build the link graph for a project")
    p_graph.add_argument("path", help="Path to project root")
    p_graph.add_argument("--name", help="Override project name")

    # backlinks
    p_bl = sub.add_parser("backlinks", help="Show files that link to a given file")
    p_bl.add_argument("file", help="Relative file path within the project")
    p_bl.add_argument("--project", "-p", required=True, help="Project name")

    args = parser.parse_args()
    handlers = {
        "index": _cmd_index,
        "search": _cmd_search,
        "projects": _cmd_projects,
        "drop": _cmd_drop,
        "watch": _cmd_watch,
        "web": _cmd_web,
        "graph": _cmd_graph,
        "backlinks": _cmd_backlinks,
    }
    sys.exit(handlers[args.cmd](args))


if __name__ == "__main__":
    main()
