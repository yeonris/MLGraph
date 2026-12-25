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
from .ontology_query import row_text, rows_with_titles
from .store import OntologyStore
from .textindex import TextIndex

NAMES = {
    "ontology": "온톨로지 질의", "wiki": "LLM Wiki", "graphrag": "GraphRAG",
    "combined": "조합: 온톨로지, 못 알아들으면 GraphRAG", "text": "참고: 텍스트 검색만", "all": "참고: 전체 기록을 그대로",
}
TYPES = {
    "setting": "설정 하나의 효과", "failure": "실패와 이유", "next": "다음에 할 일", "cross_dataset": "두 데이터 비교",
    "multi_hop": "가정이나 단계를 따라가기", "aggregate": "순위", "why": "결과 해석",
}
BUDGETS = (1000, 2000, 4000, 8000)


def load_questions(name: str) -> dict[str, Any]:
    return json.loads((files("mlgraph_knowledge") / "questions" / f"{name}.json").read_text(encoding="utf-8"))


def facts_fingerprint(store: OntologyStore) -> str:
    """정답 근거가 기대는 사실(결과 구분과 판정)의 지문. 달라지면 정답도 다시 봐야 한다."""
    facts = [(r["id"], r["result"]["outcome"], r["verdict"]) for r in store.experiment_rows()]
    return hashlib.sha256(json.dumps(facts).encode()).hexdigest()[:12]


def _cards(store: OntologyStore) -> list[Item]:
    return [Item(row_text(r), (r["id"],), r["id"]) for r in rows_with_titles(store)]


def load_choices(name: str) -> dict[str, Any] | None:
    """LLM이 미리 고른 페이지, 조건, 검색어. 없으면 그 비교는 건너뛴다."""
    path = files("mlgraph_knowledge") / "questions" / f"{name}.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else None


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


def _budget_table(summary: dict[str, dict[str, Any]]) -> list[str]:
    out = ["| 방식 | " + " | ".join(f"{b:,}자" for b in BUDGETS) + " |", "|---" * (len(BUDGETS) + 1) + "|"]
    return out + [f"| {NAMES[n]} | " + " | ".join(f"{s['recall_at'][b]:.2f}" for b in BUDGETS) + " |" for n, s in summary.items()]


def _type_table(questions: list[dict[str, Any]], results: dict[str, list[dict[str, Any]]], names: list[str]) -> list[str]:
    out = ["| 유형 (질문 수) | " + " | ".join(NAMES[n] for n in names) + " |", "|---" * (len(names) + 1) + "|"]
    for t in dict.fromkeys(q["type"] for q in questions if q["required"]):
        cells = (f"{_mean([r['recall'] for r in results[n] if r['type'] == t]):.2f}" for n in names)
        out.append(f"| {TYPES[t]} ({sum(q['type'] == t for q in questions)}) | " + " | ".join(cells) + " |")
    return out


def _pair_table(pairs: list[dict[str, Any]]) -> list[str]:
    out = ["| 비교 | 재현율 차이 (95% 구간) | 나음 / 같음 / 못함 |", "|---|---|---|"]
    return out + [f"| {NAMES[p['a']]} - {NAMES[p['b']]} | {p['diff']:+.2f} ({p['ci'][0]:+.2f} ~ {p['ci'][1]:+.2f}) |"
                  f" {p['better']} / {p['same']} / {p['worse']} |" for p in pairs]


