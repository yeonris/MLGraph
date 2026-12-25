import json

import pytest

from mlgraph import shared
from mlgraph.cli import main
from mlgraph.connect import ConnectError, inspect, probe
from mlgraph.project import open_store
from mlgraph.record import record_experiment
from mlgraph_knowledge.store import OntologyError

from test_mlgraph_server import BASE, NEXT, talk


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


def test_private_project_keeps_its_knowledge(two, capsys):
    a, b = two
    assert main(["share", "off", "--project", str(a)]) == 0
    key = shared.save(b, **SCALE, evidence=["exp-001"])
    for call in (lambda: shared.save(a, **{**SCALE, "title": "다른 것"}, evidence=["exp-001"]), lambda: shared.check(a, key, True, ["exp-001"])):
        with pytest.raises(OntologyError, match="나누지 않도록"):
            call()
    assert [k["key"] for k in shared.find(outside=a)] == [key]


def test_projects_and_connection_check(tmp_path, capsys):
    folder = tmp_path / "새 프로젝트"
    folder.mkdir()
    at = ["--project", str(folder)]
    assert main(["init", "--name", "이탈", *at]) == 0 and main(["connect", "claude-code"]) == 0
    assert inspect("claude-code", folder)["state"] == "ready" and inspect("codex", folder)["state"] == "none"
    capsys.readouterr()
    assert main(["check", *at]) == 0 and main(["projects"]) == 0
    text = capsys.readouterr().out
    assert "Claude Code: 정상, 도구 17개" in text and "이탈 |" in text and "마지막 사용(UTC): 없음" in text  # 확인하려고 켠 것은 세지 않는다


def test_broken_connections_are_named(tmp_path):
    path = tmp_path / ".mcp.json"
    entry = {"command": "없는-python", "args": ["-m", "mlgraph", "serve", "--project", str(tmp_path)]}
    path.write_text(json.dumps({"mcpServers": {"mlgraph": entry}}), encoding="utf-8")
    assert "Python이 없음" in inspect("claude-code", tmp_path)["why"]
    entry["args"][4] = str(tmp_path / "other")
    path.write_text(json.dumps({"mcpServers": {"mlgraph": entry}}), encoding="utf-8")
    assert inspect("claude-code", tmp_path)["state"] == "none"
    path.write_text("{oops", encoding="utf-8")
    assert inspect("claude-code", tmp_path)["state"] == "broken"
    with pytest.raises(ConnectError, match="답하지 않음"):
        probe({"command": __import__("sys").executable, "args": ["-c", "pass"]}, timeout=15)


def test_overview_survives_a_broken_library(two, shared_home):
    (shared_home / "shared.db").write_text("깨진 파일" * 50, encoding="utf-8")
    out, *_ = talk(two[0], ("overview", {}), ("search_wiki", {}))
    assert not out[0][0] and "실험 2개" in out[0][1] and out[1][0] and "열지 못했습니다" in out[1][1]
