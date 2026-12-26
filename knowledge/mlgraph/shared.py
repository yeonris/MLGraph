"""여러 프로젝트가 함께 쓰는 Wiki의 근거와 프로젝트 목록. 사용자 폴더의 .mlgraph/shared.db 하나다.

프로젝트의 실험 기록은 각 프로젝트에 그대로 있고, 여기에는 골라서 저장한 것만 온다. 근거를 합쳐 쓴 문서는 wiki.py가 다룬다.
프로젝트를 옮기거나 지워도 읽을 수 있도록 근거 실험의 결과 문장을 함께 적어 둔다.
"""

from __future__ import annotations

import json
import os
import re
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator, Sequence

from mlgraph_knowledge.store import OntologyError, now

from .project import FOLDER, open_store

RESULTS = {True: "맞음", False: "맞지 않음", None: "판단 불가"}
KINDS = {"insight": "인사이트", "method": "방법론", "info": "정보"}

_DDL = """
CREATE TABLE IF NOT EXISTS projects (path TEXT PRIMARY KEY, name TEXT NOT NULL, share INTEGER NOT NULL DEFAULT 1, added_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS contacts (path TEXT NOT NULL REFERENCES projects(path) ON DELETE CASCADE, client TEXT NOT NULL, seen_at TEXT NOT NULL, PRIMARY KEY (path, client));
CREATE TABLE IF NOT EXISTS knowledge (
    id INTEGER PRIMARY KEY AUTOINCREMENT, kind TEXT NOT NULL, title TEXT NOT NULL, body TEXT NOT NULL, applies TEXT NOT NULL, tags TEXT NOT NULL,
    human INTEGER NOT NULL, author TEXT NOT NULL, path TEXT NOT NULL, project TEXT NOT NULL, evidence TEXT NOT NULL, created_at TEXT NOT NULL,
    replaced_by INTEGER REFERENCES knowledge(id) ON DELETE SET NULL);
CREATE TABLE IF NOT EXISTS checks (
    knowledge INTEGER NOT NULL REFERENCES knowledge(id) ON DELETE CASCADE, path TEXT NOT NULL, project TEXT NOT NULL, holds INTEGER,
    evidence TEXT NOT NULL, note TEXT NOT NULL, author TEXT NOT NULL, created_at TEXT NOT NULL, PRIMARY KEY (knowledge, path));
CREATE TABLE IF NOT EXISTS pages (
    title TEXT NOT NULL COLLATE NOCASE, version INTEGER NOT NULL, summary TEXT NOT NULL, body TEXT NOT NULL, note TEXT NOT NULL, seen TEXT NOT NULL,
    author TEXT NOT NULL, path TEXT NOT NULL, project TEXT NOT NULL, created_at TEXT NOT NULL, PRIMARY KEY (title, version));
"""


def home() -> Path:
    return Path(os.environ.get("MLGRAPH_HOME") or Path.home() / FOLDER)


@contextmanager
def open_shared() -> Iterator[sqlite3.Connection]:
    path = home() / "shared.db"
    path.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(path, timeout=10)
    try:
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys = ON")
        db.executescript(_DDL)
        with db:
            yield db
    finally:
        db.close()


# 프로젝트 -------------------------------------------------------------------


def register(project: Path, name: str | None = None, client: str | None = None) -> None:
    """목록에 넣는다. client를 주면 그 앱이 마지막으로 연결한 때를 적는다."""
    path, name = str(project), (name or "").strip()
    with open_shared() as db:
        db.execute("INSERT INTO projects(path, name, added_at) VALUES (?, ?, ?) ON CONFLICT(path) DO NOTHING", (path, name or project.name, now()))
        if name:
            db.execute("UPDATE projects SET name = ? WHERE path = ?", (name, path))
        if client:
            db.execute("INSERT OR REPLACE INTO contacts VALUES (?, ?, ?)", (path, client, now()))


def set_sharing(project: Path, on: bool) -> None:
    register(project)
    with open_shared() as db:
        db.execute("UPDATE projects SET share = ? WHERE path = ?", (int(on), str(project)))


def projects() -> list[dict[str, Any]]:
    with open_shared() as db:
        out = []
        for r in db.execute("SELECT * FROM projects ORDER BY added_at, path"):
            seen = {c["client"]: c["seen_at"] for c in db.execute("SELECT * FROM contacts WHERE path = ?", (r["path"],))}
            out.append({**dict(r), "share": bool(r["share"]), "seen": seen, "exists": (Path(r["path"]) / FOLDER / "ontology.db").exists()})
        return out


