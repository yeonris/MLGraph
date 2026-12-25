"""정답 근거를 미리 정한 질문으로 세 방식을 비교한다. 단위는 실험 id다."""

from __future__ import annotations

import hashlib
import json
from importlib.resources import files
from pathlib import Path
from typing import Any, Callable

import numpy as np

from .bundle import Bundle, Item
from .layer import LAYERS, KnowledgeLayer
from .ontology_query import row_text
from .store import OntologyStore
from .textindex import TextIndex

NAMES = {
    "ontology": "온톨로지 질의", "wiki": "LLM Wiki", "graphrag": "GraphRAG",
    "combined": "조합: 온톨로지, 못 알아들으면 GraphRAG", "text": "참고: 텍스트 검색만", "all": "참고: 전체 기록을 그대로",
}
BUDGETS = (1000, 2000, 4000, 8000)


def load_questions(name: str) -> dict[str, Any]:
    return json.loads((files("mlgraph_knowledge") / "questions" / f"{name}.json").read_text(encoding="utf-8"))


def facts_fingerprint(store: OntologyStore) -> str:
    """정답 근거가 기대는 사실(결과 구분과 판정)의 지문. 달라지면 정답도 다시 봐야 한다."""
    facts = [(r["id"], r["result"]["outcome"], r["verdict"]) for r in store.experiment_rows()]
    return hashlib.sha256(json.dumps(facts).encode()).hexdigest()[:12]


def _cards(store: OntologyStore) -> list[Item]:
    rows = store.experiment_rows()
    for r in rows:
        r["hypothesis_title"] = store.get(r["hypothesis"]).title if r["hypothesis"] else ""
    return [Item(row_text(r), (r["id"],), r["id"]) for r in rows]


def methods(layer: KnowledgeLayer) -> dict[str, Callable[[str], Bundle]]:
    with OntologyStore(layer.ontology_path) as store:
        cards = _cards(store)
    index = TextIndex()
    index.add_all((c.source, c.text) for c in cards)
    by_id = {c.source: c for c in cards}

    def text(q: str) -> Bundle:
        """그래프 없이 실험 카드만 검색한다. GraphRAG에서 그래프가 보탠 몫을 가늠하는 기준이다."""
        return Bundle("text", q, [by_id[i] for i, _ in index.search(q, 14, floor=0.45)])

    def combined(q: str) -> Bundle:
        first = layer.retrieve("ontology", q)
        b = first if first.items else layer.retrieve("graphrag", q)
        return Bundle("combined", q, b.items, b.overhead, f"{b.method}: {b.note}")

    out: dict[str, Callable[[str], Bundle]] = {
        name: (lambda q, name=name: layer.retrieve(name, q)) for name in LAYERS if name in layer.layers}
    if {"ontology", "graphrag"} <= set(layer.layers):
        out["combined"] = combined
    out["text"] = text
    out["all"] = lambda q: Bundle("all", q, cards)
    return out


def score(evidence: list[str], required: list[str], acceptable: list[str]) -> dict[str, float | None]:
    got, need, ok = set(evidence), set(required), set(acceptable)
    if not need:  # 기록에 없는 질문은 아무것도 내놓지 않아야 맞다
        return {"recall": None, "precision": None, "abstained": float(not got)}
    counted = got - ok  # acceptable은 상도 벌도 주지 않는다
    return {"recall": len(got & need) / len(need),
            "precision": len(counted & need) / len(counted) if counted else 0.0, "abstained": None}


def evaluate(layer: KnowledgeLayer, questions: list[dict[str, Any]]) -> dict[str, list[dict[str, Any]]]:
    out = {}
    for name, ask in methods(layer).items():
        out[name] = []
        for q in questions:
            b = ask(q["question"])
            capped = {c: score(b.cap(c).evidence, q["required"], q["acceptable"])["recall"] for c in BUDGETS}
            out[name].append({"id": q["id"], "type": q["type"], "evidence": b.evidence, "chars": b.size, "note": b.note,
                              **score(b.evidence, q["required"], q["acceptable"]), "recall_at": capped})
    return out


def _mean(values: list[float | None]) -> float:
    kept = [v for v in values if v is not None]
    return float(np.mean(kept)) if kept else float("nan")


def summarize(results: dict[str, list[dict[str, Any]]]) -> dict[str, dict[str, Any]]:
    rng = np.random.default_rng(0)
    out = {}
    for name, rows in results.items():
        recall = np.array([r["recall"] for r in rows if r["recall"] is not None])
        boot = rng.choice(recall, (4000, len(recall))).mean(axis=1)
        unans = [r["abstained"] for r in rows if r["abstained"] is not None]
        out[name] = {
            "recall": float(recall.mean()), "recall_ci": [float(v) for v in np.percentile(boot, [2.5, 97.5])],
            "precision": _mean([r["precision"] for r in rows]), "chars": _mean([r["chars"] for r in rows]),
            "abstained": f"{int(sum(unans))}/{len(unans)}",
            "recall_at": {c: _mean([r["recall_at"][c] for r in rows]) for c in BUDGETS},
        }
    return out


def paired(results: dict[str, list[dict[str, Any]]], a: str, b: str) -> dict[str, Any]:
    """같은 질문끼리 짝지은 재현율 차이(a - b)와 부트스트랩 95% 구간."""
    d = np.array([x["recall"] - y["recall"] for x, y in zip(results[a], results[b]) if x["recall"] is not None])
    boot = np.random.default_rng(0).choice(d, (4000, len(d))).mean(axis=1)
    low, high = (float(v) for v in np.percentile(boot, [2.5, 97.5]))
    return {"a": a, "b": b, "diff": float(d.mean()), "ci": [low, high],
            "better": int((d > 0).sum()), "worse": int((d < 0).sum()), "same": int((d == 0).sum())}


