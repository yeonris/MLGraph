"""사용자가 정한 것: 프로젝트 전체의 규칙과 실험 하나를 보고 내린 결정."""

import sqlite3

import pytest

from mlgraph import query, record, rules, ui
from mlgraph.project import open_store
from mlgraph_knowledge.store import OntologyError, OntologyStore

from test_mlgraph_data import talk
from test_mlgraph_ui import exp as _exp


def exp(store, **kw):
    return _exp(store, [0.8, 0.81, 0.82, 0.8], **kw)


@pytest.fixture
def store():
    with OntologyStore() as s:
        yield s


def test_rules_come_first_and_keep_history(store):
    assert rules.rules(store) == [] and "규칙" not in query.overview(store)
    assert rules.add_rule(store, "  비상업용 모델은   쓰지 않는다 ", "공개할 프로젝트라서") == ("rule-1", True)
    assert "비상업용" in query.overview(store) and "아직 기록이 없습니다" in query.overview(store)  # 실험이 없어도 읽는다
    assert rules.add_rule(store, "비상업용 모델은 쓰지 않는다") == ("rule-1", False)
    rules.add_rule(store, "예측은 10ms 안에")
    assert rules.add_rule(store, "예측은 20ms 안에", replaces="rule-2") == ("rule-3", True)
    rules.end_rule(store, "rule-1")
    exp(store)
    text = query.overview(store)
    assert text.startswith("프로젝트 규칙 1개") and "rule-3 예측은 20ms 안에" in text and "비상업용" not in text and "10ms" not in text
    old = rules.rules(store, past=True)
    assert [(r.id, bool(r.ended), r.by) for r in old] == [("rule-1", True, None), ("rule-2", True, "rule-3"), ("rule-3", False, None)]
    assert rules.add_rule(store, "비상업용 모델은 쓰지 않는다") == ("rule-4", True)  # 내린 규칙은 다시 만들 수 있다


def test_rule_mistakes(store):
    rules.add_rule(store, "가")
    rules.add_rule(store, "나")
    assert rules.add_rule(store, "가", replaces="rule-1") == ("rule-1", False)
    assert rules.add_rule(store, "가", "이유", "rule-1") == ("rule-3", True)
    for bad, why in ((dict(text=" "), "적어 주세요"), (dict(text="가" * 201), "200자"), (dict(text="다", why="가" * 301), "300자"),
                     (dict(text="다", replaces="rule-9"), "없습니다"), (dict(text="다", replaces="rule-1"), "이미 바꾸거나"), (dict(text="나", replaces="rule-3"), "같은 규칙")):
        with pytest.raises(OntologyError, match=why):
            rules.add_rule(store, **bad)
    with pytest.raises(OntologyError, match="이미 바꾸거나"):
        rules.end_rule(store, "rule-1")
    assert [r.id for r in rules.rules(store)] == ["rule-2", "rule-3"]


def test_decision_leads_to_the_next_experiment(store):
    exp(store)
    did, pid = record.add_decision(store, "exp-001", "2차원은 너무 적다", "5차원으로 늘리기")
    assert record.add_decision(store, "exp-001", "2차원은 너무 적다", "5차원으로 늘리기") == (did, pid)  # 두 번 불러도 하나다
    assert store.get(did).provenance == store.get(pid).provenance == "human" and record.choices(store)[pid][0] == "go"
    text = query.overview(store)
    assert "exp-001을(를) 보고: 2차원은 너무 적다 → 다음 실험" in text and "사용자가 실행하기로 고른 제안 1개" in text and "사용자 의견" not in text
    assert query.experiment(store, "exp-001").count(did) == 1
    exp(store, config={"k": 1}, proposal=pid)
    assert "보고:" not in query.overview(store) and "(exp-002에서 함)" in query.experiment(store, "exp-001")  # 끝난 결정은 실험 카드에만 남는다


def test_decision_takes_up_a_proposal(store):
    exp(store)
    pid = record.add_proposal(store, "규제 늘리기", "과적합", ["exp-001"])
    record.choose(store, pid, "drop", "나중에")
    did, _ = record.add_decision(store, "exp-001", "규제부터 해 보자")
    assert record.add_decision(store, "exp-001", "규제부터 해 보자", proposal=pid) == (did, pid)  # 나중에 다음 실험을 붙인다
    assert record.choices(store)[pid] == ("go", "나중에")
    exp(store, config={"k": 1}, proposal=pid)
    for bad, why in ((("exp-001", " "), "적어 주세요"), (("exp-009", "가"), "기록에 없습니다"), (("exp-001", "가", "나", pid), "하나만"), (("exp-001", "가", "", pid), "이미 exp-002")):
        with pytest.raises(OntologyError, match=why):
            record.add_decision(store, *bad)
    assert len(record.decisions(store)) == 1  # 실패하면 아무것도 남지 않는다