def _project(db: sqlite3.Connection, project: Path) -> tuple[str, bool]:
    r = db.execute("SELECT name, share FROM projects WHERE path = ?", (str(project),)).fetchone()
    return (r["name"], bool(r["share"])) if r else (project.name, True)


# Wiki의 근거 -----------------------------------------------------------------------


def _evidence(project: Path, ids: Sequence[str], completed: bool = False) -> list[dict[str, str]]:
    """근거 실험이 이 프로젝트에 정말 있는지 보고, 그때의 결과를 옮겨 적는다."""
    if not ids:
        return []
    out = []
    with open_store(project) as store:
        known = {n.id: n for n in store.nodes("experiment")}
        for i in dict.fromkeys(ids):
            if i not in known:
                raise OntologyError(f"근거 실험 {i}이(가) 이 프로젝트의 기록에 없습니다")
            res = store.get(store.one(i, "produced"))
            if completed and res.data["status"] != "completed":
                raise OntologyError(f"{i}은(는) {'실패한' if res.data['status'] == 'failed' else '점수가 없는'} 실험이라 맞는지 확인하는 근거가 될 수 없습니다")
            size = ", ".join(f"{t} {res.data[k]}행" for t, k in (("학습", "n_train"), ("시험", "n_test")) if res.data.get(k))
            out.append({"id": i, "title": known[i].title, "text": res.body + (f" ({size})" if size else "")})
    return out


def _row(db: sqlite3.Connection, key: str) -> sqlite3.Row:
    m = re.fullmatch(r"K-(\d+)", key.strip(), re.I)
    row = m and db.execute("SELECT * FROM knowledge WHERE id = ?", (int(m[1]),)).fetchone()
    if not row:
        raise OntologyError(f"근거 {key}이(가) 없습니다")
    if row["replaced_by"]:
        raise OntologyError(f"{key}은(는) K-{row['replaced_by']}(으)로 바뀌었습니다")
    return row


def save(project: Path, kind: str, title: str, body: str, applies: str, evidence: Sequence[str] = (), tags: Sequence[str] = (),
         human: bool = False, author: str = "AI", replaces: str | None = None) -> str:
    title, body, applies = " ".join(title.split()), body.strip(), " ".join(applies.split())
    if kind not in KINDS:
        raise OntologyError(f"kind는 {', '.join(KINDS)} 중 하나여야 합니다")
    if not (title and body and applies):
        raise OntologyError("제목(title), 내용(body), 맞는 조건(applies)이 모두 필요합니다")
    if not evidence and not human:
        raise OntologyError("AI가 저장할 때는 이 프로젝트의 근거 실험(evidence)이 필요합니다")
    proof = _evidence(project, evidence)
    with open_shared() as db:
        name, share = _project(db, project)
        if not share:
            raise OntologyError(f"{name} 프로젝트는 Wiki를 다른 프로젝트와 나누지 않도록 정해져 있습니다")
        old = _row(db, replaces) if replaces else None
        if old and old["path"] != str(project):  # 원래 프로젝트의 실험과 확인 결과를 잃는다
            raise OntologyError(f"{replaces}은(는) {old['project']} 프로젝트에서 나온 근거라 여기서 바꿀 수 없습니다. 여기서 시험한 결과는 check_wiki_evidence로 남기세요")
        if old and old["human"] and not human:
            raise OntologyError(f"{replaces}은(는) 사용자가 남긴 글이라 AI가 바꿀 수 없습니다")
        same = db.execute("SELECT id FROM knowledge WHERE title = ? AND replaced_by IS NULL", (title,)).fetchone()
        if same and not (old and same["id"] == old["id"]):
            raise OntologyError(f"같은 제목의 근거 K-{same['id']}이(가) 있습니다. 여기서도 맞는지는 check_wiki_evidence로 남기세요")
        new = db.execute(
            "INSERT INTO knowledge(kind, title, body, applies, tags, human, author, path, project, evidence, created_at) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
            (kind, title, body, applies, json.dumps([t.strip() for t in dict.fromkeys(tags) if t.strip()], ensure_ascii=False), int(human), author,
             str(project), name, json.dumps(proof, ensure_ascii=False), now())).lastrowid
        if old:  # 다른 프로젝트에서 확인한 결과는 그때의 글에 대한 것이라 옮기지 않는다
            db.execute("UPDATE knowledge SET replaced_by = ? WHERE id = ?", (new, old["id"]))
    return f"K-{new}"


