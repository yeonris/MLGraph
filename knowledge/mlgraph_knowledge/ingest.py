"""실험 기록(records.json)을 온톨로지에 넣는다. 여기서는 사실과 규칙 판정만 만든다."""

from __future__ import annotations

from typing import Any

import numpy as np

from .experiments import (ASSUMPTIONS, DATASET_NOTES, DATASETS, HYPOTHESES, PARAMS, SPECS, Spec, describe, show)
from .schema import OUTCOMES, VERDICTS, Edge, Node
from .stats import compare, outcome, verdict
from .store import OntologyStore

RECORDER = "mlgraph_knowledge.experiments"
JUDGE = "rule:corrected-resampled-t/v1"
# 가설과 가정은 이 시험을 설계한 모델이 썼다. 사람의 의견이 아니다.
DESIGNER = "claude-opus-5-6 (실험 설계)"

_HYP = {h.id: h for h in HYPOTHESES}


def _add_hypothesis(store: OntologyStore, hyp_id: str, batch: str) -> None:
    known = {n.id for n in store.nodes(current_only=False)}
    if hyp_id in known:
        return
    h = _HYP[hyp_id]
    for a in h.assumes:
        if a not in known:
            store.add_node(Node(a, "assumption", ASSUMPTIONS[a], "", "llm", DESIGNER, batch=batch))
    store.add_node(Node(h.id, "hypothesis", h.title, h.why, "llm", DESIGNER, {"expect": h.expect}, batch))
    for a in h.assumes:
        store.add_edge(Edge(h.id, "assumes", a, "llm", DESIGNER))


def summarize(spec: Spec, runs: dict[str, list[dict[str, Any]]]) -> tuple[dict[str, Any], str, str | None]:
    """(결과 값, 읽을 수 있는 문장, 가설 판정)."""
    ds, rows = DATASETS[spec.dataset], runs[spec.id]
    hyp = _HYP.get(spec.hypothesis or "")
    errors = sorted({r["error"] for r in rows if "error" in r})
    if errors:
        data = {"status": "failed", "outcome": "failed", "error": errors[0], "n_seeds": len(rows)}
        return data, f"{OUTCOMES['failed']}. 점수가 없다. 오류: {errors[0]}", "inconclusive" if hyp else None

    test = [r["test"] for r in rows]
    data = {
        "status": "completed", "metric": ds["metric"], "mean": round(float(np.mean(test)), 4),
        "std": round(float(np.std(test, ddof=1)), 4), "n_seeds": len(rows), "scores": test,
        "train_mean": round(float(np.mean([r["train"] for r in rows])), 4),
        "warnings": sorted({w for r in rows for w in r["warnings"]}),
        "outcome": "baseline",
    }
    text = (f"{ds['metric_label']} {data['mean']:.4f} ± {data['std']:.4f} ({len(rows)}회 반복, "
            f"학습 점수 {data['train_mean']:.4f}).")
    base = runs.get(spec.parent or "")
    if not base or any("error" in r for r in base):
        return data, text + f" {OUTCOMES['baseline']}.", "inconclusive" if hyp else None
    c = compare(test, [r["test"] for r in base], rows[0]["n_test"] / rows[0]["n_train"])
    data |= {"outcome": outcome(c, ds["margin"]), "diff": round(c.diff, 4),
             "ci": [round(c.low, 4), round(c.high, 4)], "margin": ds["margin"]}
    text += (f" {spec.parent}보다 {c.diff:+.4f} (95% 구간 {c.low:+.4f} ~ {c.high:+.4f}). "
             f"{OUTCOMES[data['outcome']]}.")
    return data, text, verdict(hyp.expect, c, ds["margin"]) if hyp else None


def ingest(store: OntologyStore, records: dict[str, Any], dataset: str | None = None) -> list[str]:
    """아직 없는 실험만 넣는다. dataset을 주면 그 데이터셋 실험만 넣는다."""
    known = {n.id for n in store.nodes("experiment")}
    added = []
    with store.transaction():
        for spec in SPECS:
            if spec.id in known or spec.id not in records["runs"] or dataset not in (None, spec.dataset):
                continue
            batch = spec.dataset
            data, text, judged = summarize(spec, records["runs"])
            body = describe(spec) + "."
            if spec.parent is None and spec.dataset in DATASET_NOTES:
                body += " " + DATASET_NOTES[spec.dataset]
            store.add_node(Node(spec.id, "experiment", spec.title, body, "measured", RECORDER,
                                {"dataset": spec.dataset, "config": spec.config}, batch))
            store.add_node(Node(f"r-{spec.id}", "result", f"{spec.id} 결과", text, "measured", RECORDER, data, batch))
            store.add_edge(Edge(spec.id, "produced", f"r-{spec.id}", "measured", RECORDER))
            if spec.param:
                store.add_node(Node(
                    f"c-{spec.id}", "change",
                    f"{PARAMS[spec.param]}: {show(spec.param, spec.before)} → {show(spec.param, spec.after)}", "",
                    "measured", RECORDER, {"param": spec.param, "before": spec.before, "after": spec.after}, batch))
                store.add_edge(Edge(spec.id, "applies", f"c-{spec.id}", "measured", RECORDER))
                store.add_edge(Edge(spec.id, "compared_to", spec.parent, "measured", RECORDER))
            if spec.hypothesis:
                _add_hypothesis(store, spec.hypothesis, batch)
                store.add_edge(Edge(spec.id, "tests", spec.hypothesis, "llm", DESIGNER))
                store.add_edge(Edge(f"r-{spec.id}", judged, spec.hypothesis, "rule", JUDGE,
                                    {"label": VERDICTS[judged]}))
            added.append(spec.id)
    return added
