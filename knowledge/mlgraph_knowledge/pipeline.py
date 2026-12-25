"""기록 생성부터 비교까지 한 번에 돌린다."""

from __future__ import annotations

import json
import shutil
from collections import Counter
from pathlib import Path
from typing import Any, Callable

from . import compare, wiki
from .experiments import run_all
from .ingest import ingest
from .interpret import interpret
from .layer import LAYERS, KnowledgeLayer
from .llm import Provider, ReplayProvider, query_prompt
from .store import OntologyStore

PAIRS = (("ontology", "graphrag"), ("ontology", "wiki"), ("wiki", "graphrag"), ("graphrag", "text"), ("combined", "ontology"))


class WouldLoseWork(RuntimeError):
    """다시 만들면 사람이 남긴 내용이 사라지는 경우."""


def _check_human_work(layer: KnowledgeLayer) -> None:
    if layer.ontology_path.exists():
        with OntologyStore(layer.ontology_path) as store:
            notes = [n.id for n in store.nodes(current_only=False) if n.provenance == "human"]
        if notes:
            raise WouldLoseWork(f"사람이 남긴 의견이 있습니다: {', '.join(notes)}")
    edited = [p.name for p in wiki._pages(layer.wiki_path)
              if (m := wiki.read_page(p)) and m[0].get("content_hash") != wiki._digest(m[1])]
    if edited:
        raise WouldLoseWork(f"손으로 고친 위키 페이지가 있습니다: {', '.join(edited)}")


def run_pipeline(root: Path, provider: Provider, reuse: bool = False, force: bool = False, workers: int | None = None,
                 say: Callable[[str], None] = print) -> dict[str, Any]:
    layer = KnowledgeLayer(root, LAYERS, provider)
    if not force:
        _check_human_work(layer)
    records_path = layer.root / "records.json"
    if reuse and records_path.exists():
        records = json.loads(records_path.read_text(encoding="utf-8"))
        say("1/5 저장된 실험 기록을 씁니다")
    else:
        say("1/5 실험을 실행합니다")
        records = run_all(workers=workers)
        records_path.write_text(json.dumps(records, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")

    before = layer.root / "snapshots" / "before"
    for path in (layer.ontology_path, layer.graph_path, layer.root / "tracking.jsonl"):
        path.unlink(missing_ok=True)
    for folder in (layer.wiki_path, before):
        shutil.rmtree(folder, ignore_errors=True)

    say("2/5 첫 묶음(Breast Cancer)을 넣고 위키와 색인을 만듭니다")
    with OntologyStore(layer.ontology_path) as store:
        layer.track("ontology", "ingest", experiments=ingest(store, records, "breast_cancer"))
        layer.track("ontology", "interpret", lessons=interpret(store, provider), generator=provider.generator)
    layer.refresh()
    shutil.copytree(layer.wiki_path, before / "wiki")
    shutil.copy2(layer.graph_path, before / "graphrag.db")

    say("3/5 둘째 묶음(Diabetes)을 넣고 낡은 글을 점검합니다")
    with OntologyStore(layer.ontology_path) as store:
        layer.track("ontology", "ingest", experiments=ingest(store, records))
        lint_before = wiki.lint(store, layer.wiki_path)
        layer.track("ontology", "interpret", lessons=interpret(store, provider), generator=provider.generator)
    say(f"    {layer.refresh()}")
    with OntologyStore(layer.ontology_path) as store:
        lint_after = wiki.lint(store, layer.wiki_path)
        fingerprint, n = compare.facts_fingerprint(store), len(store.nodes("experiment"))

    say("4/5 질문으로 비교합니다")
    data: dict[str, Any] = {
        "experiments": n, "generator": provider.generator, "environment": records["environment"],
        "llm_calls": getattr(provider, "usage", {}).get("calls", 0), "facts_fingerprint": fingerprint,
        "lint_before": Counter(f["level"] for f in lint_before) | Counter(error=0),
        "lint_after": Counter(f["level"] for f in lint_after) | Counter(error=0),
        "lint_after_findings": lint_after,
    }
    for name in ("dev", "round1", "round2"):
        qs = compare.load_questions(name)
        results = compare.evaluate(layer, qs["questions"])
        data[name] = {"author": qs["author"], "questions": qs["questions"], "results": results,
                      "summary": compare.summarize(results)}
    questions = qs["questions"]
    data["round2"]["paired"] = [compare.paired(results, a, b) for a, b in PAIRS]
    data["gold_is_stale"] = qs["facts_fingerprint"] != fingerprint

    if choices := compare.load_choices("round2_llm"):
        assisted = KnowledgeLayer(layer.root, LAYERS, ReplayProvider(choices))
        results = compare.evaluate(assisted, questions)
        results = {n: results[n] for n in (*LAYERS, "combined")}  # 나머지는 LLM의 선택과 무관하다
        with OntologyStore(layer.ontology_path) as store:
            prompt = query_prompt({a.id: a.title for a in store.nodes("assumption")})
        data["round2_llm"] = {"generator": choices["generator"], "query_prompt_chars": len(prompt), "results": results, "summary": compare.summarize(results),
                              "paired": [compare.paired(results, a, b) for a, b in PAIRS if "text" not in (a, b)]}

    old = KnowledgeLayer(before, ("wiki", "graphrag"), provider)
    data["stale"] = {name: {"recall": compare._mean([
        compare.score(old.retrieve(name, q["question"]).evidence, q["required"], q["acceptable"])["recall"] for q in questions])}
        for name in old.layers}
    say("5/5 결과를 저장합니다")
    compare.write_report(data, layer.root)
    return data
