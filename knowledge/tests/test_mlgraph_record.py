import importlib.util
import json
from pathlib import Path

import numpy as np
import pytest

import mlgraph
from mlgraph import data, query
from mlgraph.project import find_project, open_store
from mlgraph.record import add_hypothesis, add_interpretation, add_lesson, add_link, add_proposal, contrast, flatten, record_experiment, remove, remove_link
from mlgraph_knowledge.ingest import ingest
from mlgraph_knowledge.store import OntologyError, OntologyStore

ROOT = Path(__file__).resolve().parent.parent
SEEDS = list(range(10))
NOISE = np.random.default_rng(0).normal(0, 0.003, 10)


@pytest.fixture
def db(tmp_path):
    with open_store(tmp_path, create=True) as s:
        yield s


def scores(level, seed=1):
    return list(level + NOISE + np.random.default_rng(seed).normal(0, 0.001, 10))


def base(db, **kw):
    return record_experiment(db, **{**dict(dataset="d", metric="auc", config={"lr": 0.1}, scores=scores(0.8), seeds=SEEDS,
                                           n_train=80, n_test=20, margin=0.01), **kw})


def count(db):
    return tuple(db.db.execute(f"SELECT count(*) FROM {t}").fetchone()[0] for t in ("nodes", "edges"))


@pytest.mark.parametrize("lang", ["en", "ko"])
def test_same_verdicts_as_the_original_29_experiments(tmp_path, lang):
    """새 기록 함수가 시험 구현과 같은 차이, 구간, 결과, 판정을 낸다."""
    spec = importlib.util.spec_from_file_location("import_demo", ROOT / "examples" / "import_demo.py")
    demo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(demo)
    ids = demo.import_demo(tmp_path, with_structure=False, lang=lang)
    old = OntologyStore()
    ingest(old, json.loads(demo.RECORDS.read_text(encoding="utf-8")))
    want = {r["id"]: r for r in old.experiment_rows()}
    with open_store(tmp_path) as new:
        got = {r.id: r for r in query.rows(new)}
    assert len(ids) == len(want) == 29
    compared = 0
    for name, new_id in ids.items():
        a, b = want[name], got[new_id]
        assert (a["result"]["outcome"], a["verdict"]) == (b.result["outcome"], b.verdict), name
        assert (a["parent"] and ids[a["parent"]]) == b.parent
        if "ci" in a["result"]:
            compared += 1
            assert b.result["ci"] == pytest.approx(a["result"]["ci"], abs=6e-5)
            assert b.result["diff"] == pytest.approx(a["result"]["diff"], abs=6e-5)
    assert compared == 26
    with open_store(tmp_path) as new:
        effect = [x.effect for x in data.features(new)]
        assert len(new.nodes("finding")) == 10 and [effect.count(k) for k in ("helped", "hurt", "unclear", "new")] == [2, 2, 2, 6]


def test_change_and_verdict_are_computed(db):
    base(db)
    hyp, _ = add_hypothesis(db, "학습률을 낮추면 오른다", "improve", assumptions=["학습이 불안정하다"])
    done = base(db, config={"lr": 0.01}, scores=scores(0.85, 2), parent="exp-001", hypothesis=hyp, margin=None)
    row = query.rows(db)[1]
    assert done["id"] == "exp-002" and row.changes == [{"param": "lr", "before": 0.1, "after": 0.01}]
    assert row.result["outcome"] == "improved" and row.verdict == "supports" and row.result["margin"] == 0.01


def test_lower_is_better(db):
    base(db, metric="rmse", scores=scores(0.8))
    hyp, _ = add_hypothesis(db, "나아진다", "improve")
    base(db, metric="rmse", scores=scores(0.7, 2), config={"lr": 0.2}, parent="exp-001", hypothesis=hyp)
    r = query.rows(db)[1]
    assert r.result["diff"] < 0 and r.result["ci"][0] < r.result["ci"][1] < 0
    assert r.result["outcome"] == "improved" and r.verdict == "supports"
    assert "exp-002" in query.search(db, sort="best").splitlines()[1]


@pytest.mark.parametrize("metric,higher", [("roc_auc", True), ("val_loss", False), ("RMSE", False), ("neg_mean_squared_error", True),
                                           ("Macro F1", True)])
def test_direction_from_name(db, metric, higher):
    base(db, metric=metric)
    assert query.rows(db)[0].result["higher_is_better"] is higher


