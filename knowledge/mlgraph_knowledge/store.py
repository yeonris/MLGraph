"""온톨로지 저장소(SQLite). 규칙은 파이썬이 아니라 DB의 제약과 트리거로 지킨다.

다른 도구가 SQL로 직접 써도 근거 없는 주장은 들어가지 않는다.
"""

from __future__ import annotations

import hashlib
import json
import sqlite3
from contextlib import closing, contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable, Iterator

from .schema import (
    CLAIM_KINDS,
    FACT_KINDS,
    NODE_KINDS,
    PROVENANCE,
    RELATIONS,
    SCHEMA_VERSION,
    VERDICTS,
    Edge,
    Node,
)


class OntologyError(ValueError):
    """스키마나 근거 규칙을 어긴 저장 요청."""


def _in(values: Iterable[str]) -> str:
    return "(" + ", ".join(f"'{v}'" for v in values) + ")"


_NODES = f"""(
    id TEXT PRIMARY KEY,
    kind TEXT NOT NULL CHECK (kind IN {_in(NODE_KINDS)}),
    title TEXT NOT NULL CHECK (length(trim(title)) > 0),
    body TEXT NOT NULL DEFAULT '',
    provenance TEXT NOT NULL CHECK (provenance IN {_in(PROVENANCE)}),
    generator TEXT NOT NULL CHECK (length(trim(generator)) > 0),
    data TEXT NOT NULL DEFAULT '{{}}' CHECK (json_valid(data)),
    anchor TEXT REFERENCES nodes(id),
    batch TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL,
    CHECK ((kind IN {_in(FACT_KINDS)}) = (provenance = 'measured')),
    CHECK ((kind IN {_in(CLAIM_KINDS)}) = (anchor IS NOT NULL))
)"""
_DDL = f"""
CREATE TABLE IF NOT EXISTS nodes {_NODES};
CREATE TABLE IF NOT EXISTS edges (
    src TEXT NOT NULL REFERENCES nodes(id),
    rel TEXT NOT NULL,
    dst TEXT NOT NULL REFERENCES nodes(id),
    provenance TEXT NOT NULL CHECK (provenance IN {_in(PROVENANCE)}),
    generator TEXT NOT NULL CHECK (length(trim(generator)) > 0),
    data TEXT NOT NULL DEFAULT '{{}}' CHECK (json_valid(data)),
    PRIMARY KEY (src, rel, dst),
    CHECK (src <> dst)
);
CREATE INDEX IF NOT EXISTS edges_dst ON edges(dst, rel);
CREATE TABLE IF NOT EXISTS relation_rules (
    rel TEXT NOT NULL, src_kind TEXT NOT NULL, dst_kind TEXT NOT NULL,
    PRIMARY KEY (rel, src_kind, dst_kind)
);

CREATE TRIGGER IF NOT EXISTS edge_shape BEFORE INSERT ON edges
WHEN NOT EXISTS (
    SELECT 1 FROM relation_rules r
    JOIN nodes s ON s.id = NEW.src AND s.kind = r.src_kind
    JOIN nodes d ON d.id = NEW.dst AND d.kind = r.dst_kind
    WHERE r.rel = NEW.rel)
BEGIN SELECT RAISE(ABORT, '스키마에 없는 관계입니다'); END;

-- 주장의 근거는 결과까지 기록된 실험이어야 한다.
CREATE TRIGGER IF NOT EXISTS claim_anchor BEFORE INSERT ON nodes
WHEN NEW.anchor IS NOT NULL AND NOT EXISTS (
    SELECT 1 FROM nodes n JOIN edges e ON e.src = n.id AND e.rel = 'produced'
    WHERE n.id = NEW.anchor AND n.kind = 'experiment')
BEGIN SELECT RAISE(ABORT, '근거가 결과 있는 실험이 아닙니다'); END;
CREATE TRIGGER IF NOT EXISTS claim_anchor_edge AFTER INSERT ON nodes
WHEN NEW.anchor IS NOT NULL
BEGIN INSERT INTO edges(src, rel, dst, provenance, generator)
      VALUES (NEW.id, 'evidence', NEW.anchor, NEW.provenance, NEW.generator); END;
CREATE TRIGGER IF NOT EXISTS evidence_has_result BEFORE INSERT ON edges
WHEN NEW.rel = 'evidence' AND NOT EXISTS (
    SELECT 1 FROM edges WHERE src = NEW.dst AND rel = 'produced')
BEGIN SELECT RAISE(ABORT, '근거가 결과 있는 실험이 아닙니다'); END;
CREATE TRIGGER IF NOT EXISTS keep_anchor_edge BEFORE DELETE ON edges
WHEN OLD.rel = 'evidence' AND EXISTS (SELECT 1 FROM nodes WHERE id = OLD.src AND anchor = OLD.dst)
BEGIN SELECT RAISE(ABORT, '주장의 마지막 근거는 지울 수 없습니다'); END;

-- 판정은 그 가설을 실제로 검증한 실험의 결과에서만 나온다. 실행 실패는 지지도 반박도 아니다.
CREATE TRIGGER IF NOT EXISTS verdict_is_grounded BEFORE INSERT ON edges
WHEN NEW.rel IN {_in(VERDICTS)} AND NOT EXISTS (
    SELECT 1 FROM edges p JOIN edges t ON t.src = p.src AND t.rel = 'tests' AND t.dst = NEW.dst
    WHERE p.rel = 'produced' AND p.dst = NEW.src)
BEGIN SELECT RAISE(ABORT, '이 가설을 검증하지 않은 실험의 판정입니다'); END;
CREATE TRIGGER IF NOT EXISTS failed_run_has_no_verdict BEFORE INSERT ON edges
WHEN NEW.rel IN ('supports', 'refutes') AND
     (SELECT json_extract(data, '$.status') FROM nodes WHERE id = NEW.src) IS NOT 'completed'
BEGIN SELECT RAISE(ABORT, '완료되지 않은 실행으로는 지지나 반박을 기록할 수 없습니다'); END;
CREATE TRIGGER IF NOT EXISTS one_verdict BEFORE INSERT ON edges
WHEN NEW.rel IN {_in(VERDICTS)} AND EXISTS (
    SELECT 1 FROM edges WHERE src = NEW.src AND dst = NEW.dst AND rel IN {_in(VERDICTS)})
BEGIN SELECT RAISE(ABORT, '같은 결과와 가설에는 판정이 하나만 있어야 합니다'); END;

-- 노드는 고치지 않고 새 노드로 대체(supersedes)한다.
CREATE TRIGGER IF NOT EXISTS nodes_are_immutable BEFORE UPDATE ON nodes
BEGIN SELECT RAISE(ABORT, '노드는 고칠 수 없습니다. 새 노드로 대체하세요'); END;
CREATE TRIGGER IF NOT EXISTS edges_are_immutable BEFORE UPDATE ON edges
BEGIN SELECT RAISE(ABORT, '관계는 고칠 수 없습니다'); END;
"""


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class OntologyStore:
    def __init__(self, path: str | Path = ":memory:") -> None:
        self.path = str(path)
        self.db = sqlite3.connect(self.path, isolation_level=None)
        self.db.row_factory = sqlite3.Row
        self.db.execute("PRAGMA foreign_keys = ON")
        version = self.db.execute("PRAGMA user_version").fetchone()[0]
        if not 0 <= version <= SCHEMA_VERSION:
            raise OntologyError(f"이 기록은 더 새로운 MLGraph로 만들었습니다(형식 {version}). MLGraph를 업데이트한 뒤 여세요")
        self.db.executescript(_DDL)
        if not version:  # 읽기만 할 때 파일을 건드리지 않는다
            self.db.execute(f"PRAGMA user_version = {SCHEMA_VERSION}")
        self.db.executemany(
            "INSERT OR IGNORE INTO relation_rules VALUES (?, ?, ?)",
            [(rel, s, d) for rel, (_, pairs) in RELATIONS.items() for s, d in pairs],
        )

    def close(self) -> None:
        self.db.close()

    def upgrade(self) -> None:
        """예전 형식의 파일에 발견과 피처를 넣을 수 있게 한다. 바꾸기 전 파일은 옆에 남긴다.

        노드 종류는 표의 제약에 적혀 있고 SQLite는 제약을 고치지 못하므로 표를 새로 만들어 옮긴다.
        """
        def version() -> int:
            return self.db.execute("PRAGMA user_version").fetchone()[0]

        if version() >= SCHEMA_VERSION:
            return
        if self.db.in_transaction:
            raise OntologyError("저장하는 중에는 기록의 형식을 바꿀 수 없습니다")
        self.db.execute("PRAGMA foreign_keys = OFF")  # 켜 두면 표를 지울 때 이어진 행까지 지운다
        try:
            with self.transaction():
                if (old := version()) >= SCHEMA_VERSION:  # 기다리는 동안 다른 프로그램이 먼저 바꿨다
                    return
                self._copy(old)
                names = [r[0] for r in self.db.execute("SELECT name FROM sqlite_master WHERE type = 'trigger'")]
                for name in names:
                    self.db.execute(f'DROP TRIGGER "{name}"')
                cols = "id, kind, title, body, provenance, generator, data, anchor, batch, created_at"
                self.db.execute(f"CREATE TABLE nodes_new {_NODES}")
                self.db.execute(f"INSERT INTO nodes_new(rowid, {cols}) SELECT rowid, {cols} FROM nodes")
                self.db.execute("DROP TABLE nodes")
                self.db.execute("ALTER TABLE nodes_new RENAME TO nodes")
                part = ""
                for line in _DDL.splitlines(keepends=True):  # executescript는 하던 저장을 먼저 끝내 버린다
                    part += line
                    if sqlite3.complete_statement(part):
                        self.db.execute(part)
                        part = ""
                if self.db.execute("PRAGMA foreign_key_check").fetchone():
                    raise OntologyError("기록을 새 형식으로 옮기지 못했습니다. 원래 기록은 그대로입니다")
                self.db.execute(f"PRAGMA user_version = {SCHEMA_VERSION}")
        finally:
            self.db.execute("PRAGMA foreign_keys = ON")

    def _copy(self, old: int) -> None:
        if self.path == ":memory:" or not self.db.execute("SELECT 1 FROM nodes").fetchone():
            return
        here = Path(self.path)
        to = next(p for n in range(1, 1000) if not (p := here.with_name(f"{here.stem}-v{old}{f'-{n}' if n > 1 else ''}.db")).exists())
        with closing(sqlite3.connect(self.path)) as src, closing(sqlite3.connect(to)) as dst:
            src.backup(dst)

    def __enter__(self) -> "OntologyStore":
        return self

    def __exit__(self, *_: object) -> None:
        self.close()

    @contextmanager
    def transaction(self) -> Iterator[None]:
        """중간에 실패하면 전체를 되돌린다. 안쪽 transaction은 바깥에 합쳐진다."""
        if self.db.in_transaction:
            yield
            return
        self.db.execute("BEGIN IMMEDIATE")
        try:
            yield
        except BaseException:
            self.db.execute("ROLLBACK")
            raise
        self.db.execute("COMMIT")

    # 쓰기 -----------------------------------------------------------------

    def _insert_node(self, node: Node, anchor: str | None) -> None:
        try:
            self.db.execute(
                "INSERT INTO nodes(id, kind, title, body, provenance, generator, data, anchor, batch, created_at)"
                " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    node.id, node.kind, node.title, node.body, node.provenance, node.generator,
                    json.dumps(node.data, ensure_ascii=False, sort_keys=True), anchor, node.batch,
                    node.created_at or now(),
                ),
            )
        except sqlite3.IntegrityError as exc:
            raise OntologyError(f"{node.id}: {exc}") from exc

    def add_node(self, node: Node) -> None:
        if node.kind in CLAIM_KINDS:
            raise OntologyError(f"{node.id}: 교훈과 제안은 add_claim으로 근거와 함께 저장하세요")
        self._insert_node(node, None)

    def add_edge(self, edge: Edge) -> None:
        try:
            self.db.execute(
                "INSERT INTO edges(src, rel, dst, provenance, generator, data) VALUES (?, ?, ?, ?, ?, ?)",
                (edge.src, edge.rel, edge.dst, edge.provenance, edge.generator,
                 json.dumps(edge.data, ensure_ascii=False, sort_keys=True)),
            )
        except sqlite3.IntegrityError as exc:
            raise OntologyError(f"{edge.src} -{edge.rel}-> {edge.dst}: {exc}") from exc

    def add_claim(
        self,
        node: Node,
        evidence: Iterable[str],
        about: str | None = None,
        supersedes: str | None = None,
    ) -> None:
        """교훈이나 제안을 근거 실험과 함께 저장한다. 근거가 하나라도 잘못되면 아무것도 남지 않는다."""
        ids = list(dict.fromkeys(evidence))
        if node.kind not in CLAIM_KINDS:
            raise OntologyError(f"{node.id}: {node.kind}은(는) 주장이 아닙니다")
        if not ids:
            raise OntologyError(f"{node.id}: 근거 실험이 없는 주장은 저장할 수 없습니다")
        with self.transaction():
            self._insert_node(node, ids[0])
            for exp in ids[1:]:
                self.add_edge(Edge(node.id, "evidence", exp, node.provenance, node.generator))
            if about:
                self.add_edge(Edge(node.id, "about", about, node.provenance, node.generator))
            if supersedes:
                self.add_edge(Edge(node.id, "supersedes", supersedes, node.provenance, node.generator))

    # 읽기 -----------------------------------------------------------------

    @staticmethod
    def _node(row: sqlite3.Row) -> Node:
        return Node(row["id"], row["kind"], row["title"], row["body"], row["provenance"],
                    row["generator"], json.loads(row["data"]), row["batch"], row["created_at"])

    def get(self, node_id: str) -> Node:
        row = self.db.execute("SELECT * FROM nodes WHERE id = ?", (node_id,)).fetchone()
        if row is None:
            raise KeyError(node_id)
        return self._node(row)

    def nodes(self, kind: str | None = None, current_only: bool = True) -> list[Node]:
        """기본값은 대체된 교훈과 제안을 뺀 현재 상태다."""
        sql = "SELECT * FROM nodes WHERE (? IS NULL OR kind = ?)"
        if current_only:
            # 대체된 교훈과, 그 교훈에서만 나온 제안을 뺀다.
            sql += (" AND id NOT IN (SELECT dst FROM edges WHERE rel = 'supersedes')"
                    " AND id NOT IN (SELECT l.dst FROM edges l JOIN edges s ON s.rel = 'supersedes' AND s.dst = l.src"
                    " WHERE l.rel = 'leads_to')")
        return [self._node(r) for r in self.db.execute(sql + " ORDER BY rowid", (kind, kind))]

    def edges(self, src: str | None = None, rel: str | None = None, dst: str | None = None) -> list[Edge]:
        rows = self.db.execute(
            "SELECT * FROM edges WHERE (?1 IS NULL OR src = ?1) AND (?2 IS NULL OR rel = ?2)"
            " AND (?3 IS NULL OR dst = ?3) ORDER BY rowid", (src, rel, dst))
        return [Edge(r["src"], r["rel"], r["dst"], r["provenance"], r["generator"], json.loads(r["data"]))
                for r in rows]

    def out(self, src: str, rel: str) -> list[str]:
        return [e.dst for e in self.edges(src=src, rel=rel)]

    def into(self, dst: str, rel: str) -> list[str]:
        return [e.src for e in self.edges(rel=rel, dst=dst)]

    def one(self, src: str, rel: str) -> str | None:
        found = self.out(src, rel)
        return found[0] if found else None

    def verdicts(self, hypothesis: str) -> dict[str, str]:
        """{실험 id: 판정}. 실험 순서를 지킨다."""
        rows = self.db.execute(
            f"SELECT p.src AS exp, v.rel AS verdict FROM edges v JOIN edges p ON p.dst = v.src AND p.rel = 'produced'"
            f" WHERE v.dst = ? AND v.rel IN {_in(VERDICTS)} ORDER BY p.src", (hypothesis,))
        return {r["exp"]: r["verdict"] for r in rows}

    def experiment_rows(self) -> list[dict[str, Any]]:
        """실험 하나를 한 줄로 편 보기. 세 방식이 모두 같은 사실에서 출발한다."""
        rows = []
        for exp in self.nodes("experiment"):
            result = self.get(self.one(exp.id, "produced"))
            change_id = self.one(exp.id, "applies")
            hyp = self.one(exp.id, "tests")
            rows.append({
                "id": exp.id, "title": exp.title, "body": exp.body, **exp.data, "batch": exp.batch,
                "result_id": result.id, "result_text": result.body, "result": result.data,
                "change": self.get(change_id) if change_id else None,
                "parent": self.one(exp.id, "compared_to"),
                "hypothesis": hyp,
                "verdict": self.verdicts(hyp).get(exp.id) if hyp else None,
            })
        return rows

    def revision(self) -> str:
        """내용 전체의 지문. 시각은 넣지 않으므로 같은 기록이면 항상 같다."""
        h = hashlib.sha256()
        for r in self.db.execute("SELECT id, kind, title, body, provenance, generator, data FROM nodes ORDER BY id"):
            h.update(json.dumps(tuple(r), ensure_ascii=False).encode())
        for r in self.db.execute("SELECT src, rel, dst, provenance FROM edges ORDER BY src, rel, dst"):
            h.update(json.dumps(tuple(r), ensure_ascii=False).encode())
        return h.hexdigest()[:12]
