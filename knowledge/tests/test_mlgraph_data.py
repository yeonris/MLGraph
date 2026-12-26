"""발견과 피처: 저장 규칙, 효과 계산, 예전 기록을 바꾸는 일, AI 도구와 화면까지."""

import json
import sqlite3
from contextlib import closing

import numpy as np
import pytest

import mlgraph
from mlgraph import data, query, record, ui
from mlgraph.charts import check_chart, numbers
from mlgraph.cli import main
from mlgraph.project import open_store
from mlgraph_knowledge import store as store_module
from mlgraph_knowledge.schema import Edge, Node
from mlgraph_knowledge.store import OntologyError, OntologyStore

from test_mlgraph_server import talk

UP, DOWN, SAME = [0.90, 0.92, 0.88, 0.91], [0.70, 0.71, 0.69, 0.70], [0.80, 0.81, 0.79, 0.80]
BAR = {"type": "bar", "caption": "행 수", "x": ["a", "b"], "series": [{"y": [3, 5]}]}


@pytest.fixture
def db():
    with OntologyStore() as s:
        yield s


def exp(s, scores=SAME, parent="exp-001", **kw):
    first = not s.nodes("experiment")
    config = {"n": len(s.nodes("experiment"))}
    return record.record_experiment(s, **{**dict(dataset="d", metric="auc", config=config, scores=scores, seeds=[0, 1, 2, 3], split="fixed", margin=0.01,
                                                 parent=None if first else parent), **kw})


def find(s, title="치우침이 큼", **kw):
    return data.add_finding(s, **{**dict(dataset="d", title=title, detail="치우침 5.4", columns=["area"], rows="train", n_rows=80), **kw})[0]


def feat(s, title="로그", **kw):
    return data.add_feature(s, **{**dict(dataset="d", title=title, how="log(1+x)", findings=["find-1"]), **kw})[0]


def one(s, i):
    return next(x for x in data.features(s) if x.node.id == i)


# 저장 -----------------------------------------------------------------------


def test_finding_rules(db):
    assert find(db, chart=BAR) == "find-1" and data.add_finding(db, "d", "치우침이 큼", "치우침 5.4", ["area"], "train", 80, BAR) == ("find-1", False)
    for bad, why in (({"title": " "}, "모두 필요"), ({"columns": []}, "본 열"), ({"rows": "일부"}, "rows는 train"), ({"detail": "다른 말"}, "replaces='find-1'"),
                     ({"title": "다른 것", "experiment": "exp-009"}, "기록에 없습니다"), ({"title": "다른 것", "n_rows": 0}, "1 이상"), ({"title": "x", "dataset": "D"}, "'d'로 적어")):
        with pytest.raises(OntologyError, match=why):
            find(db, **bad)
    assert len(db.nodes("finding")) == 1


def test_feature_needs_a_reason(db):
    find(db)
    find(db, "다른 데이터의 것", dataset="e")
    with pytest.raises(OntologyError, match="까닭"):
        feat(db, findings=[])
    with pytest.raises(OntologyError, match="다른 데이터"):
        feat(db, findings=["find-2"])
    with pytest.raises(OntologyError, match="기록에 없습니다"):
        feat(db, findings=["find-9"])
    assert feat(db) == "feat-1" and feat(db, "풍속의 세제곱", findings=[], why="발전량은 풍속의 세제곱에 비례") == "feat-2"
    with pytest.raises(OntologyError, match="다른 방법"):
        feat(db, how="sqrt(x)")
    third = find(db, "0이 많음")
    assert feat(db, findings=[third]) == "feat-1" and one(db, "feat-1").findings == ["find-1", third]  # 여러 발견이 피처 하나로 모인다


def test_rewritten_finding_keeps_its_features(db):
    find(db)
    feat(db)
    new = find(db, "치우침이 매우 큼", replaces="find-1")
    assert [n.id for n in db.nodes("finding")] == [new] and one(db, "feat-1").findings == [new]
    assert feat(db, "제곱근", how="sqrt", findings=["find-1"]) and one(db, "feat-2").findings == [new]
    with pytest.raises(OntologyError, match="이미 find-2"):
        find(db, "또", replaces="find-1")
    assert "find-2(으)로 고쳐 썼습니다" in data.search(db, id="find-1")


def test_database_keeps_the_shape(db):
    find(db)
    feat(db)
    exp(db)
    for edge in (Edge("find-1", "adds", "feat-1", "llm", "t"), Edge("feat-1", "adds", "exp-001", "llm", "t"), Edge("exp-001", "derived_from", "find-1", "llm", "t")):
        with pytest.raises(OntologyError, match="스키마에 없는"):
            db.add_edge(edge)
    with pytest.raises(OntologyError):  # 데이터에서 본 것도 측정된 사실로 둔갑시키지 않는다
        db.add_node(Node("find-9", "finding", "t", "", "measured", "t"))
    with pytest.raises(OntologyError):  # 결론의 근거는 여전히 실험뿐이다
        db.add_claim(Node("les-9", "lesson", "t", "", "llm", "t"), ["find-1"])


