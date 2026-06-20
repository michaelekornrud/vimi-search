"""Watch a project directory and re-index + rebuild graph on file changes."""
from __future__ import annotations

import time
from pathlib import Path

from watchdog.events import FileSystemEventHandler
from watchdog.observers import Observer

from vimi_search.config import EXTENSIONS


class _Handler(FileSystemEventHandler):
    def __init__(self, project_name: str) -> None:
        self._dirty = False
        self._md_dirty = False
        self._name = project_name

    def on_any_event(self, event) -> None:
        if event.is_directory:
            return
        src = getattr(event, "src_path", "")
        ext = Path(src).suffix
        if ext in EXTENSIONS:
            self._dirty = True
        if ext == ".md":
            self._md_dirty = True


def watch(project_dir: Path, project_name: str | None = None) -> None:
    project_dir = project_dir.resolve()
    name = project_name or project_dir.name

    from vimi_search.graph import build_graph
    from vimi_search.indexer import index_project

    handler = _Handler(name)
    observer = Observer()
    observer.schedule(handler, str(project_dir), recursive=True)
    observer.start()
    print(f"Watching {project_dir} (Ctrl+C to stop)")

    try:
        while True:
            time.sleep(2)
            if handler._dirty:
                total = index_project(project_dir, project_name=name)
                print(f"↺ Re-indexed {total} chunks")
                handler._dirty = False
            if handler._md_dirty:
                build_graph(project_dir, project_name=name)
                handler._md_dirty = False
    except KeyboardInterrupt:
        pass
    finally:
        observer.stop()
        observer.join()
