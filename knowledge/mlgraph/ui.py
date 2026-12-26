"""화면 서버. 이 컴퓨터에서만 열리고, 저장된 기록을 읽어 보여준다. 사용자가 화면에서 고른 것도 같은 저장소에 남겨 AI가 읽게 한다."""

from __future__ import annotations

import hashlib
import json
import secrets
import sqlite3
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Callable
from urllib.parse import parse_qs, urlparse

from scipy.stats import t as student_t

from mlgraph_knowledge.store import OntologyError, OntologyStore

from . import data, directions, query, record, rules, shared, wiki
from .connect import CLIENTS, inspect
from .project import FOLDER, open_store

FILES = Path(__file__).with_name("ui")
USER = "사용자 (화면)"
PORT = 7878
NEW_BASE = ("데이터를 나눈 방식이 다릅니다", "학습 행 수나 시험 행 수가 다릅니다")  # 앞 실험과 비교할 수 없는 새 출발점


def key(text: Any) -> str:
    """화면에 넘기는 짧은 id. 경로나 이름을 그대로 쓰지 않는다."""
    return hashlib.sha1(str(text).encode()).hexdigest()[:8]


# 읽기 -----------------------------------------------------------------------


def _plain(text: str) -> str:
    return "".join(c for c in text.casefold() if c.isalnum())


def _who(n: Any) -> dict[str, Any]:
    return {"human": n.provenance == "human", "by": n.generator, "at": n.created_at}


def _experiment(r: query.Row) -> dict[str, Any]:
    d, res = r.node.data, r.result
    why = res.get("why_no_ci")
    fresh = why in NEW_BASE
    head, _, rest = r.node.title.partition(": ")
    same = rest and _plain(head) == _plain(r.dataset)  # 데이터 이름은 화면 위에 이미 있다
    left = rest
    for c in r.changes:  # 제목 없이 기록하면 바꾼 설정을 이은 이름이 붙는다. 화면이 더 짧게 만든다
        left = left.replace(record.change_title(c), "", 1)
    title = r.node.title if not same else "" if not left.strip(", ") or rest in ("설정 그대로", "기준") else rest
    return {
        "id": r.id, "ds": key(r.dataset), "t": title, "ps": r.parents if len(r.parents) > 1 else None, "p": r.parent,
        "h": r.hypothesis.id if r.hypothesis else None, "v": r.verdict, "cfg": r.config,
        "ch": [{"k": c["param"], "a": c["before"], "b": c["after"]} for c in r.changes if c["param"] != record.COMBINES],
        "s": res.get("scores"), "seeds": res.get("seeds"), "m": res.get("mean"), "tr": res.get("train_mean"), "om": res.get("other_metrics"),
        "d": None if fresh else res.get("diff"), "ci": res.get("ci"), "why": why, "o": "rebase" if fresh else res["outcome"], "err": res.get("error"), "fd": res.get("finding"), "ln": r.links,
        "met": res.get("metric"), "hi": res.get("higher_is_better", True), "mg": res.get("margin", 0.0), "split": res.get("split"),
        "ntr": res.get("n_train"), "nte": res.get("n_test"), "L": d.get("structure"), "code": d.get("code"), "src": d.get("source"),
        "note": r.node.body, "at": r.node.created_at,
        "rd": {"t": r.reading.title, "b": r.reading.body, **_who(r.reading)} if r.reading else None,
    }


def _finding(store: OntologyStore, n: Any) -> dict[str, Any]:
    d = n.data
    return {"id": n.id, "ds": key(d["dataset"]), "t": n.title, "b": n.body, "cols": d["columns"], "rows": d["rows"], "n": d.get("n_rows"), "c": d.get("chart"),
            "src": d["source"], "e": store.one(n.id, "observed_in"), "was": store.out(n.id, "supersedes"), **_who(n)}


def _feature(x: data.Feature, picked: dict[str, tuple[str, str]]) -> dict[str, Any]:
    n = x.node
    v, c = picked.get(n.id, ("", ""))
    return {"id": n.id, "ds": key(n.data["dataset"]), "t": n.title, "why": n.body, "how": n.data["how"], "cols": n.data["columns"], "from": x.findings, "o": x.effect,
            "ex": [{"id": t.id, "off": t.off, "alone": t.alone} for t in x.tries], "v": v, "c": c, **_who(n)}


