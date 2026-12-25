"""여러 프로젝트가 함께 쓰는 LLM Wiki. AI가 주제별 문서를 쓰고, 새 근거가 생길 때마다 고친다.

Karpathy의 LLM Wiki 패턴을 따른다. 원본은 근거(shared.knowledge의 K-번호)이고, 문서는 근거를 합쳐 쓴 글이다.
글을 쓰는 것은 연결된 AI 앱이고, 여기서는 근거가 달렸는지 보고 판을 남긴다. 문장이 근거와 맞는 말인지는 확인하지 못한다.
"""

from __future__ import annotations

import json
import re
import sqlite3
from pathlib import Path
from typing import Any

from mlgraph_knowledge.store import OntologyError, now

from . import shared

RULES = """문서 하나에 주제 하나. 마크다운으로 쓴다.
- 모든 문장에 근거를 하나씩 단다. 한 줄에 두 문장이면 둘 다 단다. 예: 표준화만으로 점수가 올랐다 [K-1]. 깊이 제한은 효과가 없었다 [K-7].
- 결과가 아니라 권하는 말은 `제안:`으로 시작하고, 그렇게 보는 근거를 단다. 예: 제안: 선형 모델부터 시험한다 [K-4].
- 아직 확인하지 않은 말은 `>`로 시작하는 줄에 쓴다. 이 줄에는 근거가 없어도 된다. 시험했지만 판단할 수 없었던 결과는 check_wiki_evidence에 unclear로 남기고 그 근거를 달아 쓴다.
- 다른 문서는 문장 안에서 [[문서 제목]]으로 잇는다. 가리키기만 할 때는 `관련 문서: [[규제]], [[차원 축소]]`처럼 한 줄로 쓰고, 이 줄에는 근거가 없어도 된다.
- 제목 줄은 `## `로 쓴다."""
LIMIT = 8000

_CITE = re.compile(r"\[(K-\d+)\]")
_LINK = re.compile(r"\[\[([^\[\]]+)\]\]")
_MARKER = re.compile(r"^\s*(?:[-*+]|\d+[.)])\s+")
_ONLY_LINKS = re.compile(r"^관련 문서:\s*(?:\[\[[^\[\]]+\]\][\s,.]*)+$")
_CLOSED = re.compile(r"([.!?])\s*((?:\[K-\d+\]\s*)+)")  # "문장. [K-1]"의 근거를 마침표 앞으로 옮긴다


def _title(text: str) -> str:
    return " ".join(text.split())


def cites(body: str) -> list[str]:
    return list(dict.fromkeys(_CITE.findall(body)))


def links(body: str) -> list[str]:
    return list(dict.fromkeys(_title(t) for t in _LINK.findall(body)))


def unsupported(body: str) -> list[str]:
    """근거가 없는 문장. 제목 줄과 `>` 줄은 보지 않는다."""
    out = []
    for line in body.splitlines():
        line = _MARKER.sub("", line).strip()
        if not line or line.startswith(("#", ">")):
            continue
        for s in re.split(r"(?<=[.!?])\s+", _CLOSED.sub(r" \2\1 ", line).strip()):
            if re.search(r"\w", _ONLY_LINKS.sub("", _CITE.sub("", s))) and not _CITE.search(s):
                out.append(s.strip())
    return out


def _latest(db: sqlite3.Connection, title: str) -> sqlite3.Row | None:
    return db.execute("SELECT * FROM pages WHERE title = ? ORDER BY version DESC LIMIT 1", (_title(title),)).fetchone()


def _found(db: sqlite3.Connection, title: str) -> sqlite3.Row:
    row = _latest(db, title)
    if not row:
        raise OntologyError(f"'{_title(title)}' 문서가 없습니다")
    return row


def _current(db: sqlite3.Connection) -> list[dict[str, Any]]:
    rows = db.execute("SELECT * FROM pages p WHERE version = (SELECT MAX(version) FROM pages WHERE title = p.title) ORDER BY title").fetchall()
    return [{**dict(r), "seen": json.loads(r["seen"]), "cites": cites(r["body"]), "links": links(r["body"])} for r in rows]


def _state(db: sqlite3.Connection, key: str) -> list[list[Any]]:
    """그 근거에 달린 확인 결과. 문서를 쓴 뒤에 달라졌는지 비교한다."""
    return [[c["path"], c["holds"], c["created_at"], c["note"]] for c in db.execute("SELECT * FROM checks WHERE knowledge = ? ORDER BY path", (int(key[2:]),))]


def _gone(db: sqlite3.Connection, key: str) -> str | None:
    r = db.execute("SELECT replaced_by FROM knowledge WHERE id = ?", (int(key[2:]),)).fetchone()
    return "지워진 근거입니다" if not r else f"K-{r['replaced_by']}(으)로 바뀌었습니다" if r["replaced_by"] else None


