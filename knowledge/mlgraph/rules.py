"""프로젝트 전체에서 지킬 규칙. 사용자가 정한 것만 담는다.

실험 하나에 기대지 않으므로 온톨로지의 노드로 만들지 않고 표를 따로 둔다. 바꾸거나 내려도 이전 것은 남는다.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from mlgraph_knowledge.store import OntologyError, OntologyStore, now

TEXT, WHY = 200, 300  # AI가 일을 시작할 때마다 모두 읽으므로 짧게 둔다


@dataclass(frozen=True)
class Rule:
    id: str
    text: str
    why: str
    author: str
    at: str
    ended: str | None = None
    by: str | None = None  # 이 규칙을 대신한 규칙


def _short(name: str, text: str, most: int) -> str:
    text = " ".join(str(text or "").split())
    if len(text) > most:
        raise OntologyError(f"{name}은(는) {most}자까지 쓸 수 있습니다")
    return text


def rules(store: OntologyStore, past: bool = False) -> list[Rule]:
    """지금 지킬 규칙. past면 바꾸거나 내린 것까지."""
    if not store.db.execute("SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'rules'").fetchone():
        return []
    rows = store.db.execute("SELECT * FROM rules" + ("" if past else " WHERE ended_at IS NULL") + " ORDER BY id")
    return [Rule(f"rule-{r['id']}", r["text"], r["why"], r["author"], r["created_at"], r["ended_at"], r["replaced_by"] and f"rule-{r['replaced_by']}") for r in rows]


def _number(store: OntologyStore, rule: str) -> int:
    known = {r.id for r in rules(store)}
    if (rule := str(rule).strip()) not in known:
        old = rule in {r.id for r in rules(store, past=True)}
        raise OntologyError(f"{rule}은(는) 이미 바꾸거나 내린 규칙입니다" if old else f"규칙 '{rule}'이(가) 없습니다. 있는 것: {', '.join(sorted(known)) or '없음'}")
    return int(re.sub(r"\D", "", rule))


def add_rule(store: OntologyStore, text: str, why: str = "", replaces: str | None = None, author: str = "사용자") -> tuple[str, bool]:
    """(규칙 id, 새로 저장했는지). 같은 규칙이 있으면 그것을 쓴다. replaces를 주면 이전 규칙을 대신한다."""
    text, why = _short("규칙", text, TEXT), _short("이유", why, WHY)
    if not text:
        raise OntologyError("지킬 규칙을 적어 주세요")
    with store.transaction():
        old = _number(store, replaces) if replaces else None
        if same := next((r for r in rules(store) if r.text.casefold() == text.casefold()), None):
            if not old or same.id != f"rule-{old}":
                if old:
                    raise OntologyError(f"같은 규칙이 {same.id}에 있습니다")
                return same.id, False
            if same.why == why:
                return same.id, False
        store.db.execute("CREATE TABLE IF NOT EXISTS rules (id INTEGER PRIMARY KEY AUTOINCREMENT, text TEXT NOT NULL, why TEXT NOT NULL, author TEXT NOT NULL,"
                         " created_at TEXT NOT NULL, ended_at TEXT, replaced_by INTEGER REFERENCES rules(id))")
        new = store.db.execute("INSERT INTO rules(text, why, author, created_at) VALUES (?, ?, ?, ?)", (text, why, author, now())).lastrowid
        if old:
            store.db.execute("UPDATE rules SET ended_at = ?, replaced_by = ? WHERE id = ?", (now(), new, old))
    return f"rule-{new}", True


def end_rule(store: OntologyStore, rule: str) -> str:
    """더는 지키지 않는다. 적어 둔 것은 남는다."""
    with store.transaction():
        n = _number(store, rule)
        store.db.execute("UPDATE rules SET ended_at = ? WHERE id = ?", (now(), n))
    return f"rule-{n}"


def overview(store: OntologyStore) -> list[str]:
    found = rules(store)
    return [f"프로젝트 규칙 {len(found)}개 (사용자가 정함. 제안하거나 실험할 때 지킨다):",
            *(f"  {r.id} {r.text}" + (f" (이유: {r.why})" if r.why else "") for r in found)] if found else []