def _ways(d: directions.Direction) -> dict[str, Any]:
    s = d.stuck
    return {"tried": [[directions.label(a), n, d.won[a]] for a, n in d.tried.most_common()], "left": [list(directions.AREAS[a]) for a in d.untried], "unk": d.unknown[:8], "other": d.other,
            "stuck": s and {"n": len(s.ids), "same": s.same, "t": directions.label(s.area), "ps": s.params.most_common(5), "from": s.ids[0], "to": s.ids[-1]}}


def project_data(store: OntologyStore) -> dict[str, Any]:
    rows = query.rows(store)
    lessons = store.nodes("lesson", current_only=False)
    now = {n.id for n in store.nodes()}
    hidden = {n.id for n in lessons if record.is_note(n)}  # 해석과 요약은 실험과 요약 화면에 따로 나온다
    picked = record.choices(store)
    seen, made = store.nodes("finding"), data.features(store)
    longest = max((len(r.result.get("scores", [])) for r in rows), default=0)
    return {
        "E": [_experiment(r) for r in rows],
        "H": [{"id": n.id, "t": n.title, "why": n.body, "ex": n.data.get("expect"), "a": store.out(n.id, "assumes"), **_who(n)} for n in store.nodes("hypothesis")],
        "L": [{"id": n.id, "t": n.title, "b": n.body, "ev": store.out(n.id, "evidence"), "h": store.one(n.id, "about"), "stance": n.data.get("stance"),
               "cur": n.id in now, "x": n.data.get("decides"), "nx": store.one(n.id, "leads_to") if record.is_decision(n) else None, **_who(n)} for n in lessons if n.id not in hidden],
        "RL": [{"id": r.id, "t": r.text, "why": r.why, "by": r.author, "at": r.at, "end": r.ended, "to": r.by} for r in rules.rules(store, past=True)],
        "P": [{"id": n.id, "t": n.title, "why": n.body, "ev": store.out(n.id, "evidence"), "pr": n.data.get("priority", 3), "ps": n.data.get("combines"),
               "dir": n.data.get("direction") and directions.label(n.data["direction"]), "run": store.out(n.id, "leads_to"), "v": picked.get(n.id, ("", ""))[0], "c": picked.get(n.id, ("", ""))[1], **_who(n)} for n in store.nodes("proposal")],
        "G": {key(ds): {**n.data["parts"], "new": record.unseen(store, n), **_who(n)} for ds, n in record.summaries(store).items()},
        "N": [[n.id, n.kind, n.title] for n in store.nodes(current_only=False) if n.id not in hidden],
        "X": [[e.src, e.rel, e.dst] for e in store.edges() if e.src not in hidden and e.dst not in hidden],
        "W": {key(ds): _ways(d) for ds, d in directions.look(store, rows).items()},
        "F": [_finding(store, n) for n in seen],
        "T": [_feature(x, picked) for x in made],
        "DS": [{"id": key(name), "n": name} for name in dict.fromkeys([*(r.dataset for r in rows), *(n.data["dataset"] for n in [*seen, *(x.node for x in made)])])],
        "tq": [round(float(student_t.ppf(0.975, df)), 6) for df in range(1, longest)],
    }


def wiki_data() -> dict[str, Any]:
    names: dict[str, str] = {}

    def home(path: str, name: str) -> str:
        names[key(path)] = name
        return key(path)

    known = [{"id": k["key"], "k": k["kind"], "t": k["title"], "b": k["body"], "w": k["applies"], "from": home(k["path"], k["project"]), "ev": k["evidence"],
              "human": bool(k["human"]), "ck": [{"p": home(c["path"], c["project"]), "ok": c["holds"], "ev": c["evidence"], "n": c["note"]} for c in k["checks"]]}
             for k in sorted(shared.find(), key=lambda k: k["id"])]
    docs: dict[str, dict[str, Any]] = {}
    for r in wiki.versions():
        docs.setdefault(r["title"], {"id": key(r["title"]), "t": r["title"], "v": []})["v"].append(
            {"p": home(r["path"], r["project"]), "n": r["note"], "s": r["summary"], "b": r["body"], "me": r["author"].startswith("사용자"), "by": r["author"], "at": r["created_at"]})
    return {"know": known, "docs": list(docs.values()), "names": names}


def listed(project: Path | None) -> list[dict[str, Any]]:
    return [{"id": key(p["path"]), "n": p["name"], "path": p["path"], "share": p["share"], "seen": p["seen"], "here": p["path"] == str(project)}
            for p in shared.projects() if p["exists"]]