def report(data: dict[str, Any]) -> str:
    main, llm = data["round2"], data.get("round2_llm")
    qs, results = main["questions"], main["results"]
    out = ["# 지식 계층 비교 결과", "",
           f"실험 기록 {data['experiments']}개, 평가 질문 {len(qs)}개. 위키 글과 교훈을 쓴 주체: {data['generator']}. "
           f"유료 API 호출 {data['llm_calls']}회.", "",
           "정답 근거는 실험 id로 정했다. 재현율은 꼭 필요한 실험을 얼마나 찾았는지, 정밀도는 찾은 것 중 필요한 것의 비율이다. "
           "있어도 되는 실험(비교 기준 등)은 정밀도 계산에서 뺐다. 문맥 크기는 LLM이 읽게 될 글자 수이며 위키는 색인을 포함한다.", ""]
    if data["gold_is_stale"]:
        out += ["> 주의: 실험 판정이 정답을 정할 때와 달라졌다. 아래 점수를 믿기 전에 정답 근거를 다시 확인해야 한다.", ""]
    out += ["## 규칙 기반으로 찾았을 때", "", *table(main["summary"]), ""]
    if llm:
        out += ["## LLM이 페이지, 조건, 검색어를 골랐을 때", "",
                f"고른 주체: {llm['generator']}. 정답과 실험 기록을 보지 않고 질문, 위키 색인, 온톨로지의 말 목록만 읽었다. "
                f"위키의 문맥 크기에는 색인이 들어 있지만, 온톨로지와 GraphRAG가 조건과 검색어를 고를 때 읽는 "
                f"설명과 말 목록 {llm['query_prompt_chars']:,}자는 표에 넣지 않았다. 이 목록은 실험이 늘어도 커지지 않는다.", "", *table(llm["summary"]), "",
                "### 짝지은 비교 (LLM 선택)", "", *_pair_table(llm["paired"]), "",
                "### 질문 유형별 재현율 (LLM 선택)", "", *_type_table(qs, llm["results"], list(llm["summary"])), ""]
    out += ["## 짝지은 비교 (규칙 기반)", "", *_pair_table(main["paired"]), "",
            "## 질문 유형별 재현율 (규칙 기반)", "", *_type_table(qs, results, [n for n in results if n != "all"]), "",
            "## 같은 문맥 크기로 잘랐을 때의 재현율 (규칙 기반)", "", *_budget_table(main["summary"]), "",
            "## 새 실험이 들어온 뒤 갱신하지 않았을 때 (규칙 기반)", "",
            "Breast Cancer 실험만 있던 시점의 위키와 GraphRAG 색인에, Diabetes 실험이 추가된 뒤의 질문을 했다.", "",
            "| 방식 | 갱신한 뒤 재현율 | 갱신하지 않은 재현율 |", "|---|---|---|"]
    out += [f"| {NAMES[n]} | {main['summary'][n]['recall']:.2f} | {s['recall']:.2f} |" for n, s in data["stale"].items()]
    out += ["", f"이때 위키 점검은 문제 {data['lint_before']['error']}건을 찾았고, 갱신한 뒤에는 {data['lint_after']['error']}건이었다.", "",
            "## 질문별 결과", "", "칸마다 규칙 기반 / LLM 선택의 재현율이다. 답이 없는 질문은 아무것도 내놓지 않으면 O, 내놓으면 X다.", "",
            "| 질문 | " + " | ".join(NAMES[n] for n in LAYERS) + " |", "|---" * (len(LAYERS) + 1) + "|"]
    for i, q in enumerate(qs):
        def cell(res: dict[str, list[dict[str, Any]]] | None, n: str) -> str:
            if res is None:
                return "-"
            r = res[n][i]
            return f"{r['recall']:.2f}" if q["required"] else "O" if r["abstained"] else "X"
        out.append(f"| {q['id']} {q['question']} | " + " | ".join(
            f"{cell(results, n)} / {cell(llm and llm['results'], n)}" for n in LAYERS) + " |")
    out += ["", "## 검색기를 고칠 때 본 질문 (성능의 근거가 아님)", ""]
    for name, label in (("dev", "개발용 질문"), ("round1", "1차 평가 질문")):
        out += [f"### {label} {len(data[name]['questions'])}개", "", *table(data[name]["summary"]), ""]
    return "\n".join(out)


def write_report(data: dict[str, Any], root: Path) -> None:
    (root / "comparison.json").write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
    (root / "comparison.md").write_text(report(data), encoding="utf-8", newline="\n")