# 효과 -----------------------------------------------------------------------


@pytest.mark.parametrize("scores, rel, want", [(UP, "adds", "helped"), (DOWN, "adds", "hurt"), (SAME, "adds", "same"), (DOWN, "removes", "helped"), (UP, "removes", "hurt")])
def test_effect_comes_from_experiments(db, scores, rel, want):
    find(db)
    feat(db)
    assert one(db, "feat-1").effect == "new"
    exp(db)
    done = exp(db, scores, **{rel: ["feat-1"]})
    assert not any("피처" in w for w in done["warnings"]) and one(db, "feat-1").effect == want
    assert ("넣은 피처" if rel == "adds" else "뺀 피처") + ": feat-1 로그" in query.experiment(db, "exp-002")


def test_effect_is_not_guessed(db):
    find(db)
    feat(db)
    feat(db, "제곱", how="x^2")
    exp(db)
    assert any("어느 쪽의 효과인지" in w for w in exp(db, UP, adds=["feat-1", "feat-2"])["warnings"])
    assert {x.effect for x in data.features(db)} == {"unclear"}  # 함께 넣으면 올라도 알 수 없다
    exp(db, UP, adds=["feat-1"], config={"n": 9, "lr": 1})
    assert one(db, "feat-1").effect == "unclear"  # 다른 설정도 함께 바꿨다
    exp(db, UP, adds=["feat-1"], config={"n": 0, "size": 2, "kind": "pca"})  # 피처와 함께 생긴 설정뿐이다
    assert one(db, "feat-1").effect == "helped" and one(db, "feat-2").effect == "unclear"
    exp(db, DOWN, adds="feat-1")
    assert one(db, "feat-1").effect == "mixed"
    feat(db, "역수", how="1/x")
    exp(db, None, seeds=None, error="OOM", adds=["feat-3"])
    assert one(db, "feat-3").effect == "new"
    assert any("앞 실험(parent)이 없어" in w for w in exp(db, UP, parent=None, adds=["feat-3"])["warnings"])


def test_linking_past_experiments(db):
    find(db)
    feat(db)
    find(db, "e의 것", dataset="e")
    feat(db, "e 피처", dataset="e", findings=["find-2"])
    exp(db)
    exp(db, UP)
    assert data.link_feature(db, "exp-002", "feat-1") and not data.link_feature(db, "exp-002", "feat-1")
    assert one(db, "feat-1").effect == "helped"
    for args, why in ((("exp-002", "feat-1", "removes"), "이미"), (("exp-002", "feat-2"), "다른 데이터"), (("exp-009", "feat-1"), "기록에 없습니다"), (("exp-002", "feat-1", "tests"), "kind는")):
        with pytest.raises(OntologyError, match=why):
            data.link_feature(db, *args)
    with pytest.raises(OntologyError, match="넣으면서 뺄 수는"):
        exp(db, adds=["feat-1"], removes=["feat-1"])
    again = exp(db, UP, config={"n": 1}, adds=["feat-1"])
    assert again["duplicate"] and "link_feature" not in again["warnings"][0]
    with pytest.raises(OntologyError, match="unlink exp-002 adds feat-1"):
        record.remove(db, "feat-1")
    with pytest.raises(OntologyError, match="feat-1"):
        record.remove(db, "find-1")
    record.remove_link(db, "exp-002", "adds", "feat-1")
    record.remove(db, "feat-1")
    record.remove(db, "find-1")
    assert [n.id for n in db.nodes("finding")] == ["find-2"]


# 차트 -----------------------------------------------------------------------


