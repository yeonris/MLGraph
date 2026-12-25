"""기록을 두는 곳. 프로젝트 폴더의 .mlgraph/ontology.db 하나가 원본이다."""

from __future__ import annotations

import os
import sqlite3
from pathlib import Path

from mlgraph_knowledge.store import OntologyError, OntologyStore

FOLDER = ".mlgraph"


def _main_checkout(folder: Path) -> Path:
    """git worktree는 나중에 지워지므로 기록을 원래 저장소에 둔다."""
    mark = folder / ".git"
    if mark.is_file():
        target = Path(mark.read_text(encoding="utf-8", errors="replace").removeprefix("gitdir:").strip())
        target = (target if target.is_absolute() else folder / target).resolve()
        if target.parent.name == "worktrees" and target.parent.parent.name == ".git":
            return target.parents[2]
    return folder


def find_project(start: str | Path | None = None) -> Path:
    """MLGRAPH_PROJECT, 위쪽 폴더의 .mlgraph, git 저장소 맨 위, 지금 폴더 순으로 고른다."""
    if start is None and (env := os.environ.get("MLGRAPH_PROJECT")):
        return Path(env).resolve()
    here = Path(start or ".").resolve()
    for mark in (FOLDER, ".git"):
        for folder in (here, *here.parents):
            # 사용자 홈의 저장소까지 올라가 엉뚱한 곳에 기록하지 않는다.
            if (folder / mark).exists() and (folder != Path.home() or folder == here):
                return folder if mark == FOLDER else _main_checkout(folder)
    return here


def app_project() -> Path | None:
    """AI 앱이 연 폴더. 앱 하나에 한 번만 연결하고 모든 프로젝트에서 쓰려고 켤 때마다 찾는다. 모르면 None."""
    if os.environ.get("MLGRAPH_PROJECT"):
        return find_project()
    opened = os.environ.get("CLAUDE_PROJECT_DIR")  # Claude Code가 넣어 준다
    folder = find_project(opened or Path.cwd())
    if folder in (Path.home(), Path(folder.anchor)):
        return None
    # 앱이 알려 준 폴더가 아니면 프로젝트라는 표시가 있을 때만 믿는다.
    return folder if opened or (folder / FOLDER).exists() or (folder / ".git").exists() else None


def open_store(project: Path, create: bool = False) -> OntologyStore:
    path = project / FOLDER / "ontology.db"
    new = not path.exists()
    if new and not create:
        raise OntologyError(f"아직 기록이 없습니다: {project}")
    path.parent.mkdir(parents=True, exist_ok=True)
    store = OntologyStore(path)
    if new:
        from . import shared

        try:
            shared.register(project)
        except (OSError, sqlite3.Error):
            pass  # 목록에 못 넣어도 기록은 남아야 한다
    return store
