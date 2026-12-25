import pytest

from mlgraph import shared, wiki
from mlgraph_knowledge.store import OntologyError

from test_mlgraph_shared import SCALE, two  # noqa: F401

BODY = "## 언제 켜나\n규제가 있는 선형 모델은 표준화부터 한다 [K-1]. 점수가 0.1 올랐다. [K-1]\n\n> 신경망에서는 아직 확인하지 않았다.\n\n[[규제]]도 함께 본다 [K-1]."


def page(project, body=BODY, base=0, title="표준화", **kw):
    return wiki.write(project, title, "값의 크기를 맞추는 전처리", body, kw.pop("note", "처음 씀"), base, **kw)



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