def table(summary: dict[str, dict[str, Any]]) -> list[str]:
    out = ["| 방식 | 근거 재현율 (95% 구간) | 정밀도 | 문맥 크기(글자) | 없는 질문에 답하지 않음 |", "|---|---|---|---|---|"]
    for name, s in summary.items():
        out.append(f"| {NAMES[name]} | {s['recall']:.2f} ({s['recall_ci'][0]:.2f}~{s['recall_ci'][1]:.2f}) |"
                   f" {s['precision']:.2f} | {s['chars']:,.0f} | {s['abstained']} |")
    return out


def report(data: dict[str, Any]) -> str:
    held = data["heldout"]
    names = list(held["summary"])
    out = ["# 지식 계층 비교 결과", "",
           f"실험 기록 {data['experiments']}개, 평가 질문 {len(held['questions'])}개. "
           f"위키 글과 교훈을 쓴 주체: {data['generator']}. LLM 호출 {data['llm_calls']}회.", "",
           "정답 근거는 실험 id로 정했다. 재현율은 꼭 필요한 실험을 얼마나 찾았는지, 정밀도는 찾은 것 중 필요한 것의 비율이다. "
           "있어도 되는 실험(비교 기준 등)은 정밀도 계산에서 뺐다. 문맥 크기는 LLM이 읽게 될 글자 수이며 위키는 색인을 포함한다.", ""]
    if data["gold_is_stale"]:
        out += ["> 주의: 실험 판정이 정답을 정할 때와 달라졌다. 아래 점수를 믿기 전에 정답 근거를 다시 확인해야 한다.", ""]
    out += ["## 평가 질문 (검색 코드를 보지 않고 만든 질문)", "", *table(held["summary"]), "",
            "## 같은 문맥 크기로 잘랐을 때의 재현율", "",
            "| 방식 | " + " | ".join(f"{b:,}자" for b in BUDGETS) + " |", "|---" * (len(BUDGETS) + 1) + "|"]
    out += [f"| {NAMES[n]} | " + " | ".join(f"{held['summary'][n]['recall_at'][b]:.2f}" for b in BUDGETS) + " |" for n in names]
    out += ["", "## 질문 유형별 재현율", "", "| 유형 (질문 수) | " + " | ".join(NAMES[n].split(":")[0] if n == "combined" else NAMES[n] for n in names) + " |",
            "|---" * (len(names) + 1) + "|"]
    for t in dict.fromkeys(q["type"] for q in held["questions"] if q["required"]):
        n_q = sum(q["type"] == t for q in held["questions"])
        out.append(f"| {t} ({n_q}) | " + " | ".join(
            f"{_mean([r['recall'] for r in held['results'][n] if r['type'] == t]):.2f}" for n in names) + " |")
    out += ["", "## 짝지은 비교", "", "| 비교 | 재현율 차이 (95% 구간) | 나음 / 같음 / 못함 |", "|---|---|---|"]
    out += [f"| {NAMES[p['a']]} - {NAMES[p['b']]} | {p['diff']:+.2f} ({p['ci'][0]:+.2f}~{p['ci'][1]:+.2f}) |"
            f" {p['better']} / {p['same']} / {p['worse']} |" for p in data["paired"]]
    out += ["", "## 새 실험이 들어온 뒤 갱신하지 않았을 때", "",
            "Breast Cancer 실험만 있던 시점의 위키와 GraphRAG 색인에, Diabetes 실험이 추가된 뒤의 질문을 했다.", "",
            "| 방식 | 갱신한 뒤 재현율 | 갱신하지 않은 재현율 |", "|---|---|---|"]
    out += [f"| {NAMES[n]} | {held['summary'][n]['recall']:.2f} | {s['recall']:.2f} |" for n, s in data["stale"].items()]
    out += ["", f"이때 위키 점검은 문제 {data['lint_before']['error']}건을 찾았고, 갱신한 뒤에는 {data['lint_after']['error']}건이었다.", "",
            "## 질문별 결과", "", "| 질문 | 방식 | 재현율 | 정밀도 | 글자 | 빠뜨린 실험 | 필요 없는 실험 |", "|---|---|---|---|---|---|---|"]
    for i, q in enumerate(held["questions"]):
        for n in names:
            if n == "all":
                continue
            r = held["results"][n][i]
            miss = ", ".join(sorted(set(q["required"]) - set(r["evidence"]))) or "없음"
            extra = sorted(set(r["evidence"]) - set(q["required"]) - set(q["acceptable"]))
            nums = (f"{r['recall']:.2f} | {r['precision']:.2f}" if q["required"] else
                    f"{'답하지 않음' if r['abstained'] else '잘못 답함'} | -")
            out.append(f"| {q['id']} {q['question'] if n == names[0] else ''} | {n} | {nums} | {r['chars']:,} | {miss} | {len(extra)}개 |")
    out += ["", "## 개발용 질문 (검색기를 조정할 때 썼으므로 성능의 근거가 아님)", "", *table(data["dev"]["summary"]), ""]
    return "\n".join(out)


def write_report(data: dict[str, Any], root: Path) -> None:
    (root / "comparison.json").write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
    (root / "comparison.md").write_text(report(data), encoding="utf-8", newline="\n")