def test_charts_are_checked():
    ok = check_chart({"type": "hist", "caption": "행 수", "x": np.array([0.0, 1.0, 2.5]), "series": [{"name": "악성", "y": np.array([3, 4])}]})
    assert json.loads(json.dumps(ok)) == ok and "0.0~1.0=3" in numbers(ok)
    heat = check_chart({"type": "heatmap", "caption": "상관", "x": ["a", "b"], "y": ["c"], "values": [[0.123456789, None]], "counts": [[3, 0]]})
    assert heat["values"] == [[0.123457, None]] and "a=0.123457" in numbers(heat)
    assert check_chart({"type": "dots", "caption": "퍼짐", "x": ["a"], "series": [{"y": [10]}], "log": True})["log"]
    assert check_chart({"type": "scatter", "caption": "점", "series": [{"x": [1, 2], "y": [3, 4]}]})["series"][0]["y"] == [3, 4]
    assert check_chart({"type": "line", "caption": "달", "x": ["1월", "2월"], "series": [{"y": [1, float("nan")]}]})["series"][0]["y"] == [1, None]
    for bad, why in (({"type": "pie"}, "차트 종류"), ({"caption": ""}, "caption"), ({"x": ["a"]}, "1개여야"), ({"series": [{"y": [1, "2"]}]}, "숫자가 아닌"),
                     ({"series": [{"y": [1, 2]}, {"y": [1, 2]}]}, "서로 다른 name"), ({"color": "red"}, "모르는 항목: color|color"), ({"log": True}, "log는"),
                     ({"x": [str(i) for i in range(41)]}, "40개 이하"), ({"series": [{"y": [float("inf"), 1]}]}, "숫자가 아닌"),
                     ({"type": "scatter", "series": [{"x": range(601), "y": range(601)}]}, "600개 이하"), ({"type": "hist", "x": [1, 1, 2]}, "경계"),
                     ({"type": "heatmap", "y": ["c"], "values": [[1]]}, "x 2칸")):
        with pytest.raises(OntologyError, match=why):
            check_chart(BAR | bad)


# 예전 기록 --------------------------------------------------------------------


@pytest.fixture
def old(tmp_path):
    """발견과 피처가 없던 때의 파일."""
    path = tmp_path / ".mlgraph" / "ontology.db"
    path.parent.mkdir()
    ddl = store_module._DDL.replace(", 'finding', 'feature'", "")
    assert ddl != store_module._DDL
    with closing(sqlite3.connect(path)) as c:
        c.executescript(ddl + "PRAGMA user_version = 1;")
    with open_store(tmp_path) as s:
        h, _ = record.add_hypothesis(s, "오른다", "improve", assumptions=["행이 충분하다"])
        exp(s)
        exp(s, UP, hypothesis=h)
        record.add_lesson(s, "올랐다", ["exp-002"], h)
        record.choose(s, record.add_proposal(s, "더", "왜냐하면", ["exp-002"]), "go", "빨리")
    return tmp_path


def rows(folder):
    with closing(sqlite3.connect(folder)) as c:
        return [c.execute(f"SELECT rowid, * FROM {t} ORDER BY rowid").fetchall() for t in ("nodes", "edges", "choices")], c.execute("PRAGMA user_version").fetchone()[0]


def test_old_records_open_unchanged(old):
    path = old / ".mlgraph" / "ontology.db"
    before, text = path.read_bytes(), ui.board(None, old)
    with open_store(old) as s:
        assert "exp-002" in query.overview(s) and data.search(s).startswith("아직 발견과") and data.features(s) == []
    assert path.read_bytes() == before and text["F"] == text["T"] == []  # 보기만 해서는 바뀌지 않는다
    with open_store(old) as s:
        exp(s, DOWN)  # 실험을 더 기록해도 예전 형식 그대로라 예전 MLGraph로도 열린다
    assert rows(path)[1] == 1 and len(list(path.parent.glob("*.db"))) == 1


def test_first_finding_upgrades_the_file(old):
    path = old / ".mlgraph" / "ontology.db"
    before, _ = rows(path)
    with open_store(old) as s:
        text, mark = query.overview(s), s.revision()
        with pytest.raises(OntologyError, match="rows는"):  # 잘못된 부탁으로는 파일을 바꾸지 않는다
            find(s, rows="x")
        assert rows(path)[1] == 1
        s.upgrade()
        assert query.overview(s) == text and s.revision() == mark
    assert rows(path) == (before, 2) and rows(path.with_name("ontology-v1.db")) == (before, 1)
    with open_store(old) as s:
        find(s)
        feat(s)
        assert data.link_feature(s, "exp-002", "feat-1") and one(s, "feat-1").effect == "helped"
        with pytest.raises(OntologyError, match="근거 실험이 없는"):  # 옮긴 뒤에도 규칙이 살아 있다
            s.add_claim(Node("les-9", "lesson", "t", "", "llm", "t"), [])
        for sql in ("DELETE FROM nodes WHERE id = 'exp-002'", "UPDATE nodes SET title = 'x' WHERE id = 'exp-001'", "UPDATE edges SET rel = 'x'",
                    "INSERT INTO nodes(id, kind, title, provenance, generator, anchor, created_at) VALUES ('l', 'lesson', 't', 'human', 'g', 'hyp-1', '')"):
            with pytest.raises(sqlite3.IntegrityError):
                s.db.execute(sql)
        assert s.db.execute("PRAGMA foreign_keys").fetchone()[0] == 1
    assert len(list(path.parent.glob("*.db"))) == 2  # 사본은 한 번만 만든다