def board(want: str | None, start: Path) -> dict[str, Any]:
    """화면 한 벌에 필요한 것 전부."""
    projects = listed(start)
    cur = next((p for p in projects if p["id"] == want), None) or next((p for p in projects if p["here"]), None) or (projects[-1] if projects else None)
    got: dict[str, Any] = {k: [] for k in ("E", "H", "L", "P", "F", "T", "N", "X", "DS", "RL", "tq")} | {"G": {}, "W": {}}
    if cur:
        with open_store(Path(cur["path"])) as store:
            got = project_data(store)
    where = Path(cur["path"]) if cur else start
    clients = [{"n": name, "state": at["state"], "why": at["why"]} for c, name in CLIENTS.items() if (at := inspect(c, where))]
    return {"projects": projects, "cur": cur and cur["id"], "wiki": wiki_data(), "clients": clients, "python": sys.executable, "stamp": stamp(cur and cur["id"], start), **got}


def stamp(want: str | None, start: Path) -> str:
    """기록이 달라졌는지. 화면이 몇 초마다 묻는다."""
    files = [shared.home() / "shared.db", *(Path(p["path"]) / FOLDER / "ontology.db" for p in listed(start) if p["id"] == want)]
    return key([(f.stat().st_mtime_ns, f.stat().st_size) if f.exists() else None for f in files])


# 쓰기 -----------------------------------------------------------------------


def _mine(store: OntologyStore, node_id: str) -> None:
    node = next((n for k in ("lesson", "proposal") for n in store.nodes(k, current_only=False) if n.id == node_id), None)
    if not node or node.provenance != "human":
        raise OntologyError("사용자가 남긴 의견과 제안만 화면에서 지울 수 있습니다")


def act(project: Path, name: str, d: dict[str, Any]) -> None:
    def text(k: str, most: int, need: bool = True) -> str:
        v = str(d.get(k) or "").strip()
        if need and not v:
            raise OntologyError("빈칸을 채워 주세요")
        if len(v) > most:
            raise OntologyError(f"{most}자까지 쓸 수 있습니다")
        return v

    if name == "share":
        return shared.set_sharing(project, d.get("on") is True)
    if name == "evidence":
        shared.save(project, text("kind", 20), text("title", 100), text("body", 2000), text("applies", 300), d.get("ev") or [], human=True, author=USER)
        return None
    if name == "drop_evidence":
        k = shared.card(text("id", 20))
        if not k["human"]:
            raise OntologyError("사용자가 남긴 근거만 화면에서 지울 수 있습니다")
        return shared.remove(k["key"])
    if name == "restore":
        title = next((p["title"] for p in wiki.pages() if key(p["title"]) == d.get("id")), None)
        if not title:
            raise OntologyError("문서가 없습니다")
        wiki.restore(title, int(d["version"]), USER)
        return None
    with open_store(project) as store:
        if name == "opinion":
            h, stance = text("h", 40), d.get("stance") if d.get("stance") in ("agree", "disagree") else None
            words = text("text", 2000, need=not stance) or ("판정에 동의한다." if stance == "agree" else "판정에 동의하지 않는다.")
            if not (seen := list(store.verdicts(h))):
                raise OntologyError("아직 실험이 없는 가설에는 의견을 남길 수 없습니다")
            record.add_lesson(store, words, seen, h, "", "human", USER, {"stance": stance} if stance else None)
        elif name == "propose":
            pid = record.add_proposal(store, text("title", 300), text("why", 1000, need=False), d.get("ev") or [], provenance="human", author=USER, combines=d.get("ps"))
            record.choose(store, pid, "go")
        elif name == "decide":
            record.add_decision(store, text("x", 40), text("text", 300), text("next", 200, need=False), author=USER)
        elif name == "rule":
            rules.add_rule(store, text("text", rules.TEXT), text("why", rules.WHY, need=False), d.get("id") or None, USER)
        elif name == "end_rule":
            rules.end_rule(store, text("id", 40))
        elif name == "choose":
            record.choose(store, text("id", 40), str(d.get("value") or ""), text("note", 1000, need=False))
        elif name == "remove":
            _mine(store, text("id", 40))
            record.remove(store, d["id"])
        else:
            raise OntologyError(f"모르는 동작: {name}")
    return None


# 서버 -----------------------------------------------------------------------


