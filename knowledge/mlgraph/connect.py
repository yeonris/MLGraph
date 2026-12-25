"""AI 앱의 설정 파일에 MCP 서버를 적는다. 앱마다 한 번이면 모든 프로젝트에서 쓴다. 다른 설정은 그대로 두고, 고치기 전 파일을 .bak으로 남긴다."""

from __future__ import annotations

import json
import os
import re
import shutil
import sys
import tomllib
from pathlib import Path
from typing import Any

CLIENTS = {"claude-code": "Claude Code", "claude-desktop": "Claude Desktop", "codex": "Codex"}
NAME = "mlgraph"


class ConnectError(RuntimeError):
    pass


def server_entry(client: str, project: Path | None = None) -> dict[str, Any]:
    """project를 주지 않으면 앱이 연 폴더를 서버가 켜질 때마다 찾는다."""
    only = ["--project", str(project)] if project else []
    return {"command": sys.executable, "args": ["-m", "mlgraph", "serve", *only, "--client", CLIENTS[client]]}


def desktop_config() -> Path:
    if sys.platform == "win32":
        # Microsoft Store 방식으로 설치한 앱은 설정을 자기 폴더에 따로 둔다.
        packages = Path(os.environ.get("LOCALAPPDATA", "")) / "Packages"
        stores = sorted(packages.glob("Claude_*/LocalCache/Roaming/Claude")) if packages.is_dir() else []
        return (stores[0] if stores else Path(os.environ["APPDATA"]) / "Claude") / "claude_desktop_config.json"
    if sys.platform == "darwin":
        return Path.home() / "Library/Application Support/Claude/claude_desktop_config.json"
    return Path.home() / ".config/Claude/claude_desktop_config.json"


def config_path(client: str, project: Path | None = None) -> Path:
    """앱의 사용자 설정. project를 주면 그 폴더의 설정."""
    if project:
        if client == "claude-desktop":
            raise ConnectError("Claude Desktop의 채팅에는 폴더별 설정이 없습니다. --here 없이 연결하세요")
        return project / (".mcp.json" if client == "claude-code" else ".codex/config.toml")
    if client == "claude-code":
        return Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home()) / ".claude.json"
    if client == "codex":
        return Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex") / "config.toml"
    return desktop_config()


def installed() -> list[str]:
    """이 컴퓨터에서 써 본 앱. Claude Desktop의 Code 탭은 Claude Code와 설정을 함께 쓰므로 따로 연결하지 않는다."""
    return [c for c in ("claude-code", "codex") if (p := config_path(c)).exists() or c == "codex" and p.parent.is_dir()]


def _json(text: str, entry: dict[str, Any], path: Path) -> str:
    try:
        data = json.loads(text) if text.strip() else {}
    except json.JSONDecodeError as exc:
        raise ConnectError(f"{path}이(가) 올바른 JSON이 아니라 고치지 않았습니다: {exc}") from exc
    if not isinstance(data, dict) or not isinstance(data.setdefault("mcpServers", {}), dict):
        raise ConnectError(f"{path}의 모양이 예상과 달라 고치지 않았습니다")
    old = data["mcpServers"].get(NAME)
    if old and "mlgraph" not in (old.get("args") or []):
        raise ConnectError(f"{path}에 {NAME}이라는 다른 서버가 이미 있습니다")
    data["mcpServers"][NAME] = entry
    return json.dumps(data, ensure_ascii=False, indent=2) + "\n"