def test_removing_decisions(store):
    exp(store)
    ai = record.add_proposal(store, "AI의 제안", "이유", ["exp-001"])
    one, made = record.add_decision(store, "exp-001", "하나", "새 실험")
    two, _ = record.add_decision(store, "exp-001", "둘", proposal=ai)
    three, mine = record.add_decision(store, "exp-001", "셋", "또 새 실험")
    assert set(record.remove(store, one)) == {one, made}  # 결정하면서 만든 것만 함께 지운다
    assert record.remove(store, two) == [two] and store.get(ai)
    assert record.remove(store, mine) == [mine] and record.decisions(store)[0].next is None  # 다음 실험만 지울 수도 있다
    _, done = record.add_decision(store, "exp-001", "넷", "한 실험")
    exp(store, config={"k": 1}, proposal=done)
    record.remove(store, record.decisions(store)[-1].node.id)
    assert store.one(done, "leads_to") == "exp-002" and not store.db.execute("PRAGMA foreign_key_check").fetchall()
    lesson, _ = record.add_lesson(store, "결론", ["exp-001"])
    with pytest.raises(OntologyError, match="기대고"):
        record.remove(store, record.add_proposal(store, "제안", "이유", ["exp-001"], lesson))


def test_old_files_stay_as_they_are(tmp_path):
    with open_store(tmp_path, True) as s:
        exp(s)
        s.db.execute("PRAGMA user_version = 1")
        rules.add_rule(s, "규칙")
        record.add_decision(s, "exp-001", "정함", "다음")
    folder = tmp_path / ".mlgraph"
    assert [p.name for p in folder.glob("*.db")] == ["ontology.db"]  # 형식을 바꾸지 않으므로 이전 버전에서도 열린다
    with sqlite3.connect(folder / "ontology.db") as c:
        assert c.execute("PRAGMA user_version").fetchone()[0] == 1
    with open_store(tmp_path) as s:
        s.upgrade()
        assert rules.rules(s)[0].text == "규칙" and record.decisions(s)[0].next.title == "다음"


def test_tools(tmp_path):
    base = dict(dataset="churn", metric="auc", config={"m": 1}, scores=[0.8, 0.81, 0.82, 0.8], seeds=[0, 1, 2, 3], split="fixed", margin=0.01)
    out, tools, words = talk(
        tmp_path,
        ("add_rule", dict(text="비상업용 모델은 쓰지 않는다", why="공개라서")),
        ("overview", {}),
        ("record_experiment", base),
        ("add_decision", dict(experiment="exp-001", text="규제를 늘려 보자", next="규제 10배")),
        ("add_rule", dict(text="상업용만 쓴다", replaces="rule-1")),
        ("overview", {}),
        ("end_rule", dict(rule="rule-2")),
        ("end_rule", dict(rule="rule-2")),
        ("add_decision", dict(experiment="exp-007", text="가")),
    )
    text = [t for _, t in out]
    assert [bad for bad, _ in out] == [False] * 7 + [True] * 2
    assert "rule-1 비상업용" in text[1] and "proposal='prop-1'" in text[3] and "rule-1을(를) 대신" in text[4]
    assert "rule-2 상업용만 쓴다" in text[5] and "사용자 (" in text[5] and "이미 바꾸거나" in text[7]
    assert all(t in words for t in ("add_rule", "end_rule", "add_decision", "알아서 해")) and len(tools.tools) == 25


def test_screen(tmp_path):
    with open_store(tmp_path, True) as s:
        exp(s)
    ui.shared.register(tmp_path)
    ui.act(tmp_path, "rule", {"id": "", "text": "<b>규칙</b>", "why": ""})
    ui.act(tmp_path, "rule", {"id": "rule-1", "text": "새 규칙", "why": "이유"})
    ui.act(tmp_path, "decide", {"x": "exp-001", "text": "이렇게 하자", "next": "다음 것"})
    b = ui.board(None, tmp_path)
    assert [(r["id"], bool(r["end"]), r["to"]) for r in b["RL"]] == [("rule-1", True, "rule-2"), ("rule-2", False, None)]
    assert (b["L"][0]["x"], b["L"][0]["nx"], b["P"][0]["v"], b["P"][0]["human"]) == ("exp-001", b["P"][0]["id"], "go", True)
    ui.act(tmp_path, "end_rule", {"id": "rule-2"})
    ui.act(tmp_path, "remove", {"id": b["L"][0]["id"]})
    b = ui.board(None, tmp_path)
    assert all(r["end"] for r in b["RL"]) and not b["L"] and not b["P"]
    for name, d in (("rule", {"text": " "}), ("decide", {"x": "exp-001", "text": ""}), ("end_rule", {"id": "rule-1"})):
        with pytest.raises(OntologyError):
            ui.act(tmp_path, name, d)