def page(token: str, nonce: str) -> str:
    return (FILES / "index.html").read_text(encoding="utf-8").replace("{{token}}", token).replace("{{nonce}}", nonce)


def script() -> str:
    # 세 파일이 이름을 함께 쓰되 창의 전역 이름과 겹치지 않도록 한 묶음으로 보낸다.
    return "{\n" + "".join((FILES / f).read_text(encoding="utf-8") for f in ("app.js", "data.js", "en.js")) + "\nstart();}\n"


def make_server(start: Path, port: int = PORT, tries: int = 20) -> ThreadingHTTPServer:
    token = secrets.token_urlsafe(24)

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args: Any) -> None:
            pass

        def send(self, code: int, body: str, kind: str, extra: dict[str, str] | None = None) -> None:
            raw = body.encode()
            self.send_response(code)
            for k, v in {"Content-Type": f"{kind}; charset=utf-8", "Content-Length": str(len(raw)), "Cache-Control": "no-store",
                         "X-Content-Type-Options": "nosniff", "Referrer-Policy": "no-referrer", **(extra or {})}.items():
                self.send_header(k, v)
            self.end_headers()
            self.wfile.write(raw)

        def json(self, code: int, data: Any) -> None:
            self.send(code, json.dumps(data, ensure_ascii=False), "application/json")

        def local(self) -> bool:
            """다른 웹사이트가 주소를 속여 이 서버를 부르지 못하게 한다."""
            at = self.server.server_address[1]
            return self.headers.get("Host") in (f"127.0.0.1:{at}", f"localhost:{at}")

        def answer(self, work: Callable[[], Any]) -> None:
            if not self.local() or not secrets.compare_digest(self.headers.get("X-MLGraph", "").encode(), token.encode()):
                return self.json(403, {"error": "화면을 새로 고쳐 주세요"})
            try:
                self.json(200, work())
            except (OntologyError, AttributeError, KeyError, TypeError, ValueError, OSError, sqlite3.Error) as exc:
                self.json(400, {"error": str(exc)})

        def do_GET(self) -> None:
            url = urlparse(self.path)
            want = parse_qs(url.query).get("project", [None])[0]
            if url.path == "/api/board":
                self.answer(lambda: board(want, start))
            elif url.path == "/api/stamp":
                self.answer(lambda: {"stamp": stamp(want, start)})
            elif not self.local():
                self.send(403, "", "text/plain")
            elif url.path == "/":
                nonce = secrets.token_urlsafe(16)
                self.send(200, page(token, nonce), "text/html", {
                    "Content-Security-Policy": f"default-src 'none'; script-src 'self' 'nonce-{nonce}'; style-src 'self' 'unsafe-inline'; connect-src 'self'; "
                                               "img-src data:; base-uri 'none'; form-action 'none'; frame-ancestors 'none'"})
            elif url.path == "/app.js":
                self.send(200, script(), "text/javascript")
            elif url.path == "/style.css":
                self.send(200, (FILES / "style.css").read_text(encoding="utf-8"), "text/css")
            else:
                self.send(404, "", "text/plain")

        def do_POST(self) -> None:
            size = int(self.headers.get("Content-Length") or 0)
            if self.path != "/api/do" or not 0 < size <= 200_000:
                return self.json(400, {"error": "잘못된 요청입니다"})
            body = self.rfile.read(size)

            def work() -> dict[str, Any]:
                d = json.loads(body)
                where = next((Path(p["path"]) for p in listed(start) if p["id"] == d.get("project")), None)
                if not where:
                    raise OntologyError("프로젝트를 찾지 못했습니다")
                act(where, d["do"], d)
                return {"ok": True}

            self.answer(work)

    class Server(ThreadingHTTPServer):
        daemon_threads = True
        allow_reuse_address = sys.platform != "win32"  # Windows에서는 켜 두면 다른 프로그램과 같은 포트를 나눠 쓴다

    for n in range(tries):
        try:
            return Server(("127.0.0.1", port + n if port else 0), Handler)
        except OSError:
            if n == tries - 1:
                raise
    raise AssertionError


def serve(start: Path, port: int = PORT, show: bool = True) -> None:
    if (start / FOLDER / "ontology.db").exists():
        shared.register(start)
    server = make_server(start, port)
    url = f"http://127.0.0.1:{server.server_address[1]}/"
    print(f"MLGraph 화면: {url}\n끄려면 Ctrl+C를 누르세요.", flush=True)
    if show:
        import webbrowser

        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