def _toml(text: str, entry: dict[str, Any], path: Path) -> str:
    try:
        servers = tomllib.loads(text).get("mcp_servers", {})
    except tomllib.TOMLDecodeError as exc:
        raise ConnectError(f"{path}이(가) 올바른 TOML이 아니라 고치지 않았습니다: {exc}") from exc
    if servers.get(NAME) == entry:
        return text
    old = re.compile(r"^\[mcp_servers\.mlgraph\]\ncommand = .*\nargs = \[.*\]\n(?=\s*(?:\[|\Z))", re.M)
    if NAME in servers and "mlgraph" in (servers[NAME].get("args") or []) and old.search(text):
        text = old.sub("", text)  # 우리가 쓴 모양 그대로일 때만 바꾼다
    elif NAME in servers:
        raise ConnectError(f"{path}에 [mcp_servers.{NAME}]이 이미 있습니다. 그 부분을 지우고 다시 실행하세요")
    quote = lambda s: json.dumps(s, ensure_ascii=False)  # noqa: E731  TOML 문자열은 JSON과 같은 규칙으로 쓸 수 있다
    block = f"[mcp_servers.{NAME}]\ncommand = {quote(entry['command'])}\nargs = [{', '.join(map(quote, entry['args']))}]\n"
    return text + ("\n" if text.endswith("\n") else "\n\n" if text else "") + block


def inspect(client: str, project: Path) -> dict[str, Any]:
    """이 폴더를 열었을 때 앱이 MLGraph를 쓸 수 있는지 설정 파일로 본다. 파일은 고치지 않는다."""
    out: dict[str, Any] = {"client": client, "path": None, "state": "none", "why": "연결하지 않음", "entry": None}
    for path in ([config_path(client, project)] if client != "claude-desktop" else []) + [config_path(client)]:  # 폴더 설정이 먼저다
        if not path.exists():
            continue
        try:
            text = path.read_text(encoding="utf-8-sig")
            data = tomllib.loads(text).get("mcp_servers", {}) if client == "codex" else json.loads(text or "{}").get("mcpServers", {})
            mine = [e for e in data.values() if "mlgraph" in (e.get("args") or [])]
        except (ValueError, AttributeError, OSError) as exc:
            return out | {"path": path, "state": "broken", "why": f"설정 파일을 읽을 수 없음: {exc}"}
        for e in mine:
            only = e["args"][e["args"].index("--project") + 1] if "--project" in e["args"] else None
            if only and Path(only) != project:
                continue
            if not shutil.which(e["command"]):
                return out | {"path": path, "state": "broken", "why": f"Python이 없음: {e['command']}. mlgraph connect를 다시 실행하세요", "entry": e}
            return out | {"path": path, "state": "ready", "why": "설정됨", "entry": e}
    return out


def probe(entry: dict[str, Any], timeout: float = 30) -> int:
    """설정에 적힌 그대로 서버를 켜서 도구 수를 센다. 답이 없으면 오류를 낸다."""
    import anyio
    from mcp import Client, StdioServerParameters

    env = {"MLGRAPH_HOME": os.environ["MLGRAPH_HOME"]} if "MLGRAPH_HOME" in os.environ else None

    async def go() -> int:
        with anyio.fail_after(timeout):
            async with Client(StdioServerParameters(command=entry["command"], args=entry["args"], env=env)) as c:
                return len((await c.list_tools()).tools)

    try:
        return anyio.run(go)
    except Exception as exc:
        while isinstance(exc, BaseExceptionGroup) and exc.exceptions:
            exc = exc.exceptions[0]
        raise ConnectError(f"서버가 답하지 않음: {type(exc).__name__} {exc}".strip()) from exc


def connect(client: str, project: Path | None = None, dry_run: bool = False) -> tuple[Path, dict[str, Any], bool]:
    """(설정 파일, 넣은 항목, 바뀌었는지). project를 주면 그 폴더에서만 쓴다."""
    path, entry = config_path(client, project), server_entry(client, project)
    before = path.read_text(encoding="utf-8-sig") if path.exists() else ""
    after = (_toml if client == "codex" else _json)(before, entry, path)
    changed = after != before
    if changed and not dry_run:
        path.parent.mkdir(parents=True, exist_ok=True)
        if path.exists():
            shutil.copy2(path, path.with_name(path.name + ".bak"))
        # 앱도 이 파일을 쓰므로 반쯤 쓴 파일을 읽지 않게 한 번에 바꾼다.
        temp = path.with_name(path.name + ".mlgraph-tmp")
        temp.write_text(after, encoding="utf-8", newline="\n")
        os.replace(temp, path)
    return path, entry, changed
