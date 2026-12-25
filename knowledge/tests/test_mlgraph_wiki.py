import pytest

from mlgraph import shared, wiki
from mlgraph.cli import main
from mlgraph_knowledge.store import OntologyError

from test_mlgraph_server import talk
from test_mlgraph_shared import SCALE, two  # noqa: F401

BODY = "## 언제 켜나\n규제가 있는 선형 모델은 표준화부터 한다 [K-1]. 점수가 0.1 올랐다. [K-1]\n\n> 신경망에서는 아직 확인하지 않았다.\n\n[[규제]]도 함께 본다 [K-1]."


def page(project, body=BODY, base=0, title="표준화", **kw):
    return wiki.write(project, title, "값의 크기를 맞추는 전처리", body, kw.pop("note", "처음 씀"), base, **kw)


def test_a_page_grows_across_projects_through_the_tools(two):
    a, b = two
    out, *_ = talk(a, ("save_wiki_evidence", {**SCALE, "evidence": ["exp-002"]}), ("search_wiki", {}),
                   ("write_wiki_page", {"title": "표준화", "summary": "값의 크기를 맞추는 전처리", "body": BODY, "note": "처음 씀"}))
    assert not any(e for e, _ in out), out
    assert "가까운 문서가 없습니다" in out[0][1] and "K-1 선형 모델은" in out[1][1] and "1판 저장" in out[2][1] and "[[규제]] 문서가 아직" in out[2][1]
    new = BODY + "\n\n열 크기가 이미 같으면 효과가 없었다 [K-1]."
    out, *_ = talk(b, ("overview", {}), ("search_wiki", {"text": "선형 모델의 표준화"}), ("search_wiki", {"text": "이미지 증강"}), ("read_wiki_page", {"title": "표준화"}),
                   ("check_wiki_evidence", {"id": "K-1", "result": "fails", "evidence": ["exp-002"], "note": "열 크기가 이미 같았음"}), ("read_wiki_page", {"title": "표준화"}),
                   ("write_wiki_page", {"title": "표준화", "summary": "값의 크기를 맞추는 전처리", "body": new, "note": "맞지 않은 조건을 더함", "base_version": 1}),
                   ("read_wiki_page", {"title": "표준화"}), ("read_wiki_page", {"title": "k-1"}))
    assert not any(e for e, _ in out), out
    t = [x for _, x in out]
    assert "Wiki 문서 1개" in t[0] and "값의 크기" in t[0] and "표준화 (1판" in t[1] and "맞는 문서가 없습니다" in t[2] and "그 밖의 문서" in t[2] and "학습 80행, 시험 20행" in t[8]
    assert "exp-001보다 +0.1" in t[8] and "근거 실험: exp-002" in t[3] and "나온 곳: 이탈 예측" in t[3] and "새로 생겼습니다" not in t[3]
    assert "표준화 문서에 이 결과를 반영" in t[4] and "K-1: 다른 프로젝트에서 확인한 결과가 새로 생겼습니다" in t[5] and "맞지 않은 곳: 가격 예측" in t[5]
    assert "새로 생겼습니다" not in t[7] and "2판" in t[7] and "맞지 않은 조건을 더함 (Claude Code, 가격 예측)" in t[7] and "처음 씀 (Claude Code, 이탈 예측)" in t[7]


@pytest.mark.parametrize("text, bad", [
    ("근거가 없다.", 1), ("올랐다 [K-1]. 내렸다.", 1), ("올랐다. [K-1] 내렸다. [K-2]", 0), ("- 0.5에서 0.97로 올랐다 [K-1]", 0), ("1. 깊이를 줄인다\n2. 비교한다 [K-1]", 1),
    ("## 제목\n> 확인 전이다.\n\n둘 다 맞다 [K-1][K-2].", 0), ("왜 그런가? 단위 때문이다 [K-1].", 1), ("[K-1]", 0),
    ("관련 문서: [[규제]], [[차원 축소]].", 0), ("관련 문서: [[규제]]가 더 좋다", 1), ("자세한 것은 [[규제]]에 있다.", 1), ("제안: 선형 모델부터 한다.", 1)])
def test_every_sentence_needs_a_source(text, bad):
    assert len(wiki.unsupported(text)) == bad