def test_unknown_direction_is_asked(db):
    with pytest.raises(OntologyError, match="higher_is_better"):
        base(db, metric="우리점수")
    assert count(db) == (0, 0)


@pytest.mark.parametrize("change,why", [
    ({"seeds": None}, "시드 번호"), ({"seeds": list(range(100, 110))}, "2개보다"), ({"n_train": 60}, "행 수"), ({"split": "fixed"}, "나눈 방식"),
])
def test_no_interval_without_fair_pairs(db, change, why):
    """짝이 맞지 않으면 구간을 지어내지 않고, 가설도 판단하지 않는다."""
    base(db)
    hyp, _ = add_hypothesis(db, "오른다", "improve")
    done = base(db, **{**dict(config={"lr": 1}, scores=scores(0.95, 2), parent="exp-001", hypothesis=hyp), **change})
    r = query.rows(db)[1]
    assert "ci" not in r.result and r.result["outcome"] == "unclear" and r.verdict == "inconclusive"
    assert why in r.result["why_no_ci"] and any(why in w for w in done["warnings"])


def test_pairs_by_seed_not_by_order(db):
    a = {"status": "completed", "metric": "auc", "split": "fixed", "seeds": [1, 2, 3], "scores": [0.1, 0.5, 0.9], "mean": 0.5}
    b = {**a, "seeds": [3, 1, 2], "scores": [0.8, 0.0, 0.4], "mean": 0.4}
    c = contrast(a, b)
    assert c.diff == pytest.approx(0.1) and c.ci == pytest.approx((0.1, 0.1))


def test_failures_and_nan(db):
    base(db, scores=None, error="OutOfMemoryError: 12GB")
    base(db, scores=[0.8, float("nan")], seeds=[4, 7], config={"lr": 9})
    base(db, config={"lr": 2}, parent="exp-001")
    a, b, c = query.rows(db)
    assert a.result["outcome"] == b.result["outcome"] == "failed" and "7번 시드" in b.result["error"]
    assert c.result["outcome"] == "baseline" and "실패해서" in c.text


@pytest.mark.parametrize("bad", [
    {"parent": "exp-099"}, {"hypothesis": "hyp-9"}, {"proposal": "prop-1"}, {"scores": []}, {"scores": ["a"]}, {"seeds": [1]}, {"seeds": [1] * 10},
    {"scores": None}, {"error": "x"}, {"margin": -1}, {"margin": float("nan")}, {"split": "kfold"}, {"n_train": 0}, {"config": "lr=1"}, {"dataset": " "},
    {"structure": [{"name": "x"}]}, {"structure": [{"type": "x", "units": 3}]}, {"parent": "exp-001", "dataset": "e"},
    {"parent": "exp-001", "metric": "f1"}, {"parent": "exp-001", "higher_is_better": False}, {"other_metrics": {"f1": float("inf")}},
])
def test_bad_input_leaves_nothing(db, bad):
    base(db)
    before = count(db)
    with pytest.raises((OntologyError, ValueError)):
        base(db, **{"config": {"lr": 5}, **bad})
    assert count(db) == before


def test_duplicate_and_many_changes(db):
    first = base(db, config={"lr": 0.1, "opt": {"name": "adam", "wd": 0}})
    again = base(db, config={"lr": 0.1, "opt": {"name": "adam", "wd": 0}})
    assert again["duplicate"] and again["id"] == first["id"] and len(query.rows(db)) == 1
    done = base(db, config={"lr": 0.2, "opt": {"name": "sgd"}}, scores=scores(0.8, 3), parent="exp-001")
    assert [c["param"] for c in query.rows(db)[1].changes] == ["lr", "opt.name", "opt.wd"]
    assert any("3개를 한꺼번에" in w for w in done["warnings"])


def test_flatten_makes_plain_values():
    got = flatten({"a": np.float64(0.5), "b": float("nan"), "c": [np.int64(1)], "d": max, "e": {}, "f": Path("x")})
    assert got == {"a": 0.5, "b": "nan", "c": [1], "d": "max", "e": None, "f": "x"}
    json.dumps(got, allow_nan=False)


