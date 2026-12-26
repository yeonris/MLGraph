"""화면 서버: 실제 기록을 읽는지, 화면에서 고른 것이 AI에게도 보이는지, 다른 사이트가 부를 수 없는지."""

import json
import threading
import urllib.error
import urllib.request

import pytest

from mlgraph import query, record, shared, ui, wiki
from mlgraph.project import open_store
from mlgraph_knowledge.store import OntologyError

A, B = [0.80, 0.81, 0.79, 0.80], [0.90, 0.92, 0.88, 0.91]


def exp(store, scores=None, **kw):
    kw = {"dataset": "d", "metric": "auc", "config": {}, "seeds": [0, 1, 2, 3] if scores else None, "split": "fixed"} | kw
    return record.record_experiment(store, scores=scores, **kw)["id"]


@pytest.fixture()
def project(tmp_path):
    folder = tmp_path / "집값"
    folder.mkdir()
    with open_store(folder, True) as s:
        h, _ = record.add_hypothesis(s, "표준화하면 오른다", "improve")
        a = exp(s, A, config={"scale": False})
        b = exp(s, B, config={"scale": True}, parent=a, hypothesis=h, margin=0.01)
        exp(s, error="OOM", config={"scale": True, "big": 1}, parent=b, metric=None)
        exp(s, [3.0, 3.1], dataset="다른 데이터", metric="rmse", seeds=[0, 1], n_train=80, n_test=20, split=None)
        record.add_interpretation(s, b, "잘 됨", "범위가 맞춰져서로 보입니다")
        record.add_proposal(s, "규제를 바꾼다", "아직 안 해 봄", [b])
    shared.register(folder)
    return folder


def test_board_shows_what_was_recorded(project, tmp_path):
    before = ui.stamp(ui.key(project), project)
    b = ui.board(None, project)
    assert ui.stamp(ui.key(project), project) == before == b["stamp"]  # 보기만 해서는 파일이 바뀌지 않는다
    e = {x["id"]: x for x in b["E"]}
    assert [d["n"] for d in b["DS"]] == ["d", "다른 데이터"] and b["cur"] == ui.key(project)
    assert e["exp-002"]["o"] == "improved" and e["exp-002"]["v"] == "supports" and e["exp-002"]["rd"]["t"] == "잘 됨"
    assert e["exp-002"]["ch"] == [{"k": "scale", "a": False, "b": True}] and e["exp-002"]["t"] == ""  # 자동 제목은 화면이 만든다
    assert e["exp-003"]["o"] == "failed" and e["exp-003"]["err"] == "OOM"
    assert e["exp-004"]["hi"] is False and b["tq"][2] == pytest.approx(3.182446)
    assert not any(n[0].startswith("int-") for n in b["N"])
    assert str(project) not in json.dumps({k: v for k, v in b.items() if k not in ("projects", "clients", "python")}, ensure_ascii=False)
    empty = ui.board(None, tmp_path)
    assert empty["cur"] == ui.key(project)  # 기록이 없는 폴더에서 열면 최근 프로젝트를 보여준다


def test_board_shows_unscored_experiments_and_links(tmp_path):
    with open_store(tmp_path, True) as s:
        record.record_experiment(s, dataset="d", config={}, finding="행 <절반>이 겹친다")
        exp(s, A, links={"motivated_by": ["exp-001"]})
    a, b = ui.board(None, tmp_path)["E"]
    assert a["o"] == "unscored" and a["fd"] == "행 <절반>이 겹친다" and a["m"] is None and a["met"] is None and a["err"] is None
    assert [list(x) for x in b["ln"]] == [["motivated_by", "exp-001", ""]]


def test_board_without_projects(tmp_path):
    b = ui.board(None, tmp_path)
    assert b["projects"] == [] and b["cur"] is None and b["E"] == []


def test_choices_reach_the_ai(project):
    with open_store(project) as s:
        assert "아직 하지 않은 제안 1개" in query.overview(s)
    ui.act(project, "choose", {"id": "prop-1", "value": "go", "note": "배치 32로"})
    ui.act(project, "propose", {"title": "둘을 합친다", "why": "", "ev": ["exp-001", "exp-002"], "ps": ["exp-001", "exp-002"]})
    ui.act(project, "opinion", {"h": "hyp-1", "stance": "disagree", "text": ""})
    with open_store(project) as s:
        text = query.overview(s)
    assert "실행하기로 고른 제안 2개" in text and "사용자의 말: 배치 32로" in text and "동의하지 않는다" in text
    ui.act(project, "choose", {"id": "prop-1", "value": "drop"})
    b = ui.board(None, project)
    assert {p["id"]: p["v"] for p in b["P"]} == {"prop-1": "drop", "prop-2": "go"} and b["P"][1]["ps"] == ["exp-001", "exp-002"]
    with open_store(project) as s:
        assert "사용자가 보류한 제안. 다시 권하지 않는다 1개" in query.overview(s)


def test_only_own_words_can_be_deleted(project):
    ui.act(project, "opinion", {"h": "hyp-1", "stance": "agree", "text": "맞다"})
    mine = next(x["id"] for x in ui.board(None, project)["L"] if x["human"])
    ui.act(project, "remove", {"id": mine})
    for other in ("prop-1", "exp-001", "int-1", "없음"):
        with pytest.raises(OntologyError, match="사용자가 남긴"):
            ui.act(project, "remove", {"id": other})
    key = shared.save(project, "insight", "AI가 쓴 것", "내용", "조건", ["exp-002"])
    with pytest.raises(OntologyError, match="사용자가 남긴"):
        ui.act(project, "drop_evidence", {"id": key})
    for bad in ({"value": "yes", "id": "prop-1"}, {"value": "go", "id": "prop-9"}):
        with pytest.raises(OntologyError):
            ui.act(project, "choose", bad)
    with pytest.raises(OntologyError, match="실험이 없는 가설"):
        ui.act(project, "opinion", {"h": "hyp-9", "stance": "agree"})
    with pytest.raises(OntologyError, match="모르는 동작"):
        ui.act(project, "drop_table", {})


