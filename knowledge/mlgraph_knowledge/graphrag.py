"""GraphRAG: 텍스트 검색으로 출발점을 찾고, 그래프 이웃을 따라가며 근거를 모은다.

색인은 별도 SQLite 파일이라 온톨로지와 따로 만들고 지울 수 있다. 커뮤니티 요약은 만들지 않는다.
"""

from __future__ import annotations

import heapq
import sqlite3
from pathlib import Path

from .bundle import Bundle, Item
from .schema import LINKS, NODE_KINDS, RELATIONS
from .store import OntologyStore
from .textindex import TextIndex

# 관계를 한 번 건널 때 점수가 얼마나 남는지. 비교 대상은 여러 실험이 함께 가리키는 허브라 낮게 둔다.
WEIGHTS = {
    "produced": 0.95, "applies": 0.95, "about": 0.8, "tests": 0.7, "supports": 0.7, "refutes": 0.7,
    "inconclusive": 0.7, "evidence": 0.7, "leads_to": 0.8, "assumes": 0.6, "compared_to": 0.3,
    "derived_from": 0.8, "observed_in": 0.7, "adds": 0.7, "removes": 0.7,
    **dict.fromkeys(LINKS, 0.3),
}
SEEDS = 8        # 출발점 수
CUTOFF = 0.45    # 최고 점수의 이 비율보다 낮은 노드는 버린다
MAX_ITEMS = 14


def build(store: OntologyStore, path: str | Path) -> dict[str, int]:
    path = Path(path)
    path.unlink(missing_ok=True)
    db = sqlite3.connect(path)
    try:
        db.executescript("""
            CREATE TABLE node (id TEXT PRIMARY KEY, kind TEXT, text TEXT);
            CREATE TABLE edge (src TEXT, rel TEXT, dst TEXT);
            CREATE INDEX edge_src ON edge(src); CREATE INDEX edge_dst ON edge(dst);
            CREATE TABLE meta (key TEXT PRIMARY KEY, value TEXT);
        """)
        nodes = store.nodes()
        ids = {n.id for n in nodes}
        edges = [e for e in store.edges() if e.src in ids and e.dst in ids and e.rel in WEIGHTS]
        db.executemany("INSERT INTO node VALUES (?, ?, ?)",
                       [(n.id, n.kind, f"{n.title}. {n.body}".strip()) for n in nodes])
        db.executemany("INSERT INTO edge VALUES (?, ?, ?)", [(e.src, e.rel, e.dst) for e in edges])
        TextIndex(db).add_all((n.id, f"{NODE_KINDS[n.kind]} {n.title} {n.body}") for n in nodes)
        db.execute("INSERT INTO meta VALUES ('revision', ?)", (store.revision(),))
        db.commit()
        return {"nodes": len(nodes), "edges": len(edges)}
    finally:
        db.close()


def revision(path: str | Path) -> str:
    db = sqlite3.connect(path)
    try:
        return db.execute("SELECT value FROM meta WHERE key = 'revision'").fetchone()[0]
    finally:
        db.close()


def query(path: str | Path, question: str, keywords: str | None = None) -> Bundle:
    """keywords를 주면 질문 대신 그 낱말로 출발점을 찾는다(LLM이 검색어를 고른 경우)."""
    db = sqlite3.connect(path)
    try:
        return _query(db, question, keywords)
    finally:
        db.close()


def _query(db: sqlite3.Connection, question: str, keywords: str | None) -> Bundle:
    seeds = [] if keywords == "" else TextIndex(db).search(keywords or question, SEEDS)
    bundle = Bundle("graphrag", question, note="출발점: " + (", ".join(i for i, _ in seeds) or "없음"))
    if not seeds:
        return bundle
    # 출발점에서 가장 점수가 많이 남는 길을 따라 퍼뜨린다(곱셈판 다익스트라).
    best: dict[str, float] = {}
    trace: dict[str, str] = {}
    heap = [(-score, node, f"검색어와 일치 ({score:.2f})") for node, score in seeds]
    heapq.heapify(heap)
    while heap:
        neg, node, why = heapq.heappop(heap)
        if node in best or -neg < CUTOFF:
            continue
        best[node], trace[node] = -neg, why
        for src, rel, dst in db.execute("SELECT src, rel, dst FROM edge WHERE src = ?1 OR dst = ?1", (node,)):
            other = dst if src == node else src
            if other not in best:
                heapq.heappush(heap, (neg * WEIGHTS[rel], other, f"{node}에서 '{RELATIONS[rel][0]}' 관계로"))

    text = dict(db.execute("SELECT id, text FROM node"))
    kind = dict(db.execute("SELECT id, kind FROM node"))
    used: set[str] = set()
    for node in sorted(best, key=lambda n: (-best[n], n)):
        if len(bundle.items) >= MAX_ITEMS:
            break
        k = kind[node]
        if k in ("result", "change"):  # 결과와 설정 변경은 속한 실험과 한 항목으로 보여준다
            node = db.execute("SELECT src FROM edge WHERE dst = ? AND rel IN ('produced', 'applies')", (node,)).fetchone()[0]
            k = "experiment"
        if node in used:
            continue
        used.add(node)
        if k == "experiment":
            result, verdict = db.execute(
                "SELECT p.dst, v.rel FROM edge p LEFT JOIN edge v ON v.src = p.dst"
                " AND v.rel IN ('supports', 'refutes', 'inconclusive') WHERE p.src = ? AND p.rel = 'produced'",
                (node,)).fetchone()
            line = f"[{node}] {text[node]} 결과: {text[result]}" + (f" 판정: {RELATIONS[verdict][0]}." if verdict else "")
            cites: tuple[str, ...] = (node,)
        else:
            cites = tuple(r[0] for r in db.execute("SELECT dst FROM edge WHERE src = ? AND rel = 'evidence'", (node,)))
            line = f"[{NODE_KINDS[k]}] {text[node]}" + (f" 근거: {', '.join(cites)}." if cites else "")
        bundle.items.append(Item(line, cites, node, trace.get(node, "속한 결과가 뽑힘")))
    return bundle