def test_lessons_proposals_and_gaps(db):
    base(db)
    hyp, new = add_hypothesis(db, "오른다", "improve")
    assert new and add_hypothesis(db, "오른다", "improve") == (hyp, False)
    base(db, config={"lr": 1}, scores=scores(0.9, 2), parent="exp-001", hypothesis=hyp)
    assert "결론이 없는 가설: hyp-1" in query.overview(db)
    first, _ = add_lesson(db, "올랐다", ["exp-002"], hyp)
    human, _ = add_lesson(db, "아직 못 믿겠다", ["exp-002"], hyp, provenance="human", author="사용자")
    prop = add_proposal(db, "더 높여 본다", "계속 올랐다", ["exp-002"], first)
    base(db, config={"lr": 2}, scores=scores(0.9, 3), parent="exp-002", hypothesis=hyp, proposal=prop)
    text = query.overview(db)
    assert "exp-003을(를) 보지 않고" in text.replace("이(가) 새 실험 ", "") and "아직 못 믿겠다" in text and prop not in text
    second, old = add_lesson(db, "계속 오르지는 않는다", ["exp-002", "exp-003"], hyp)
    assert old == first and {n.id for n in db.nodes("lesson")} == {human, second}
    with pytest.raises(OntologyError):
        add_lesson(db, "근거 없음", [])


def test_remove_only_when_nothing_depends(db):
    base(db)
    base(db, config={"lr": 1, "wd": 1}, scores=scores(0.9, 2), parent="exp-001")
    lesson, _ = add_lesson(db, "올랐다", ["exp-002"])
    for node in ("exp-001", "exp-002", "r-exp-002", "exp-050"):
        with pytest.raises(OntologyError):
            remove(db, node)
    remove(db, lesson)
    remove(db, "exp-002")
    remove(db, "exp-001")
    assert count(db) == (0, 0) and db.db.execute("PRAGMA foreign_key_check").fetchall() == []


def test_search_conditions(db):
    base(db, config={"model": "rf", "depth": 3, "scale": True}, train_scores=[0.99] * 10)
    base(db, config={"model": "rf", "depth": 5, "scale": True}, scores=scores(0.9, 2), parent="exp-001", train_scores=[0.92] * 10)
    base(db, dataset="e", metric="rmse", config={"model": "linear", "scale": False}, scores=scores(0.3, 3))

    def ids(**kw):
        return [ln.split()[0] for ln in query.search(db, **kw).splitlines()[1:]]

    assert ids(uses={"model": "rf"}) == ["exp-002", "exp-001"]          # 바꾼 설정이 아니라 쓰고 있는 설정
    assert ids(uses={"scale": True}) == ["exp-002", "exp-001"] and ids(uses={"scale": "끔"}) == ["exp-003"]
    assert ids(dataset="d", min_score=0.85) == ["exp-002"]              # 기준값
    assert ids(changed="depth") == ["exp-002"] and ids(sort="overfit")[0] == "exp-001"
    assert ids(text="LINEAR") == ["exp-003"]
    for bad in ({"dataset": "x"}, {"changed": "x"}, {"uses": {"x": 1}}, {"min_score": 0.5}, {"hypothesis": "hyp-1"}):
        with pytest.raises(OntologyError):
            query.search(db, **bad)


