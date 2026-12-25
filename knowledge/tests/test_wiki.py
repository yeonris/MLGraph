from mlgraph_knowledge import wiki
from mlgraph_knowledge.llm import RuleProvider
from mlgraph_knowledge.schema import Edge, Node


def kinds(store, root, level="error"):
    return {(f["kind"], f["where"]) for f in wiki.lint(store, root) if f["level"] == level}


def edit(path, change):
    path.write_text(change(path.read_text(encoding="utf-8")), encoding="utf-8", newline="\n")


def test_fresh_wiki_is_clean_and_every_sentence_cites_an_experiment(layer, store):
    assert kinds(store, layer.wiki_path) == set()
    for page in wiki._pages(layer.wiki_path):
        for line in wiki.read_page(page)[1].splitlines():
            if line.startswith("- "):
                assert wiki._CITE.search(line), (page, line)


def test_update_touches_only_changed_pages(layer, store):
    root = layer.wiki_path
    log = (root / "log.md").read_text(encoding="utf-8")
    assert not any(wiki.update(store, RuleProvider(), root).values())
    assert (root / "log.md").read_text(encoding="utf-8") == log
    store.add_claim(Node("l-me", "lesson", "표준화를 기본으로 하자", "", "human", "나"), ["bc-02"], about="h-scale-linear")
    assert ("stale", "hypotheses/h-scale-linear.md") in kinds(store, root)
    report = wiki.update(store, RuleProvider(), root)
    assert report["updated"] == ["hypotheses/h-scale-linear.md"]
    page = (root / "hypotheses/h-scale-linear.md").read_text(encoding="utf-8")
    assert "(사람의 의견) 표준화를 기본으로 하자" in page and "(규칙 기반 해석)" in page


def test_lint_finds_planted_problems(layer, store):
    root = layer.wiki_path
    edit(root / "experiments/bc-02.md", lambda t: t.replace("판정: 지지함", "판정: 반박함"))
    edit(root / "hypotheses/h-reg-strong.md", lambda t: t + "\n- 근거 없는 문장이다.\n- 없는 실험 [bc-77](../experiments/bc-77.md)\n")
    (root / "settings/scale.md").unlink()
    (root / "experiments/zz-01.md").write_text("# 원본 없는 페이지\n", encoding="utf-8")
    found = kinds(store, root)
    assert {("contradicts_source", "experiments/bc-02.md"), ("edited", "experiments/bc-02.md"),
            ("uncited", "hypotheses/h-reg-strong.md"), ("broken_cite", "hypotheses/h-reg-strong.md"),
            ("missing_page", "settings/scale.md"), ("broken_link", "experiments/bc-02.md"),
            ("stale", "experiments/zz-01.md"), ("orphan", "experiments/zz-01.md")} <= found


def test_hand_edits_are_never_overwritten(layer, store):
    page = layer.wiki_path / "experiments/bc-02.md"
    edit(page, lambda t: t + "\n- 내가 덧붙인 메모\n")
    assert "experiments/bc-02.md" in wiki.update(store, RuleProvider(), layer.wiki_path)["kept_by_hand"]
    assert "내가 덧붙인 메모" in page.read_text(encoding="utf-8")


def add_test(store, exp_id, verdict):
    store.add_node(Node(exp_id, "experiment", "새 실험", "", "measured", "t", {"dataset": "diabetes", "config": {}}, "diabetes"))
    store.add_node(Node(f"r-{exp_id}", "result", "결과", "나빠짐.", "measured", "t",
                        {"status": "completed", "outcome": "worsened", "mean": 0.1}, "diabetes"))
    store.add_node(Node(f"c-{exp_id}", "change", "표준화: 끔 → 켬", "", "measured", "t", {"param": "scale", "after": True}))
    for e in ((exp_id, "produced", f"r-{exp_id}"), (exp_id, "applies", f"c-{exp_id}"), (exp_id, "compared_to", "db-01"),
              (exp_id, "tests", "h-scale-linear")):
        store.add_edge(Edge(*e, "measured", "t"))
    store.add_edge(Edge(f"r-{exp_id}", verdict, "h-scale-linear", "rule", "t"))


def test_lint_reports_contradicting_verdicts_and_outdated_lessons(layer, store):
    page = "hypotheses/h-scale-linear.md"
    assert ("contradiction", page) not in kinds(store, layer.wiki_path, "notice")
    add_test(store, "db-90", "refutes")
    assert ("contradiction", page) in kinds(store, layer.wiki_path, "notice")
    assert ("stale_lesson", page) in kinds(store, layer.wiki_path)