def test_wiki_actions(project):
    ui.act(project, "evidence", {"kind": "insight", "title": "표준화", "body": "도움이 됨", "applies": "작은 데이터", "ev": ["exp-002"]})
    wiki.write(project, "전처리", "요약", "표준화가 도움이 됐다 [K-1].", "처음 씀")
    wiki.write(project, "전처리", "요약 2", "표준화가 크게 도움이 됐다 [K-1].", "고침", base=1)
    ui.act(project, "restore", {"id": ui.key("전처리"), "version": 1})
    w = ui.board(None, project)["wiki"]
    assert w["know"][0]["human"] and [v["s"] for v in w["docs"][0]["v"]] == ["요약", "요약 2", "요약"] and w["docs"][0]["v"][2]["me"]
    ui.act(project, "share", {"on": False})
    assert not ui.board(None, project)["projects"][0]["share"]
    with pytest.raises(OntologyError, match="나누지 않도록"):
        ui.act(project, "evidence", {"kind": "insight", "title": "둘", "body": "b", "applies": "c"})


def test_summary(project):
    with open_store(project) as s:
        with pytest.raises(OntologyError, match="이 데이터의 실험이 아닙니다"):
            record.add_summary(s, "d", {"helped": "exp-004가 좋다"})
        with pytest.raises(OntologyError, match="있는 것: d, 다른 데이터"):
            record.add_summary(s, "없음", {"helped": "x"})
        with pytest.raises(OntologyError, match="요약 내용"):
            record.add_summary(s, "d", {"helped": " "})
        assert "d의 요약이 없음" in query.overview(s)
        one, _ = record.add_summary(s, "d", {"helped": "표준화(exp-002)"})
        exp(s, B, config={"scale": True, "lr": 1}, parent="exp-002")
        assert "d의 요약에 exp-005이(가) 빠져 있음" in query.overview(s)
        two, old = record.add_summary(s, "d", {"helped": "표준화(exp-002)", "unknown": "lr"})
        text = query.overview(s)
        assert old == one and "아직 모르는 것: lr" in text and "빠져 있음" not in text and "결론 1개" not in text
    g = ui.board(None, project)["G"]
    assert g[ui.key("d")]["unknown"] == "lr" and g[ui.key("d")]["new"] == []


def test_tiny_losses_stay_apart(project):
    with open_store(project) as s:
        a = exp(s, [4.12e-7, 4.3e-7], dataset="tiny", metric="nll", seeds=[0, 1])
        done = record.record_experiment(s, dataset="tiny", metric="nll", config={"w": 1}, scores=[3.1e-7, 3.3e-7], seeds=[0, 1], split="fixed", parent=a)
    assert "3.2e-07" in done["text"]
    e = {x["id"]: x for x in ui.board(None, project)["E"]}
    assert e[done["id"]]["d"] == pytest.approx(-1.01e-7)


def test_server_answers_only_its_own_page(project):
    server = ui.make_server(project, 0)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{server.server_address[1]}"

    def call(path, body=None, **headers):
        req = urllib.request.Request(base + path, json.dumps(body).encode() if body is not None else None, {k.replace("_", "-"): v for k, v in headers.items()})
        try:
            with urllib.request.urlopen(req) as r:
                return r.status, r.read().decode(), r.headers
        except urllib.error.HTTPError as exc:
            return exc.code, exc.read().decode(), exc.headers

    try:
        code, html, head = call("/")
        token = html.split("const TOKEN = '")[1].split("'")[0]
        assert code == 200 and "{{" not in html and "script-src 'self' 'nonce-" in head["Content-Security-Policy"] and "unsafe-inline" not in head["Content-Security-Policy"].split("style-src")[0]
        assert call("/app.js")[0] == call("/style.css")[0] == 200
        assert call("/../project.py")[0] == call("/ui.py")[0] == 404
        me = {"X_MLGraph": token}
        assert json.loads(call("/api/board", **me)[1])["cur"] == ui.key(project)
        assert json.loads(call(f"/api/stamp?project={ui.key(project)}", **me)[1])["stamp"]
        want = {"project": ui.key(project), "do": "choose", "id": "prop-1", "value": "go"}
        assert call("/api/board")[0] == call("/api/do", want)[0] == 403  # 화면의 표가 없으면 읽지도 쓰지도 못한다
        assert call("/api/do", want, X_MLGraph="ㄱ".encode().decode("latin-1"))[0] == 403
        assert call("/", Host="evil.example")[0] == call("/api/board", Host="evil.example", **me)[0] == 403
        assert call("/api/do", want, **me)[0] == 200 and ui.board(None, project)["P"][0]["v"] == "go"
        code, text, _ = call("/api/do", {**want, "id": "prop-9"}, **me)
        assert code == 400 and "error" in json.loads(text)
        assert call("/api/do", {**want, "project": "x"}, **me)[0] == call("/api/do", [], **me)[0] == 400
        assert server.server_address[0] == "127.0.0.1"
    finally:
        server.shutdown()
        server.server_close()