def test_what_a_page_refuses(two):
    a, b = two
    shared.save(a, **SCALE, evidence=["exp-001"])
    other = shared.save(a, **{**SCALE, "title": "다른 것"}, evidence=["exp-001"])
    for body, why in (("근거 없는 말이다.", "근거가 없는 문장"), ("맞다 [K-9].", "K-9: 지워진"), ("> 모두 확인 전", "하나도 없습니다"), ("맞다 [K-1]. " * 1000, "나눠")):
        with pytest.raises(OntologyError, match=why):
            page(a, body)
    with pytest.raises(OntologyError, match="쓸 수 없습니다"):
        page(a, title="a]b")
    with pytest.raises(OntologyError, match="아직 없습니다"):
        page(a, base=3)
    assert page(a, "하나 [K-1]. 둘 [K-2].") == 1
    with pytest.raises(OntologyError, match="지금 1판"):  # 읽지 않고 덮어쓰기
        page(b)
    with pytest.raises(OntologyError, match="K-2.*빠졌습니다"):
        page(b, base=1)
    assert page(b, base=1, dropped=[other], note="겹쳐서 뺌") == 2
    shared.set_sharing(b, False)
    with pytest.raises(OntologyError, match="나누지 않도록"):
        page(b, base=2)
    assert [(p["title"], p["version"]) for p in wiki.pages()] == [("표준화", 2)]


def test_titles_ignore_case_and_lint_follows_the_evidence(two):
    a, _ = two
    old = shared.save(a, **SCALE, evidence=["exp-001"])
    page(a, "맞다 [K-1]. [[pca]]와 다르다 [K-1].", title="Scaling")
    page(a, "맞다 [K-1].", title="PCA")
    assert page(a, "맞다 [K-1].", base=1, title="pca", note="다시 씀") == 2 and [p["title"] for p in wiki.pages()] == ["PCA", "Scaling"]
    assert wiki.lint() == [] and wiki.read("PCA")["back"] == ["Scaling"]
    new = shared.save(a, **{**SCALE, "applies": "더 좁은 조건"}, evidence=["exp-001"], replaces=old)
    assert [(t["page"], t["kind"], t["key"]) for t in wiki.lint()] == [("PCA", "gone", old), ("Scaling", "gone", old), (None, "unfiled", new)]
    assert page(a, f"맞다 [{new}].", base=2, title="PCA", note="새 근거로 바꿈") == 3  # 바뀐 근거는 dropped가 없어도 뺄 수 있다


def test_unclear_results_and_what_is_left_to_check(two):
    a, b = two
    for n in range(2):
        shared.save(a, **{**SCALE, "title": f"근거 {n}"}, evidence=["exp-001"])
    out, *_ = talk(b, ("search_wiki", {}), ("check_wiki_evidence", {"id": "K-1", "result": "unclear", "evidence": ["exp-002"], "note": "구간이 넓음"}), ("search_wiki", {}), ("read_wiki_page", {"title": "K-1"}))
    assert not any(e for e, _ in out), out
    assert "다른 프로젝트의 근거 2개" in out[0][1] and "다른 프로젝트의 근거 1개" in out[2][1] and "(판단 불가)" in out[1][1]
    assert "시험했지만 판단 불가: 가격 예측" in out[3][1] and "맞지 않은 곳" not in out[3][1] and shared.card("K-1")["checks"][0]["holds"] is None
    with pytest.raises(OntologyError, match="여기서 바꿀 수 없습니다"):
        shared.save(b, **{**SCALE, "title": "바꿈"}, evidence=["exp-001"], replaces="K-1")


def test_history_restore_and_export(two, tmp_path, capsys):
    a, _ = two
    shared.save(a, **SCALE, evidence=["exp-001"])
    page(a)
    page(a, "다르게 썼다 [K-1].", base=1, note="줄임")
    page(a, "맞다 [K-1].", title="규제")
    assert main(["wiki", "--restore", "표준화", "--version", "1"]) == 0 and main(["wiki", "--restore", "표준화"]) == 2
    got = wiki.read("표준화")
    assert got["body"] == BODY and [(h["version"], h["note"]) for h in got["history"]] == [(3, "1판으로 되돌림"), (2, "줄임"), (1, "처음 씀")]
    assert "다르게 썼다" in wiki.render(wiki.read("표준화", 2)) and wiki.lint() == []
    out = tmp_path / "wiki"
    assert main(["wiki", "--export", str(out)]) == 0 and main(["wiki", "--export", str(out)]) == 0
    text = (out / "표준화.md").read_text(encoding="utf-8")
    assert "[규제](규제.md)도" in text and "[K-1](evidence.md#K-1)" in text and 'id="K-1"' in (out / "evidence.md").read_text(encoding="utf-8")
    assert "- [규제](규제.md): " in (out / "index.md").read_text(encoding="utf-8") and "표준화 3판: 1판으로 되돌림" in (out / "log.md").read_text(encoding="utf-8")
    (tmp_path / "busy").mkdir()
    (tmp_path / "busy" / "a.txt").write_text("x")
    assert main(["wiki", "--export", str(tmp_path / "busy")]) == 2
    capsys.readouterr()
    assert main(["wiki", "--remove", "규제"]) == 0 and main(["wiki", "--remove", "K-1"]) == 0 and main(["wiki"]) == 0
    text = capsys.readouterr().out
    assert "표준화 (3판)" in text and "[[규제]] 문서가 아직" in text and "K-1: 지워진" in text