def write(project: Path, title: str, summary: str, body: str, note: str, base: int = 0, dropped: list[str] | tuple[str, ...] = (), author: str = "AI") -> int:
    """새 문서를 만들거나 고친다. base는 읽고 온 판이라, 그 사이에 바뀐 글을 모르고 덮어쓰지 않는다."""
    title, summary, note, body = _title(title), _title(summary), _title(note), body.strip()
    if not (title and summary and body and note):
        raise OntologyError("제목(title), 한 줄 요약(summary), 본문(body), 바꾼 내용(note)이 모두 필요합니다")
    if re.search(r"[\[\]|#]", title):
        raise OntologyError("제목에는 [ ] | # 을 쓸 수 없습니다")
    if len(body) > LIMIT:
        raise OntologyError(f"본문이 {LIMIT}자를 넘습니다. 주제를 나눠 다른 문서로 쓰고 [[제목]]으로 이으세요")
    if bad := unsupported(body):
        raise OntologyError("근거가 없는 문장이 있습니다. [K-번호]를 달거나, 확인 전이면 `>` 줄로 옮기세요: " + " / ".join(bad[:5]))
    used = cites(body)
    if not used:
        raise OntologyError("근거가 하나도 없습니다. save_wiki_evidence로 근거를 먼저 저장하세요")
    with shared.open_shared() as db:
        db.execute("BEGIN IMMEDIATE")
        name, share = shared._project(db, project)
        if not share:
            raise OntologyError(f"{name} 프로젝트는 Wiki를 다른 프로젝트와 나누지 않도록 정해져 있습니다")
        if bad := [f"{k}: {why}" for k in used if (why := _gone(db, k))]:
            raise OntologyError("쓸 수 없는 근거가 있습니다. " + ", ".join(bad))
        old = _latest(db, title)
        have = old["version"] if old else 0
        if base != have:
            raise OntologyError(f"'{title}' 문서는 지금 {have}판입니다. read_wiki_page로 읽고 그 내용에 합쳐 base_version={have}(으)로 다시 저장하세요" if old
                                else f"'{title}' 문서가 아직 없습니다. 새로 쓰려면 base_version=0으로 저장하세요")
        lost = [k for k in cites(old["body"]) if k not in used and k not in dropped and not _gone(db, k)] if old else []
        if lost:
            raise OntologyError(f"이전 판의 근거 {', '.join(lost)}이(가) 빠졌습니다. 그 내용을 다시 넣으세요. 일부러 뺐으면 dropped에 적고 note에 이유를 쓰세요")
        title = old["title"] if old else title
        db.execute("INSERT INTO pages VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                   (title, have + 1, summary, body, note, json.dumps({k: _state(db, k) for k in used}, ensure_ascii=False), author, str(project), name, now()))
    return have + 1


def pages(text: str = "") -> list[dict[str, Any]]:
    """지금 판의 문서. text가 있으면 가까운 순, 없으면 제목 순."""
    want = shared._grams(text)
    with shared.open_shared() as db:
        out = _current(db)
    if not want:
        return out
    for p in out:
        fields = (3, p["title"]), (2, p["summary"]), (1, p["body"])
        p["score"] = sum(w * len(want & shared._grams(t)) for w, t in fields) / len(want)
        p["hit"] = len(want & shared._grams(" ".join(t for _, t in fields))) >= 0.5 * len(want)
    return sorted((p for p in out if p["hit"]), key=lambda p: -p["score"])


def versions() -> list[dict[str, Any]]:
    """모든 문서의 모든 판. 제목 순, 오래된 판부터."""
    with shared.open_shared() as db:
        return [dict(r) for r in db.execute("SELECT * FROM pages ORDER BY title, version")]


def read(title: str, version: int | None = None) -> dict[str, Any]:
    with shared.open_shared() as db:
        last = _found(db, title)
        row = last if version is None else db.execute("SELECT * FROM pages WHERE title = ? AND version = ?", (last["title"], version)).fetchone()
        if not row:
            raise OntologyError(f"'{last['title']}' 문서에 {version}판이 없습니다. 지금은 {last['version']}판입니다")
        back = [p["title"] for p in _current(db) if any(t.casefold() == last["title"].casefold() for t in p["links"]) and p["title"] != last["title"]]
        history = [dict(r) for r in db.execute("SELECT version, note, author, project, created_at FROM pages WHERE title = ? ORDER BY version DESC", (last["title"],))]
    known = {k["key"]: k for k in shared.find()}
    used = cites(row["body"])
    return {**dict(row), "latest": last["version"], "evidence": [known[k] for k in used if k in known], "links": links(row["body"]), "back": back, "history": history}


def render(p: dict[str, Any]) -> str:
    out = [f"# {p['title']}", f"{p['version']}판" + (f" (이전 판. 지금은 {p['latest']}판)" if p["version"] != p["latest"] else "") + f" | {p['author']}이(가) {p['project']}에서 씀 | {p['created_at'][:10]}",
           f"요약: {p['summary']}", "", p["body"], "", "근거:", *(shared.render(k, runs=False) for k in p["evidence"])]
    if p["back"]:
        out.append("이 문서를 잇는 문서: " + ", ".join(p["back"]))
    if todo := [t["text"] for t in lint() if t["page"] == p["title"]]:
        out += ["손볼 곳:", *("- " + t for t in todo)]
    return "\n".join([*out, "변경 기록:", *(f"- {h['version']}판 {h['created_at'][:10]} {h['note']} ({h['author']}, {h['project']})" for h in p["history"][:10])])


def lint() -> list[dict[str, Any]]:
    """문서를 다시 봐야 하는 곳. page가 None이면 아직 어느 문서에도 없는 근거다."""
    out: list[dict[str, Any]] = []
    with shared.open_shared() as db:
        now_ = _current(db)
        titles = {p["title"].casefold() for p in now_}
        for p in now_:
            for k in p["cites"]:
                if why := _gone(db, k):
                    out.append({"page": p["title"], "kind": "gone", "key": k, "text": f"{k}: {why}"})
                elif _state(db, k) != p["seen"].get(k, []):
                    out.append({"page": p["title"], "kind": "stale", "key": k, "text": f"{k}: 다른 프로젝트에서 확인한 결과가 새로 생겼습니다"})
            out += [{"page": p["title"], "kind": "link", "key": t, "text": f"[[{t}]] 문서가 아직 없습니다"} for t in p["links"] if t.casefold() not in titles]
        used = {k for p in now_ for k in p["cites"]}
        out += [{"page": None, "kind": "unfiled", "key": f"K-{r['id']}", "text": f"K-{r['id']} {r['title']}: 아직 어느 문서에도 없습니다"}
                for r in db.execute("SELECT id, title FROM knowledge WHERE replaced_by IS NULL ORDER BY id") if f"K-{r['id']}" not in used]
    return out


def restore(title: str, version: int, author: str = "사용자") -> int:
    """이전 판을 새 판으로 다시 올린다. 지금 판도 남는다. 사람이 명령줄이나 화면에서만 쓴다."""
    with shared.open_shared() as db:
        db.execute("BEGIN IMMEDIATE")
        last = _found(db, title)
        old = db.execute("SELECT * FROM pages WHERE title = ? AND version = ?", (last["title"], version)).fetchone()
        if not old:
            raise OntologyError(f"'{last['title']}' 문서에 {version}판이 없습니다")
        if version == last["version"]:
            raise OntologyError(f"이미 {version}판입니다")
        db.execute("INSERT INTO pages VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                   (last["title"], last["version"] + 1, old["summary"], old["body"], f"{version}판으로 되돌림", old["seen"], author, old["path"], old["project"], now()))
        return last["version"] + 1


def remove(title: str) -> str:
    """문서를 모든 판과 함께 지운다. 사람이 명령줄에서만 쓴다."""
    with shared.open_shared() as db:
        row = _found(db, title)
        db.execute("DELETE FROM pages WHERE title = ?", (row["title"],))
        return row["title"]


def _file(title: str) -> str:
    return re.sub(r'[<>:"/\\|?*.\s]+', "-", title).strip("-") or "문서"


def export(folder: Path) -> int:
    """마크다운 파일로 내보낸다. 고친 파일을 다시 읽어 오지는 않는다."""
    if folder.exists() and any(folder.iterdir()) and not (folder / "index.md").is_file():
        raise OntologyError(f"{folder}에 다른 파일이 있습니다. 빈 폴더를 정해 주세요")
    now_ = pages()
    names: dict[str, str] = {}
    for p in now_:  # 부호만 다른 제목이 같은 파일이 되지 않게 한다
        name, n = _file(p["title"]), 2
        while name.casefold() in {"index", "log", "evidence", *(v.casefold() for v in names.values())}:
            name, n = f"{_file(p['title'])}-{n}", n + 1
        names[p["title"].casefold()] = name
    folder.mkdir(parents=True, exist_ok=True)

    def put(name: str, lines: list[str]) -> None:
        (folder / f"{name}.md").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")

    def linked(m: re.Match[str]) -> str:
        t = _title(m[1])
        return f"[{t}]({names[t.casefold()]}.md)" if t.casefold() in names else t

    for p in now_:
        body = _CITE.sub(r"[\1](evidence.md#\1)", _LINK.sub(linked, p["body"]))
        put(names[p["title"].casefold()], [f"# {p['title']}", "", p["summary"], "", body])
    put("evidence", ["# 근거", *(f'\n<a id="{k["key"]}"></a>\n\n```text\n{shared.render(k)}\n```' for k in sorted(shared.find(), key=lambda k: k["id"]))])
    with shared.open_shared() as db:
        log = db.execute("SELECT title, version, note, author, project, created_at FROM pages ORDER BY created_at, title, version").fetchall()
    put("log", ["# 변경 기록", "", *(f"- {r['created_at'][:10]} {r['title']} {r['version']}판: {r['note']} ({r['author']}, {r['project']})" for r in log)])
    put("index", ["# Wiki", "", *(f"- [{p['title']}]({names[p['title'].casefold()]}.md): {p['summary']}" for p in now_)])
    return len(now_)
