"""한 방향에만 머물러 있는지 알아내고 다른 방향을 권하는지."""

import re

import pytest

import mlgraph
from mlgraph import query, record, ui
from mlgraph.directions import _NAMES, AREAS, area_of, look
from mlgraph.project import open_store
from mlgraph.server import Area
from mlgraph_knowledge.store import OntologyError, OntologyStore

from test_mlgraph_data import talk

SAME, UP = [0.8, 0.81, 0.79, 0.8], [0.9, 0.92, 0.88, 0.91]


@pytest.fixture
def store():
    with OntologyStore() as s:
        yield s


def exp(store, config, scores=SAME, parent="exp-001", dataset="d", **kw):
    kw = {"scores": scores, "seeds": [0, 1, 2, 3]} | kw
    if kw["scores"] is None:
        kw = {k: v for k, v in kw.items() if k not in ("scores", "seeds")}
    return record.record_experiment(store, dataset=dataset, metric="auc", config=config, split="fixed", parent=parent, **kw)["id"]


def tune(store, n, start=1, **kw):
    return [exp(store, {"lr": i} if i % 2 else {"depth": i}, **kw) for i in range(start, start + n)]


def held(store, name="d"):
    return look(store, query.rows(store))[name].stuck


def test_names():
    want = {"tuning": "lr optimizer.lr model.depth numLeaves feature_fraction max_features dropout C subsample grad_clip label_smoothing hidden_dim optimizer.name", "feature": "features n_features lag_7 seq_len",
            "prep": "scale target_encoding imputer", "reduce": "latent_dim encoder pca", "balance": "class_weight scale_pos_weight oversampling augment", "model": "model model.name backbone",
            "loss": "loss loss.name objective log_target", "ensemble": "combines stacking", "post": "threshold", "valid": "n_folds cv"}
    assert {n: area_of(n) for a, names in want.items() for n in names.split()} == {n: a for a, names in want.items() for n in names.split()}
    assert not any(map(area_of, ("tau", "note", "seed", "x", "", "피처")))  # 모르는 이름은 추측하지 않는다
    assert {a for a, _ in _NAMES} == set(AREAS) == set(Area.__args__)


def test_says_so_only_after_five(store):
    exp(store, {}, parent=None)
    tune(store, 4)
    assert held(store) is None and "머물러" not in query.overview(store)
    last = tune(store, 1, 5)[0]
    s = held(store)
    assert (s.area, s.same, len(s.ids), dict(s.params)) == ("tuning", 5, 5, {"lr": 3, "depth": 2})
    text = query.overview(store)
    assert "최근 실험 5개가 모두 '모델 세부 설정'만 바꿨고 (lr 3번, depth 2번)" in text and "feature 피처와 입력" in text and "tuning 모델" not in text
    assert query.stuck(store, last) and not query.stuck(store, "exp-002")


def test_one_side_step_is_not_a_new_direction(store):
    exp(store, {}, parent=None)
    tune(store, 3)
    exp(store, {"model": "b"})
    assert held(store) is None
    tune(store, 2, 4)
    assert (held(store).same, len(held(store).ids)) == (5, 6)
    exp(store, {"loss": "focal"})
    assert held(store) is None  # 방금 다른 방향으로 옮겼다


def test_only_a_new_best_counts_as_progress(store):
    exp(store, {}, parent=None)
    bad = exp(store, {"lr": 9}, [0.5, 0.52, 0.48, 0.5])
    tune(store, 3)
    exp(store, {"lr": 7}, parent=bad)  # 나빠진 실험보다 나아졌을 뿐이다
    assert query.rows(store)[-1].result["outcome"] == "improved" and len(held(store).ids) == 5
    exp(store, {"lr": 8}, UP)
    assert held(store) is None and look(store, query.rows(store))["d"].won["tuning"] == 2
    tune(store, 4, 10)
    assert held(store) is None


