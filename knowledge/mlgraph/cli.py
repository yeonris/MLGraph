"""명령줄. connect로 한 번 연결하면 나머지는 AI 앱과 학습 코드가 알아서 쓴다."""

from __future__ import annotations

import argparse
import json
import re
import sqlite3
import sys
from pathlib import Path

from mlgraph_knowledge.schema import LINKS, RELATIONS
from mlgraph_knowledge.store import OntologyError

from . import data, query, record, shared, wiki
from .connect import CLIENTS, ConnectError, connect, inspect, installed, probe
from .project import app_project, find_project, open_store

NEXT = {
    "claude-code": "Claude Code를 새로 여세요. Claude Desktop의 Code 탭에서도 함께 쓸 수 있습니다.",
    "claude-desktop": "Claude Desktop을 완전히 끈 뒤 다시 켜세요. 채팅에서는 프로젝트 이름을 말하면 됩니다.",
    "codex": "Codex를 새로 여세요.",
}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="mlgraph", description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    def command(name: str, text: str) -> argparse.ArgumentParser:
        p = sub.add_parser(name, help=text, description=text)
        p.add_argument("--project", type=Path, help="프로젝트 폴더. 없으면 지금 폴더에서 찾는다")
        return p

    p = command("init", "이 폴더를 미리 프로젝트로 추가하거나 이름을 바꾼다. 첫 실험을 기록하면 저절로 추가되므로 꼭 할 필요는 없다")
    p.add_argument("--name", help="목록에 보일 프로젝트 이름")
    p = command("ui", "기록을 화면으로 본다. 이 컴퓨터에서만 열린다")
    p.add_argument("--port", type=int, default=7878)
    p.add_argument("--no-open", action="store_true", help="브라우저를 열지 않는다")
    p = command("connect", "AI 앱에 연결한다. 컴퓨터마다 한 번이면 모든 프로젝트에서 쓴다")
    p.add_argument("client", nargs="?", choices=CLIENTS, help="없으면 이 컴퓨터에서 써 본 Claude Code와 Codex에 모두 연결한다")
    p.add_argument("--here", action="store_true", help="이 프로젝트에서만 쓴다")
    p.add_argument("--dry-run", action="store_true", help="파일을 고치지 않고 넣을 내용만 보여준다")
    p = command("serve", "MCP 서버를 켠다. AI 앱이 부르는 명령이다")
    p.add_argument("--client", default="AI", help="기록에 남길 앱 이름")
    command("projects", "추가한 프로젝트를 모두 보여준다")
    command("check", "AI 앱 연결을 확인한다. 서버를 실제로 켜 본다")
    p = command("wiki", "여러 프로젝트가 함께 쓰는 Wiki에서 찾는다")
    p.add_argument("text", nargs="?", default="")
    p.add_argument("--read", metavar="제목", help="문서 하나를 읽는다")
    p.add_argument("--version", type=int, help="--read나 --restore에서 쓸 판")
    p.add_argument("--restore", metavar="제목", help="문서를 --version의 판으로 되돌린다. 지금 판도 남는다")
    p.add_argument("--export", type=Path, metavar="폴더", help="마크다운 파일로 내보낸다")
    p.add_argument("--remove", metavar="K-번호|제목", help="근거 하나나 문서 하나를 지운다. 되돌릴 수 없다")
    p = command("share", "이 프로젝트에서 Wiki에 쓸 수 있게 할지 정한다")
    p.add_argument("value", choices=("on", "off"))
    command("status", "기록을 요약한다")
    p = command("show", "실험 하나를 자세히 본다")
    p.add_argument("id")
    p = command("findings", "데이터에서 알게 된 것과 피처를 본다")
    p.add_argument("text", nargs="?", help="찾을 글자나 id")
    p = command("remove", "잘못 넣은 실험, 가설, 해석, 결론, 제안, 발견, 피처를 지운다")
    p.add_argument("id")
    p = command("unlink", "잘못 이은 연결을 지운다. 예: mlgraph unlink exp-005 motivated_by exp-001")
    p.add_argument("id")
    p.add_argument("kind", choices=[*LINKS, "adds", "removes"])
    p.add_argument("target")
    args = parser.parse_args(argv)

    if args.command != "serve":  # serve의 입출력은 MCP가 쓴다
        for stream in (sys.stdout, sys.stderr):
            if hasattr(stream, "reconfigure"):
                stream.reconfigure(encoding="utf-8")
    try:
        if args.project and not args.project.is_dir():
            raise ConnectError(f"폴더가 없습니다: {args.project}")
        project = args.project.resolve() if args.project else find_project()
        if args.command == "serve":
            from .server import make_server

            make_server(project if args.project else app_project(), args.client).run()
        elif args.command == "ui":
            from .ui import serve

            serve(project, args.port, not args.no_open)
        elif args.command == "init":
            open_store(project, create=True).close()
            shared.register(project, args.name)
            print(f"{project}을(를) 추가했습니다.")
        elif args.command == "projects":
            for p in shared.projects():
                seen = ", ".join(f"{c} {t[:16].replace('T', ' ')}" for c, t in p["seen"].items()) or "없음"
                print(f"{p['name']} | {p['path']}{'' if p['exists'] else ' (기록을 찾을 수 없음)'} | Wiki 나누기 {'켬' if p['share'] else '끔'} | 마지막 사용(UTC): {seen}")
        elif args.command == "check":
            bad = False
            for client, label in CLIENTS.items():
                got = inspect(client, project)
                if got["state"] == "ready":
                    try:
                        got["why"] = f"정상, 도구 {probe(got['entry'])}개"
                    except ConnectError as exc:
                        got |= {"state": "broken", "why": str(exc)}
                bad |= got["state"] == "broken"
                print(f"{label}: {got['why']}" + (f" ({got['path']})" if got["state"] != "none" else f". 연결하려면 mlgraph connect {client}"))
            return int(bad)
        elif args.command == "wiki":
            if args.remove:
                if re.fullmatch(r"K-\d+", args.remove.strip(), re.I):
                    shared.remove(args.remove)
                else:
                    wiki.remove(args.remove)
                print(f"지웠습니다: {args.remove}")
            elif args.restore:
                if args.version is None:
                    raise ConnectError("되돌릴 판을 --version으로 정해 주세요")
                print(f"{args.restore}: {args.version}판의 내용을 {wiki.restore(args.restore, args.version)}판으로 다시 올렸습니다.")
            elif args.read:
                print(wiki.render(wiki.read(args.read, args.version)))
            elif args.export:
                print(f"문서 {wiki.export(args.export)}개를 {args.export}에 썼습니다.")
            else:
                print("\n".join(f"{p['title']} ({p['version']}판): {p['summary']}" for p in wiki.pages(args.text)) or "맞는 문서가 없습니다.")
                if not args.text and (todo := wiki.lint()):
                    print(f"\n손볼 곳 {len(todo)}곳:", *((f"{t['page']} | " if t["page"] else "") + t["text"] for t in todo), sep="\n- ")
        elif args.command == "share":
            shared.set_sharing(project, args.value == "on")
            print(f"{project.name}: Wiki 나누기 {'켬' if args.value == 'on' else '끔. 이미 저장한 근거와 문서는 남아 있습니다. 지우려면 mlgraph wiki --remove <K-번호 또는 제목>'}")
        elif args.command == "connect":
            try:
                import mcp  # noqa: F401
            except ImportError:
                raise ConnectError('MCP 패키지가 없습니다. python -m pip install "mcp>=2.4,<3"로 설치하세요') from None
            clients = [args.client] if args.client else installed()
            if not clients:
                raise ConnectError(f"써 본 AI 앱을 찾지 못했습니다. 앱을 정해 주세요: {', '.join(CLIENTS)}")
            for client in clients:
                path, entry, changed = connect(client, project if args.here else None, args.dry_run)
                if args.dry_run:
                    print(f"{path}에 넣을 mlgraph 항목: {json.dumps(entry, ensure_ascii=False)}")
                else:
                    print(f"{CLIENTS[client]}: {'연결했습니다' if changed else '이미 연결되어 있습니다'} ({path}). {NEXT[client]}")
            if not args.dry_run:
                print("이제 어느 폴더든 열고 실험을 기록하면 그 폴더가 프로젝트로 추가됩니다." if not args.here else f"{project}에서만 씁니다.")
        else:
            with open_store(project) as store:
                if args.command == "status":
                    print(query.overview(store))
                elif args.command == "show":
                    print(query.experiment(store, args.id))
                elif args.command == "findings":
                    by_id = args.text and re.fullmatch(r"(find|feat)-\d+", args.text)
                    print(data.search(store, id=args.text) if by_id else data.search(store, text=args.text))
                elif args.command == "unlink":
                    record.remove_link(store, args.id, args.kind, args.target)
                    print(f"연결을 지웠습니다: {args.id} {RELATIONS[args.kind][0]} {args.target}")
                else:
                    print(f"지웠습니다: {', '.join(record.remove(store, args.id))}")
    except (ConnectError, OntologyError, sqlite3.Error) as exc:
        print(f"중단: {exc}", file=sys.stderr)
        return 2
    return 0