def check(project: Path, key: str, holds: bool | None, evidence: Sequence[str], note: str = "", author: str = "AI") -> None:
    """다른 프로젝트에서 온 근거가 여기서도 맞았는지. 프로젝트마다 마지막 확인 하나만 둔다. holds가 None이면 시험했지만 판단할 수 없었다는 뜻이다."""
    if not evidence:
        raise OntologyError("확인한 실험(evidence)이 필요합니다")
    proof = _evidence(project, evidence, completed=True)
    with open_shared() as db:
        row = _row(db, key)
        if row["path"] == str(project):
            raise OntologyError(f"{key}은(는) 이 프로젝트에서 나온 글입니다. 내용이 달라졌으면 replaces로 새로 저장하세요")
        name, share = _project(db, project)
        if not share:
            raise OntologyError(f"{name} 프로젝트는 Wiki를 다른 프로젝트와 나누지 않도록 정해져 있습니다")
        db.execute("INSERT OR REPLACE INTO checks VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                   (row["id"], str(project), name, None if holds is None else int(holds), json.dumps(proof, ensure_ascii=False), note.strip(), author, now()))


def _grams(text: str) -> set[str]:
    """조사가 붙어도 찾도록 두 글자씩 끊어 비교한다."""
    return {w[i:i + 2] for w in re.findall(r"\w+", text.lower()) for i in range(max(len(w) - 1, 1))}


def find(text: str = "", kind: str | None = None, tag: str | None = None, outside: Path | None = None) -> list[dict[str, Any]]:
    """outside를 주면 그 프로젝트에서 나온 글은 뺀다. text가 있으면 가까운 순, 없으면 최근 순."""
    if kind and kind not in KINDS:
        raise OntologyError(f"kind는 {', '.join(KINDS)} 중 하나여야 합니다")
    want, found = _grams(text), []
    with open_shared() as db:
        for r in db.execute("SELECT * FROM knowledge WHERE replaced_by IS NULL ORDER BY id DESC"):
            k = {**dict(r), "key": f"K-{r['id']}", "tags": json.loads(r["tags"]), "evidence": json.loads(r["evidence"]),
                 "checks": [{**dict(c), "holds": None if c["holds"] is None else bool(c["holds"]), "evidence": json.loads(c["evidence"])}
                            for c in db.execute("SELECT * FROM checks WHERE knowledge = ? ORDER BY created_at", (r["id"],))]}
            if kind and k["kind"] != kind or tag and tag not in k["tags"] or outside and k["path"] == str(outside):
                continue
            if want:
                fields = (3, k["title"]), (2, " ".join([k["applies"], *k["tags"]])), (1, k["body"])
                k["score"] = sum(w * len(want & _grams(t)) for w, t in fields) / len(want)
                if len(want & _grams(" ".join(t for _, t in fields))) < 0.5 * len(want):
                    continue
            found.append(k)
    return sorted(found, key=lambda k: -k["score"]) if want else found


def card(key: str) -> dict[str, Any]:
    with open_shared() as db:
        row = _row(db, key)
    return next(k for k in find() if k["id"] == row["id"])


def render(k: dict[str, Any], full: bool = True, runs: bool = True) -> str:
    """runs가 거짓이면 근거 실험을 번호만 적는다."""
    yes, no, unsure = ([c["project"] for c in k["checks"] if c["holds"] is h] for h in (True, False, None))
    who = "사용자가 남김" if k["human"] else f"AI가 정리함, {k['author']}"
    out = [f"{k['key']} [{KINDS[k['kind']]}] {k['title']} | 나온 곳: {k['project']}"
           + (f" | 다른 곳에서도 맞음: {', '.join(yes)}" if yes else "") + (f" | 맞지 않은 곳: {', '.join(no)}" if no else "")
           + (f" | 시험했지만 판단 불가: {', '.join(unsure)}" if unsure else "") + ("" if k["checks"] else " | 다른 프로젝트에서 확인한 적 없음")]
    if full:
        out += [f"  내용({who}): {k['body']}", f"  맞는 조건: {k['applies']}"]
        if k["tags"]:
            out.append(f"  분류: {', '.join(k['tags'])}")
        if k["evidence"]:
            out += [f"  근거 {e['id']} {e['title']}: {e['text']}" for e in k["evidence"]] if runs else [f"  근거 실험: {', '.join(e['id'] for e in k['evidence'])}"]
        for c in k["checks"]:
            out += [f"  {c['project']}에서 {RESULTS[c['holds']]}: " + "; ".join(f"{e['id']} {e['text']}" if runs else e["id"] for e in c["evidence"]) + (f" {c['note']}" if c["note"] else "")]
    return "\n".join(out)


def remove(key: str) -> None:
    """사람이 명령줄에서만 쓴다."""
    m = re.fullmatch(r"K-(\d+)", key.strip(), re.I)
    with open_shared() as db:
        if not m or not db.execute("DELETE FROM knowledge WHERE id = ?", (int(m[1]),)).rowcount:
            raise OntologyError(f"근거 {key}이(가) 없습니다")