def test_run_records_success_failure_and_not_interrupt(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("MLGRAPH_PROJECT", str(tmp_path))
    with mlgraph.run(dataset="d", metric="auc", config={"a": 1}, n_train=80, n_test=20) as run:
        for s in range(3):
            run.score(s, 0.8 + s / 100, train=0.9)
    assert run.id == "exp-001" and "MLGraph exp-001" in capsys.readouterr().out
    with pytest.raises(RuntimeError, match="터짐"):
        with mlgraph.run(dataset="d", metric="auc", config={"a": 2}, parent="exp-001") as run:
            run.score(0, 0.8)
            raise RuntimeError("터짐")
    assert run.id == "exp-002"
    with pytest.raises(KeyboardInterrupt):
        with mlgraph.run(dataset="d", metric="auc", config={"a": 3}):
            raise KeyboardInterrupt
    with open_store(tmp_path) as s:
        rows = query.rows(s)
    assert len(rows) == 2 and "점수 1개를 얻은 뒤" in rows[1].result["error"] and rows[0].node.data["code"]["python"]


def test_rejected_scores_are_not_lost(tmp_path):
    with pytest.raises(OntologyError) as caught:
        mlgraph.log(project=tmp_path, dataset="d", metric="모름", config={"a": 1}, scores=[0.123], quiet=True)
    saved = list((tmp_path / ".mlgraph" / "unsaved").glob("*.json"))
    assert json.loads(saved[0].read_text(encoding="utf-8"))["scores"] == [0.123] and str(saved[0]) in caught.value.__notes__[0]


def test_unreadable_model_does_not_lose_scores(tmp_path):
    with pytest.warns(UserWarning, match="구조를 읽지 못해"):
        assert mlgraph.log(project=tmp_path, dataset="d", metric="auc", config={}, scores=[0.5], model=object(), quiet=True) == "exp-001"


def test_find_project(tmp_path, monkeypatch):
    monkeypatch.delenv("MLGRAPH_PROJECT", raising=False)
    (tmp_path / ".git").mkdir()
    deep = tmp_path / "a" / "b"
    deep.mkdir(parents=True)
    assert find_project(deep) == tmp_path.resolve()
    (tmp_path / "a" / ".mlgraph").mkdir()
    assert find_project(deep) == (tmp_path / "a").resolve()


# 여러 실험 합치기 ------------------------------------------------------------


def three(db, **kw):
    """0.80, 0.90, 0.85. 가장 좋은 것은 두 번째다."""
    for i, level in enumerate((0.80, 0.90, 0.85)):
        base(db, config={"model": "abc"[i]}, scores=scores(level, i), **{**({"parent": "exp-001"} if i else {}), **kw})


def test_combined_experiment_is_judged_against_the_best_part(db):
    three(db)
    hyp, _ = add_hypothesis(db, "합치면 가장 좋은 하나보다 낫다", "improve")
    done = base(db, config={"model": "vote"}, scores=scores(0.87, 9), combines=["exp-001", "exp-002", "exp-003"], hypothesis=hyp)
    r = query.rows(db)[-1]
    assert r.parents == ["exp-002", "exp-003", "exp-001"] and r.parent == "exp-002" == db.one("exp-004", "compared_to")
    assert r.result["outcome"] == "worsened" and r.verdict == "refutes"
    assert [(c["id"], c["outcome"]) for c in r.result["combined"]] == [("exp-002", "worsened"), ("exp-003", "improved"), ("exp-001", "improved")]
    assert r.result["combined"][0]["diff"] == r.result["diff"] and r.result["combined"][0]["ci"] == r.result["ci"]
    assert r.changes == [{"param": "combines", "before": None, "after": r.parents}]
    assert "합친 실험 중 가장 좋은 exp-002보다 -0.0" in done["text"] and "exp-003보다 +0.0" in done["text"] and not done["warnings"]
    seen = query.experiment(db, "exp-004")
    assert "합친 실험: exp-002, exp-003, exp-001" in seen and seen.count("95% 구간") == 4
    assert all("이어진 실험: " in (t := query.experiment(db, p)) and "exp-004" in t for p in r.parents)
    assert query.search(db, changed="combines").splitlines()[1].startswith("exp-004 [d] 합치기: exp-002 + exp-003 + exp-001")


def test_combining_scores_where_lower_is_better(db):
    three(db, metric="rmse")
    base(db, metric="rmse", config={"model": "mean"}, scores=scores(0.75, 9), combines=["exp-002", "exp-001"])
    r = query.rows(db)[-1]
    assert r.parent == "exp-001" and r.result["diff"] < 0 and r.result["outcome"] == "improved"


def test_failed_part_is_left_out_of_the_comparison(db):
    three(db)
    base(db, config={"model": "x"}, scores=None, seeds=None, error="메모리 부족", parent="exp-001")
    done = base(db, config={"model": "vote"}, scores=scores(0.95, 9), combines=["exp-004", "exp-001"])
    r = query.rows(db)[-1]
    assert r.parents == ["exp-001", "exp-004"] and r.result["outcome"] == "improved"
    assert "exp-004 비교할 점수 없음" in done["text"] and any("exp-004은(는) 실패한" in w for w in done["warnings"])
    base(db, config={"model": "y"}, scores=None, seeds=None, error="메모리 부족", parent="exp-001")
    base(db, config={"model": "z"}, scores=scores(0.9, 3), combines=["exp-004", "exp-006"])
    assert query.rows(db)[-1].result["outcome"] == "baseline"


def test_bad_combinations_leave_nothing_behind(db):
    three(db)
    base(db, dataset="other")
    base(db, config={"model": "a"}, metric="logloss")
    before = count(db)
    for ids, extra, why in (
        (["exp-001"], {}, "둘 이상"), (["exp-001", "exp-001"], {}, "둘 이상"), ("exp-001", {}, "둘 이상"), ([], {}, "둘 이상"),
        (["exp-001", "exp-002"], {"parent": "exp-001"}, "함께 쓸 수 없습니다"), (["exp-001", "exp-009"], {}, "exp-009"),
        (["exp-001", "exp-004"], {}, "다른 데이터"), (["exp-001", "exp-005"], {}, "지표가 다릅니다"),
    ):
        with pytest.raises(OntologyError, match=why):
            base(db, config={"model": "vote"}, combines=ids, **extra)
    assert count(db) == before


def test_same_combination_is_recorded_once_and_method_is_asked_for(db):
    three(db)
    first = base(db, config={"model": "a"}, scores=scores(0.9, 9), combines=["exp-001", "exp-002"])
    assert any("합친 방법" in w for w in first["warnings"])
    again = base(db, config={"model": "a"}, scores=scores(0.9, 9), combines=["exp-002", "exp-001"])
    other = base(db, config={"model": "a"}, scores=scores(0.9, 9), combines=["exp-002", "exp-003"])
    assert again["duplicate"] and again["id"] == first["id"] and not other["duplicate"]
    with pytest.raises(OntologyError, match=first["id"]):
        remove(db, "exp-001")
    remove(db, first["id"])


def test_run_records_a_combined_model_with_its_parts(tmp_path, monkeypatch):
    from sklearn.ensemble import VotingClassifier
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler
    from sklearn.svm import SVC

    monkeypatch.chdir(tmp_path)
    X = np.random.default_rng(0).normal(size=(40, 3))
    y = (X[:, 0] > 0).astype(int)
    model = VotingClassifier([("linear", make_pipeline(StandardScaler(), LogisticRegression())), ("svm", SVC())]).fit(X, y)
    for name in ("linear", "svm"):
        mlgraph.log(dataset="d", metric="acc", config={"model": name}, scores=scores(0.8), seeds=SEEDS, n_train=80, n_test=20, quiet=True)
    with mlgraph.run(dataset="d", metric="acc", config={"model": "vote"}, combines=["exp-001", "exp-002"], quiet=True) as r:
        for i, v in enumerate(scores(0.9, 4)):
            r.score(i, v)
        r.model(model)
    with open_store(tmp_path) as s:
        text = query.experiment(s, r.id)
    assert "합친 실험: exp-001, exp-002" in text
    for part in ("VotingClassifier", "StandardScaler", "LogisticRegression", "SVC"):
        assert part in text


# 해석 ------------------------------------------------------------------------


def test_one_current_interpretation_per_experiment(db):
    three(db)
    assert add_interpretation(db, "exp-002", "처음  해석", "처음 글") == ("int-1", None)
    add_interpretation(db, "exp-003", "다른 실험", "다른 글")
    assert add_interpretation(db, "exp-002", "새 해석", "새 글") == ("int-3", "int-1")
    r = query.rows(db)
    assert [x.reading and x.reading.title for x in r] == [None, "새 해석", "다른 실험"] and db.get("int-1").title == "처음 해석"
    assert "처음" not in query.experiment(db, "exp-002") and "이 실험을 근거로 든 글" not in query.experiment(db, "exp-002")
    assert "해석: 새 해석" in query.compare(db, "exp-002", "exp-001") and "조건에 맞는 실험이 없습니다" in query.search(db, text="처음 글")


def test_interpretations_do_not_count_as_conclusions(db):
    three(db)
    hyp, _ = add_hypothesis(db, "오른다", "improve")
    base(db, config={"model": "d"}, scores=scores(0.95, 7), parent="exp-002", hypothesis=hyp)
    add_interpretation(db, "exp-004", "한 줄", "글")
    seen = query.overview(db)
    assert "결론이 없는 가설: hyp-1" in seen and "(AI나 규칙의 해석)" not in seen and "해석이 없는 실험 3개" in seen
    assert add_lesson(db, "오른다", ["exp-004"], hyp) == ("les-1", None)
    with pytest.raises(OntologyError, match="결론 id"):
        add_proposal(db, "다음", "이유", ["exp-004"], lesson="int-1")


def test_failed_run_can_be_explained_and_bad_input_is_refused(db):
    base(db, scores=None, seeds=None, error="메모리 부족")
    before = count(db)
    for exp, a, b in (("exp-001", " ", "글"), ("exp-001", "한 줄", ""), ("exp-007", "한 줄", "글")):
        with pytest.raises(OntologyError):
            add_interpretation(db, exp, a, b)
    assert count(db) == before
    add_interpretation(db, "exp-001", "배치가 너무 큼", "배치 크기를 줄이면 다시 돌릴 수 있습니다.")
    assert "배치가 너무 큼" in query.search(db, outcome="failed")


def test_removing_an_experiment_removes_its_interpretations_only(db):
    three(db)
    for text in ("하나", "둘"):
        add_interpretation(db, "exp-003", text, "글")
    add_interpretation(db, "exp-002", "남는 글", "글")
    assert set(remove(db, "exp-003")) >= {"exp-003", "int-1", "int-2"}
    assert query.rows(db)[1].reading.title == "남는 글" and not db.db.execute("PRAGMA foreign_key_check").fetchall()
    remove(db, "int-3")
    assert query.rows(db)[1].reading is None


# 점수 없는 실험과 비교가 아닌 연결 ------------------------------------------


def test_experiment_without_a_score_is_not_a_failure(db):
    done = record_experiment(db, dataset="d", config={"what": "eda"}, finding="결측은 겨울에 몰려 있다\n자세한 글", other_metrics={"missing": 0.12})
    r = query.rows(db)[0]
    assert r.result["status"] == r.result["outcome"] == "unscored" and "mean" not in r.result and "metric" not in r.result
    assert r.node.title == "d: 결측은 겨울에 몰려 있다" and "결측은 겨울" in done["text"] and not done["warnings"]
    assert "다른 지표: missing 0.12" in query.experiment(db, "exp-001")
    assert record_experiment(db, dataset="d", config={"what": "eda"}, finding="결측은 겨울에 몰려 있다\n자세한 글")["duplicate"]
    assert not record_experiment(db, dataset="d", config={"what": "eda"}, finding="다른 결론")["duplicate"]
    assert "조건에 맞는 실험 2개" in query.search(db, outcome="unscored") and "없습니다" in query.search(db, outcome="failed")
    assert add_lesson(db, "겨울을 따로 본다", ["exp-001"])[0] == "les-1"
    seen = query.overview(db)
    assert "점수 없음 2" in seen and "평균 1위" not in seen and "해석이 없는" not in seen


def test_score_after_an_unscored_parent_is_not_compared(db):
    hyp, _ = add_hypothesis(db, "오른다", "improve")
    record_experiment(db, dataset="d", config={"lr": 1}, finding="메모", hypothesis=hyp)
    assert query.rows(db)[0].verdict == "inconclusive"
    done = base(db, parent="exp-001")
    r = query.rows(db)[-1]
    assert r.result["outcome"] == "baseline" and "diff" not in r.result and "exp-001에 점수가 없어" in done["text"] and "실패" not in done["text"]
    record_experiment(db, dataset="d", config={"lr": 2}, finding="차이만 적음", parent="exp-002")
    kid = query.rows(db)[-1].result
    assert kid["metric"] == "auc" and kid["margin"] == 0.01 and "diff" not in kid
    assert "점수가 없는 실험이 있어" in query.compare(db, "exp-003", "exp-002")
    mix = base(db, config={"lr": 3}, scores=scores(0.9, 3), combines=["exp-001", "exp-002"])
    assert query.rows(db)[-1].parent == "exp-002" and any("exp-001은(는) 점수가 없는" in w for w in mix["warnings"])


@pytest.mark.parametrize("bad", [
    {"finding": " "}, {"finding": "a", "scores": [1.0]}, {"finding": "a", "error": "b"}, {"finding": "a", "seeds": [1]}, {"finding": "a", "train_scores": [1.0]}, {},
    {"finding": "a", "links": {"likes": ["exp-001"]}}, {"finding": "a", "links": {"audits": ["exp-009"]}}, {"finding": "a", "links": {"audits": ["exp-002"]}},
])
def test_bad_unscored_input_leaves_nothing(db, bad):
    base(db)
    before = count(db)
    with pytest.raises(OntologyError):
        record_experiment(db, **{"dataset": "d", "metric": "auc", "config": {"x": 1}, **bad})
    assert count(db) == before


def test_links_do_not_touch_the_comparison(db):
    base(db)
    base(db, dataset="다른 데이터", metric="rmse", config={"m": 1})
    base(db, config={"lr": 1}, scores=scores(0.9), parent="exp-001", links={"motivated_by": ["exp-002"], "builds_on": "exp-001"})
    r = query.rows(db)[-1]
    assert r.parents == ["exp-001"] and r.result["outcome"] == "improved"
    assert r.links == [("builds_on", "exp-001", ""), ("motivated_by", "exp-002", "")]
    assert add_link(db, "exp-003", "borrows_from", "exp-002", "손실 함수") and not add_link(db, "exp-003", "borrows_from", "exp-002")
    assert "기법 차용 exp-002(손실 함수)" in query.experiment(db, "exp-003") and "이 실험을 가리키는 연결: 동기 exp-003; 기법 차용 exp-003" in query.experiment(db, "exp-002")
    assert "점수 비교가 아닌 연결: 이어받음 1, 동기 1, 기법 차용 1" in query.overview(db)
    for args, why in ((("exp-003", "compared_to", "exp-001"), "연결 종류"), (("exp-003", "audits", "exp-003"), "자기 자신"), (("exp-003", "audits", "hyp-1"), "기록에 없습니다")):
        with pytest.raises(OntologyError, match=why):
            add_link(db, *args)
    with pytest.raises(OntologyError, match="exp-003"):
        remove(db, "exp-002")
    for kind in ("motivated_by", "borrows_from"):
        remove_link(db, "exp-003", kind, "exp-002")
    assert "exp-002" in remove(db, "exp-002")
    with pytest.raises(OntologyError, match="연결이 없습니다"):
        remove_link(db, "exp-003", "audits", "exp-001")
    with pytest.raises(OntologyError, match="연결 종류"):
        remove_link(db, "exp-003", "compared_to", "exp-001")


def test_baseline_is_not_called_confirmed(db):
    """앞 실험 없이 저장한 실험은 나아졌다고 확인된 것이 아니다."""
    base(db, scores=[0.5], seeds=None)
    base(db, scores=[0.7], seeds=None, config={"lr": 1})
    base(db, scores=[0.9], seeds=None, config={"lr": 2}, parent="exp-001")
    assert "평균 1위 exp-003" in query.overview(db) and "확인된 것" not in query.overview(db)
    base(db, dataset="e", scores=scores(0.8))
    base(db, dataset="e", scores=scores(0.9), config={"lr": 3}, parent="exp-004")
    base(db, dataset="e", scores=[0.99], seeds=None, config={"lr": 4}, parent="exp-004")
    assert "나아졌다고 확인된 것 중 1위 exp-005" in query.overview(db)


def test_old_database_learns_the_new_links(tmp_path):
    """이전 판이 만든 파일도 그대로 열어 쓴다."""
    with open_store(tmp_path, create=True) as s:
        base(s)
        s.db.execute("DELETE FROM relation_rules WHERE rel IN ('builds_on', 'motivated_by', 'borrows_from', 'audits', 'refers_to')")
    with open_store(tmp_path) as s:
        record_experiment(s, dataset="d", config={}, finding="점검함", links={"audits": ["exp-001"]})
        assert s.out("exp-002", "audits") == ["exp-001"]


def test_run_records_a_finding(tmp_path):
    with mlgraph.run(project=tmp_path, dataset="d", config={"what": "eda"}, quiet=True) as r:
        r.finding("열 두 개가 같다")
        with pytest.raises(ValueError):
            r.score(0, 0.5)
    with pytest.raises(RuntimeError), mlgraph.run(project=tmp_path, dataset="d", metric="auc", config={}, quiet=True) as r:
        r.finding("절반만 봄")
        raise RuntimeError("멈춤")
    with pytest.raises(ValueError, match="run.finding"), mlgraph.run(project=tmp_path, dataset="d", metric="auc", config={}) as r:
        pass
    with open_store(tmp_path) as s:
        a, b = query.rows(s)
    assert a.result["finding"] == "열 두 개가 같다" and a.node.data["source"] == "code"
    assert b.result["status"] == "failed" and "절반만 봄" in b.result["error"]
