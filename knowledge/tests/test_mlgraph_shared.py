import pytest

from mlgraph import shared
from mlgraph.project import open_store
from mlgraph.record import record_experiment
from mlgraph_knowledge.store import OntologyError

BASE = dict(dataset="churn", metric="auc", config={"model": "rf", "depth": 3}, scores=[0.80, 0.81, 0.79, 0.80], seeds=[0, 1, 2, 3],
            n_train=80, n_test=20, margin=0.01)
NEXT = dict(dataset="churn", config={"model": "rf", "depth": 9}, scores=[0.90, 0.91, 0.895, 0.90], seeds=[0, 1, 2, 3], parent="exp-001",
            structure=[{"type": "RandomForest", "detail": "depth 9"}])


def make(folder, *runs):
    folder.mkdir()
    with open_store(folder, create=True) as s:
        for r in runs:
            record_experiment(s, **r)
    return folder


@pytest.fixture
def two(tmp_path):
    bad = dict(dataset="churn", metric="auc", config={"model": "x"}, error="메모리 부족")
    return make(tmp_path / "이탈 예측", BASE, NEXT), make(tmp_path / "가격 예측", BASE, NEXT, bad)


SCALE = dict(kind="insight", title="선형 모델은 표준화부터 한다", body="단위가 다르면 규제가 고르게 걸리지 않는다.", applies="열마다 단위가 다른 정형 데이터", tags=["전처리"])


def test_what_cannot_be_saved(two):
    a, b = two
    for kw, why in (({}, "근거 실험"), ({"evidence": ["exp-009"]}, "exp-009"), ({"evidence": ["exp-001"], "applies": " "}, "맞는 조건"),
                    ({"evidence": ["exp-001"], "kind": "tip"}, "kind")):
        with pytest.raises(OntologyError, match=why):
            shared.save(a, **{**SCALE, **kw})
    assert shared.find() == []
    key = shared.save(a, **SCALE, evidence=["exp-001"])
    with pytest.raises(OntologyError, match="같은 제목"):
        shared.save(b, **SCALE, evidence=["exp-001"])
    for project, ids, why in ((a, ["exp-001"], "이 프로젝트에서 나온"), (b, ["exp-003"], "실패한 실험"), (b, [], "필요합니다")):
        with pytest.raises(OntologyError, match=why):
            shared.check(project, key, True, ids)
    with pytest.raises(OntologyError, match="K-7"):
        shared.check(b, "K-7", True, ["exp-001"])
    assert shared.find()[0]["checks"] == []


def test_replacing_and_user_knowledge(two):
    a, b = two
    old = shared.save(a, **SCALE, evidence=["exp-001"])
    shared.check(b, old, True, ["exp-002"])
    shared.check(b, old, False, ["exp-002"])
    assert [c["holds"] for c in shared.find()[0]["checks"]] == [False]
    new = shared.save(a, **{**SCALE, "applies": "더 좁은 조건"}, evidence=["exp-001"], replaces=old)
    assert [k["key"] for k in shared.find()] == [new] and shared.find()[0]["checks"] == []
    with pytest.raises(OntologyError, match=new):
        shared.check(b, old, True, ["exp-001"])
    mine = shared.save(a, **{**SCALE, "title": "배포는 CPU로 한다"}, human=True, author="사용자")
    assert "사용자가 남김" in shared.render(shared.find("CPU 배포")[0])
    with pytest.raises(OntologyError, match="사용자가 남긴"):
        shared.save(a, **{**SCALE, "title": "다른 제목"}, evidence=["exp-001"], replaces=mine)


def test_private_project_keeps_its_knowledge(two):
    a, b = two
    shared.set_sharing(a, False)
    key = shared.save(b, **SCALE, evidence=["exp-001"])
    for call in (lambda: shared.save(a, **{**SCALE, "title": "다른 것"}, evidence=["exp-001"]), lambda: shared.check(a, key, True, ["exp-001"])):
        with pytest.raises(OntologyError, match="나누지 않도록"):
            call()
    assert [k["key"] for k in shared.find(outside=a)] == [key]