def test_failed_upgrade_changes_nothing(old, monkeypatch):
    path = old / ".mlgraph" / "ontology.db"
    before = rows(path)
    monkeypatch.setattr(store_module, "_NODES", store_module._NODES.replace("'lesson', ", ""))
    with open_store(old) as s:
        with pytest.raises(sqlite3.IntegrityError):
            find(s)
        assert s.db.execute("PRAGMA foreign_keys").fetchone()[0] == 1
    monkeypatch.undo()
    assert rows(path) == before
    with open_store(old) as s:
        assert find(s) == "find-1"


def test_newer_file_is_refused(tmp_path):
    with open_store(tmp_path, True) as s:
        s.db.execute("PRAGMA user_version = 3")
    with pytest.raises(OntologyError, match="업데이트"):
        open_store(tmp_path)


# 바깥 -----------------------------------------------------------------------


def test_from_analysis_code(tmp_path, capsys):
    f = mlgraph.finding("a가 크다", "평균 5", dataset="d", columns="a", rows="all", n_rows=np.int64(100), chart=BAR, project=tmp_path)
    x = mlgraph.feature("a 로그", "log(a)", dataset="d", findings=[f], project=tmp_path)
    for scale, scores in ((0, SAME), (1, UP)):
        with mlgraph.run(project=tmp_path, dataset="d", metric="auc", config={"log": scale}, split="fixed", parent="exp-001" if scale else None, adds=[x] if scale else None, quiet=True) as r:
            for seed, v in enumerate(scores):
                r.score(seed, v)
    with open_store(tmp_path) as s:
        assert one(s, x).effect == "helped" and s.edges("exp-002", "adds")[0].provenance == "measured"
        assert "학습 코드가 직접 기록" in data.search(s, id=f) and "실제보다 좋게" in data.search(s)
    assert main(["findings", "--project", str(tmp_path), "로그"]) == 0 and "feat-1 a 로그: 효과 있음" in capsys.readouterr().out
    assert main(["unlink", "exp-002", "adds", x, "--project", str(tmp_path)]) == 0 and main(["remove", x, "--project", str(tmp_path)]) == 0


def test_tools(tmp_path):
    base = dict(dataset="churn", metric="auc", config={"m": 1}, scores=SAME, seeds=[0, 1, 2, 3], split="fixed", margin=0.01)
    out, tools, words = talk(
        tmp_path,
        ("search_findings", {}),
        ("add_finding", dict(dataset="churn", title="a가 치우침", detail="치우침 4", columns=["a"], rows="train", n_rows=80, chart=BAR)),
        ("search_findings", {}),
        ("add_feature", dict(dataset="churn", title="a 로그", how="log(a)", findings=["find-1"], columns="10열 그대로")),
        ("record_experiment", base),
        ("record_experiment", base | dict(config={"m": 1, "log": True}, scores=UP, parent="exp-001", adds=["feat-1"])),
        ("search_findings", {"text": "로그", "effect": "helped"}),
        ("search_findings", {"id": "find-1"}),
        ("overview", {}),
        ("link_feature", dict(experiment="exp-002", feature="feat-1")),
        ("add_finding", dict(dataset="churn", title="b", detail="c", columns=["a"], rows="train", chart={"type": "pie"})),
        ("add_feature", dict(dataset="churn", title="b", how="c")),
    )
    text = [t for _, t in out]
    assert [bad for bad, _ in out] == [True] + [False] * 9 + [True] * 2
    assert "feat-1 a 로그: 효과 있음 (exp-002 개선" in text[6] and "a=3, b=5" in text[7] and "피처 1개: 효과 있음 1" in text[8]
    assert "이미 이어져" in text[9] and "차트 종류 'pie'" in text[10] and "까닭" in text[11]
    assert "add_finding" in words and len(tools.tools) == 25


def test_screen(tmp_path):
    with open_store(tmp_path, True) as s:
        find(s, "행 <반>이 겹침", chart=BAR)
        feat(s)
    ui.shared.register(tmp_path)
    b = ui.board(None, tmp_path)
    assert [d["n"] for d in b["DS"]] == ["d"] and b["F"][0]["c"]["series"][0]["y"] == [3, 5] and b["T"][0]["o"] == "new"  # 실험이 없어도 보인다
    ui.act(tmp_path, "choose", {"id": "feat-1", "value": "go", "note": "표준화한 뒤에"})
    with open_store(tmp_path) as s:
        assert "실험하기로 고른 피처 1개" in query.overview(s) and "표준화한 뒤에" in query.overview(s)
        exp(s)
        exp(s, UP, adds=["feat-1"])
        assert "고른 피처" not in query.overview(s)
    t = ui.board(None, tmp_path)["T"][0]
    assert t["ex"] == [{"id": "exp-002", "off": False, "alone": True}] and t["o"] == "helped" and t["v"] == "go"