def test_what_is_left_out(store):
    exp(store, {}, parent=None)
    tune(store, 2)
    exp(store, {"lr": 5}, None, finding="점검만 했다")  # 점수가 없는 실험은 세지 않는다
    tune(store, 2, 6)
    assert held(store) is None
    exp(store, {"lr": 11}, None, error="메모리 부족")  # 실패도 해 본 것이다
    assert len(held(store).ids) == 5
    exp(store, {"other": 1}, parent=None)
    assert held(store) is None  # 새 기준에서 다시 시작했다
    exp(store, {}, parent=None, dataset="e")
    for i in range(5):
        exp(store, {"tau": i}, parent=store.nodes("experiment")[-1].id if i else "exp-009", dataset="e")
    s = held(store, "e")
    assert s.area == "tau" and "설정 tau" in str(s) and look(store, query.rows(store))["e"].unknown == ["tau"]


def test_a_proposal_in_another_direction_answers_it(store):
    exp(store, {}, parent=None)
    ids = tune(store, 5)
    record.add_proposal(store, "더 깊게", "이어서", ids[-1:], direction="tuning")
    record.add_proposal(store, "다른 것", "까닭", ids[-1:])
    assert query.stuck(store, ids[-1])
    pid = record.add_proposal(store, "비율 피처", "안 해 봄", ids, direction="feature")
    assert not query.stuck(store, ids[-1]) and f"다른 방향 제안이 있다: {pid}" in query.overview(store)
    record.choose(store, pid, "drop")
    assert not query.stuck(store, ids[-1])  # 보류했으면 다시 조르지 않는다
    with pytest.raises(OntologyError, match="방향"):
        record.add_proposal(store, "가", "나", ids, direction="없는 것")


def test_tools_say_it_while_working(tmp_path, capsys):
    base = dict(dataset="d", metric="auc", scores=SAME, seeds=[0, 1, 2, 3], split="fixed", margin=0.01)
    out, tools, words = talk(
        tmp_path,
        ("record_experiment", base | {"config": {}}),
        *(("record_experiment", base | {"config": {"lr": i}, "parent": "exp-001"}) for i in range(5)),
        ("get_experiment", {"id": "exp-006"}),
        ("add_proposal", dict(title="비율 피처", why="안 해 봄", evidence=["exp-006"], direction="feature")),
        ("get_experiment", {"id": "exp-006"}),
        ("add_proposal", dict(title="가", why="나", evidence=["exp-006"], direction="magic")),
    )
    text = [t for _, t in out]
    assert [bad for bad, _ in out] == [False] * 9 + [True]
    assert ["add_proposal로 남기고" in t for t in text[:7]] == [False] * 5 + [True] * 2 and "머물" not in text[8] and "add_proposal로" not in text[8]
    assert "한 방향으로 파고들지 않는다" in words and len(tools.tools) == 25
    with mlgraph.run(project=tmp_path, dataset="e", metric="auc", config={}, quiet=True) as r:
        r.score(0, 0.5)
    for i in range(5):
        with mlgraph.run(project=tmp_path, dataset="e", metric="auc", config={"lr": i}, parent="exp-007") as r:
            r.score(0, 0.5)
    said = capsys.readouterr().out
    assert len(re.findall("최근 실험 5개가 모두", said)) == 1


def test_screen(tmp_path):
    with open_store(tmp_path, True) as s:
        exp(s, {}, parent=None)
        ids = tune(s, 5)
        pid = record.add_proposal(s, "비율 피처", "안 해 봄", ids, direction="feature")
    ui.shared.register(tmp_path)
    b = ui.board(None, tmp_path)
    w = b["W"][b["DS"][0]["id"]]
    assert w["tried"] == [["모델 세부 설정", 5, 0]] and w["other"] == [pid] and b["P"][0]["dir"] == "피처와 입력" and len(w["left"]) == 9
    assert w["stuck"] == {"n": 5, "same": 5, "t": "모델 세부 설정", "ps": [("lr", 3), ("depth", 2)], "from": ids[0], "to": ids[-1]}
    source = (ui.Path(ui.__file__).parent / "ui" / "en.js").read_text(encoding="utf-8")
    assert all(f"\n{x}|" in source or f"`{x}|" in source for pair in AREAS.values() for x in pair)  # 방향 이름은 영어로도 나온다
