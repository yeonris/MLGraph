import sqlite3

import pytest

from mlgraph_knowledge.schema import Edge, Node
from mlgraph_knowledge.store import OntologyError


def lesson(i="l-x", **kw):
    return Node(i, "lesson", "교훈", "", kw.pop("provenance", "human"), "테스트", **kw)


def test_claim_without_evidence_is_rejected(store):
    with pytest.raises(OntologyError, match="근거 실험이 없는"):
        store.add_claim(lesson(), [])
    with pytest.raises(OntologyError, match="add_claim"):
        store.add_node(lesson())


def test_claim_needs_an_experiment_with_a_result(store):
    store.add_node(Node("bc-98", "experiment", "결과 없는 실험", "", "measured", "테스트"))
    for bad in ("없는-id", "h-scale-linear", "bc-98"):
        with pytest.raises(OntologyError):
            store.add_claim(lesson(), [bad])


def test_failed_claim_leaves_nothing_behind(store):
    before = store.revision()
    with pytest.raises(OntologyError):
        store.add_claim(lesson(), ["bc-02", "없는-id"])
    assert store.revision() == before


def test_raw_sql_cannot_bypass_the_evidence_rule(store):
    sql = ("INSERT INTO nodes(id, kind, title, provenance, generator, anchor, created_at)"
           " VALUES ('l-raw', 'lesson', 't', 'human', 'g', ?, '')")
    for anchor in (None, "h-scale-linear"):
        with pytest.raises(sqlite3.IntegrityError):
            store.db.execute(sql, (anchor,))
    store.db.execute(sql, ("bc-02",))
    assert store.out("l-raw", "evidence") == ["bc-02"]
    with pytest.raises(sqlite3.IntegrityError, match="마지막 근거"):
        store.db.execute("DELETE FROM edges WHERE src = 'l-raw'")
    with pytest.raises(sqlite3.IntegrityError):
        store.db.execute("DELETE FROM nodes WHERE id = 'bc-02'")


def test_schema_rejects_unknown_kinds_and_relations(store):
    with pytest.raises(OntologyError):
        store.add_node(Node("x", "idea", "모르는 종류", "", "human", "테스트"))
    for edge in (Edge("bc-02", "causes", "bc-01", "human", "t"), Edge("h-scale-linear", "tests", "bc-02", "human", "t")):
        with pytest.raises(OntologyError, match="스키마에 없는"):
            store.add_edge(edge)


def test_provenance_separates_fact_from_opinion(store):
    with pytest.raises(OntologyError):  # 의견을 측정된 사실로 둔갑시킬 수 없다
        store.add_claim(lesson(provenance="measured"), ["bc-02"])
    with pytest.raises(OntologyError):  # LLM이 결과를 만들어 넣을 수 없다
        store.add_node(Node("r-x", "result", "점수", "", "llm", "모델"))
    with pytest.raises(sqlite3.IntegrityError, match="고칠 수 없습니다"):
        store.db.execute("UPDATE nodes SET body = '0.99' WHERE id = 'r-bc-02'")


def test_verdict_must_come_from_a_completed_test_of_that_hypothesis(store):
    with pytest.raises(OntologyError, match="검증하지 않은"):
        store.add_edge(Edge("r-bc-02", "supports", "h-reg-strong", "rule", "t"))
    with pytest.raises(OntologyError, match="하나만"):
        store.add_edge(Edge("r-bc-02", "refutes", "h-scale-linear", "rule", "t"))
    assert store.verdicts("h-latent-more")["bc-09"] == "inconclusive"
    store.db.execute("DELETE FROM edges WHERE src = 'r-bc-09' AND rel = 'inconclusive'")
    with pytest.raises(OntologyError, match="완료되지 않은"):
        store.add_edge(Edge("r-bc-09", "refutes", "h-latent-more", "rule", "t"))


def test_superseded_lessons_and_their_proposals_leave_the_current_view(store):
    assert any(n.id == "p-latent-more-v1-1" for n in store.nodes("proposal"))
    store.add_claim(lesson("l-new"), ["bc-09"], about="h-latent-more", supersedes="l-latent-more-v1")
    assert "l-latent-more-v1" not in {n.id for n in store.nodes("lesson")}
    assert not any(n.id.startswith("p-latent-more") for n in store.nodes("proposal"))
    assert "l-latent-more-v1" in {n.id for n in store.nodes("lesson", current_only=False)}
