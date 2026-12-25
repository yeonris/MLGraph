import pytest

from mlgraph_knowledge import cli, compare
from mlgraph_knowledge.bundle import Bundle, Item
from mlgraph_knowledge.llm import ReplayProvider
from mlgraph_knowledge.layer import LAYERS, KnowledgeLayer
from mlgraph_knowledge.ontology_query import parse
from mlgraph_knowledge.textindex import TextIndex, tokens


def test_korean_particles_do_not_block_matching():
    assert tokens("표준화를") == tokens("표준화가") == ["표준", "준화"]
    index = TextIndex()
    index.add_all([("a", "표준화하면 점수가 오른다"), ("b", "최대 깊이를 3으로 제한")])
    assert [i for i, _ in index.search("깊이 제한이 도움이 됐나", 5)] == ["b"]
    assert index.search("데이터 증강을 해 본 적이 있나", 5) == []


def test_question_words_become_filters():
    f = parse("당뇨 데이터에서 트리 모델 깊이를 줄이면 나아졌나?")
    assert (f.datasets, f.params) == (["diabetes"], ["max_depth"])
    assert parse("다음에 무엇을 해볼까?").proposals
    assert parse("점수 상위 3개는?").top == 3
    # 설정을 물을 때 '나아졌나'는 조건이 아니지만, 설정이 없으면 조건이다
    assert f.outcomes == [] and parse("나빠진 실험만 모아줘").outcomes == ["worsened"]
    assert parse("bc-05 결과가 궁금해").ids == ["bc-05"]
    assert not parse("이 프로젝트의 라이선스는?") and not parse("유방암 데이터는 어때?")


def test_each_layer_finds_the_scaling_experiments(layer):
    for name in LAYERS:
        b = layer.retrieve(name, "표준화하면 선형 모델의 점수가 오르나?")
        assert {"bc-02", "db-02"} <= set(b.evidence), name
        assert b.size > 0


@pytest.mark.parametrize("only", LAYERS)
def test_layers_work_alone(layer, only):
    """다른 방식의 파일을 지워도 켜 둔 방식은 답한다."""
    if only != "ontology":
        layer.ontology_path.unlink()
    if only != "graphrag":
        layer.graph_path.unlink()
    solo = KnowledgeLayer(layer.root, (only,))
    out = solo.ask("표준화하면 선형 모델의 점수가 오르나?", write_answer=True)
    assert list(out) == [only] and "bc-02" in out[only]["evidence"]
    assert out[only]["answer"] and out[only]["answer_generator"] == "rule:v1"
    with pytest.raises(ValueError, match="꺼져"):
        solo.retrieve(next(n for n in LAYERS if n != only), "질문")


def test_results_are_tracked_per_layer(layer):
    layer.ask("표준화 효과는?")
    assert all(layer.history(n)[-1]["action"] == "ask" for n in LAYERS)
    assert {r["layer"] for r in layer.history("wiki")} == {"wiki"}


def test_refresh_skips_disabled_layers(layer):
    assert set(KnowledgeLayer(layer.root, ("ontology", "wiki")).refresh()) == {"wiki"}


def test_graph_reaches_experiments_that_text_alone_misses(layer):
    q = "입력 열의 단위가 서로 다르다는 가정"
    found = compare.methods(layer)
    assert {"bc-02", "db-02"} <= set(found["graphrag"](q).evidence)
    assert not {"bc-02", "db-02"} & set(found["text"](q).evidence)


def test_long_questions_are_not_filtered_out():
    """1차 평가에서 드러난 결함. 질문이 길어져도 낱말이 맞으면 찾아야 한다."""
    index = TextIndex()
    index.add_all([("a", "최대 깊이: 제한 없음 → 3"), ("b", "표준화 켬")])
    q = "예전에 팀에서 숲 모델 돌릴 때 최대 깊이 줄여서 외우는 문제 잡아 보려던 기록 어디쯤 남아 있는지 궁금한데"
    assert [i for i, _ in index.search(q, 5)] == ["a"]


def test_llm_choices_drive_each_layer(layer):
    q = "숲 모델 말고 정규화 쪽 얘기"
    filters = {**{k: [] for k in ("ids", "models", "datasets", "outcomes", "verdicts", "assumptions")}, "params": ["scale"],
               "failures": False, "proposals": False, "sort": "", "top": 0}
    saved = {"generator": "저장된 LLM", "choices": [
        {"question": q, "paths": ["settings/scale.md", "없는/페이지.md"], "filters": filters, "keywords": "표준화"}]}
    k = KnowledgeLayer(layer.root, provider=ReplayProvider(saved))
    for name in LAYERS:
        assert {"bc-02", "db-02"} <= set(k.retrieve(name, q).evidence), name


def test_scoring():
    assert compare.score(["a", "b", "x"], ["a", "c"], ["b"]) == {"recall": 0.5, "precision": 0.5, "abstained": None}
    assert compare.score([], [], [])["abstained"] == 1.0
    assert compare.score(["a"], [], [])["abstained"] == 0.0
    assert compare.score([], ["a"], [])["recall"] == 0.0
    b = Bundle("m", "q", [Item("12345", ("a",), "a"), Item("12345", ("b",), "b")], overhead=2)
    assert (b.size, b.cap(8).evidence, b.cap(7).evidence) == (14, ["a"], [])


def test_question_files_are_well_formed():
    from mlgraph_knowledge.experiments import SPECS
    ids = {s.id for s in SPECS}
    for name, count in (("dev", 10), ("round1", 16), ("round2", 20)):
        qs = compare.load_questions(name)["questions"]
        assert len(qs) == count == len({q["id"] for q in qs})
        for q in qs:
            assert set(q["required"]) | set(q["acceptable"]) <= ids and not set(q["required"]) & set(q["acceptable"])


def test_cli_note_requires_real_evidence(layer, capsys):
    root = ["--root", str(layer.root)]
    assert cli.main([*root, "note", "감으로는 좋다", "--evidence", "zz-99"]) == 2
    assert cli.main([*root, "note", "표준화는 기본으로 두자", "--evidence", "bc-02", "--about", "h-scale-linear"]) == 0
    assert cli.main([*root, "lint"]) == 1  # 위키가 새 의견보다 낡았다
    assert cli.main([*root, "refresh"]) == 0
    assert cli.main([*root, "lint"]) == 0
    assert cli.main([*root, "all", "--reuse-records"]) == 2  # 사람의 의견을 지우지 않는다
    assert "사람이 남긴 의견" in capsys.readouterr().err
