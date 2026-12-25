"""온톨로지 질의. 질문에서 스키마의 말(설정, 모델, 데이터셋, 판정 등)을 찾아 조건으로 바꾼다.

LLM 없이 쓰는 해석기라 별칭 목록에 없는 표현은 알아듣지 못한다. 그럴 때는 추측하지 않고 빈 묶음을 준다.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any

from .bundle import Bundle, Item
from .experiments import DATASETS, MODELS, PARAMS
from .schema import OUTCOMES, VERDICTS
from .store import OntologyStore

PARAM_WORDS = {
    "scale": r"표준화|스케일|단위를? ?맞|크기를? ?맞|standard",
    "regularization": r"규제|정칙|alpha",
    "latent_dim": r"잠재 ?차원|차원|잠재 ?공간|latent|주성분",
    "encoder": r"인코더|autoencoder|비선형 ?압축",
    "model": r"모델 ?종류|모델을? ?(바꾸|바꿔|바꾼|변경)|어떤 ?모델|모델 ?비교",
    "max_depth": r"깊이|depth",
    "class_weight": r"클래스 ?(가중치|비중)|불균형|class.?weight",
    "square": r"제곱|square|다항",
}
MODEL_WORDS = {
    "random_forest": r"랜덤 ?포레스트|random ?forest|트리|\brf\b",
    "gradient_boosting": r"부스팅|boosting|트리",
    "knn": r"knn|k-nn|최근접|이웃",
    "svm_rbf": r"svm|서포트 ?벡터|rbf",
    "linear": r"선형|로지스틱|릿지|ridge|logistic",
}
DATASET_WORDS = {"breast_cancer": r"유방암|breast|분류", "diabetes": r"당뇨|diabetes|회귀"}
OUTCOME_WORDS = {
    "failed": r"실행 ?실패|오류|에러|멈춘|멈췄|안 ?돌아",
    "worsened": r"나빠|악화|떨어|손해",
    "improved": r"좋아|개선|올랐|올라|오른|나아",
}
VERDICT_WORDS = {
    "supports": r"지지|확인된|맞았던|맞은",
    "refutes": r"반박|틀린(?!지)|틀렸",
    "inconclusive": r"판단 ?불가|판단하지|불분명|애매|확실하지|모호|결론[이을]? ?(안|못|나지|내지|없)",
}
FAILURE = r"실패|안 ?통한|안 ?먹힌|효과가? ?없었던"
NEXT = r"다음|제안|추천|해볼|해보면|이어서|시도해"
ASSUMPTION = r"가정|전제"
SORTS = {
    "best": r"(가장|제일) ?(좋|높|잘)|최고|상위",
    "worst": r"(가장|제일) ?(나쁜|나빴|낮|못)|최저|하위",
    "overfit": r"과적합|학습 ?점수|외운|외웠",
}
_TOP = re.compile(r"(?:상위|하위|top) ?(\d+)|(\d+) ?(?:개|등|위)")


@dataclass
class Filters:
    """질의 조건. 종류가 다른 조건은 모두 만족해야 하고, 같은 종류 안에서는 하나만 맞으면 된다."""

    ids: list[str] = field(default_factory=list)
    params: list[str] = field(default_factory=list)       # 부모 실험에서 바꾼 설정
    models: list[str] = field(default_factory=list)       # 그 실험이 쓴 모델
    datasets: list[str] = field(default_factory=list)
    outcomes: list[str] = field(default_factory=list)
    verdicts: list[str] = field(default_factory=list)
    assumptions: list[str] = field(default_factory=list)  # 이 가정을 전제한 가설의 실험
    failures: bool = False    # 악화, 실행 실패, 반박 중 하나라도
    proposals: bool = False   # 다음 제안
    sort: str = ""            # best, worst, overfit
    top: int = 0

    def __bool__(self) -> bool:
        # 데이터셋 이름만으로는 무엇을 묻는지 알 수 없다.
        return any(bool(v) for k, v in vars(self).items() if k not in ("datasets", "top"))

    def describe(self) -> str:
        return ", ".join(f"{k}={'|'.join(v) if isinstance(v, list) else v}" for k, v in vars(self).items() if v) \
            or "알아들은 조건 없음"


def parse(question: str, assumptions: dict[str, str] | None = None) -> Filters:
    q = question.lower()

    def hit(words: dict[str, str]) -> list[str]:
        return [k for k, p in words.items() if re.search(p, q)]

    f = Filters([f"{a}-{b}" for a, b in re.findall(r"\b(bc|db)-?(\d{2})", q)], hit(PARAM_WORDS), hit(MODEL_WORDS),
                hit(DATASET_WORDS), hit(OUTCOME_WORDS), hit(VERDICT_WORDS))
    f.proposals = bool(re.search(NEXT, q))
    f.failures = "failed" not in f.outcomes and bool(re.search(FAILURE, q))
    f.sort = next(iter(hit(SORTS)), "")
    if f.sort and (m := _TOP.search(q)):
        f.top = int(m[1] or m[2])
    if others := [m for m in f.models if m != "linear"]:
        if f.params in ([], ["model"]):  # 선형 모델은 견주는 상대로 함께 불리는 일이 많다
            f.models, f.params = others, ["model"]
    elif not f.params:
        f.models = []
    if re.search(ASSUMPTION, q) and not f.params:
        words = {w[:2] for w in re.findall(r"[가-힣]{2,}", question)} - {"가정", "전제", "실험", "어떤", "무엇"}
        overlap = {i: sum(w in title for w in words) for i, title in (assumptions or {}).items()}
        f.assumptions = [i for i, n in overlap.items() if n and n == max(overlap.values())]
    if f.params or f.ids or f.assumptions:
        # "표준화하면 점수가 올랐나?"의 '올랐나'는 묻는 말이지 조건이 아니다.
        f.outcomes, f.verdicts, f.failures, f.sort = [], [], False, ""
    elif f.outcomes:  # 점수 변화를 콕 집어 물으면 가설 판정까지 함께 걸지 않는다
        f.verdicts, f.failures = [], False
    return f


def vocabulary(assumptions: dict[str, str]) -> dict[str, dict[str, str]]:
    """LLM이 조건을 고를 때 쓸 수 있는 말의 전부."""
    return {"params": PARAMS, "models": MODELS, "datasets": {k: v["label"] for k, v in DATASETS.items()},
            "outcomes": OUTCOMES, "verdicts": VERDICTS, "assumptions": assumptions,
            "sort": {"": "정렬하지 않음", "best": "점수가 높은 순", "worst": "점수가 낮은 순", "overfit": "학습 점수와 시험 점수의 차이가 큰 순"}}


def row_text(r: dict[str, Any]) -> str:
    parts = [r["id"], DATASETS[r["dataset"]]["label"], r["change"].title if r["change"] else "기준", r["body"], r["result_text"]]
    if r["verdict"]:
        parts.append(f"{r['hypothesis_title']}: {VERDICTS[r['verdict']]}")
    return " | ".join(parts)


def rows_with_titles(store: OntologyStore) -> list[dict[str, Any]]:
    rows = store.experiment_rows()
    for r in rows:
        r["hypothesis_title"] = store.get(r["hypothesis"]).title if r["hypothesis"] else ""
    return rows


def _select(store: OntologyStore, rows: list[dict[str, Any]], f: Filters) -> list[dict[str, Any]]:
    def keep(values: list[str], get) -> None:
        nonlocal rows
        if values:
            rows = [r for r in rows if get(r) in values]

    keep(f.ids, lambda r: r["id"])
    keep(f.datasets, lambda r: r["dataset"])
    keep(f.params, lambda r: r["change"] and r["change"].data["param"])
    keep(f.outcomes, lambda r: r["result"]["outcome"])
    keep(f.verdicts, lambda r: r["verdict"])
    if f.assumptions:
        hyps = [h for a in f.assumptions for h in store.into(a, "assumes")]
        keep(hyps or ["-"], lambda r: r["hypothesis"])
    if f.failures:
        rows = [r for r in rows if r["result"]["outcome"] in ("worsened", "failed") or r["verdict"] == "refutes"]
    if f.models:  # 모델 조건까지 맞는 실험이 없으면 설정 조건만으로 보여준다
        rows = [r for r in rows if r["config"]["model"] in f.models] or (rows if f.params else [])
    if f.sort:
        done = [r for r in rows if "mean" in r["result"]]
        if f.sort == "overfit":
            return sorted(done, key=lambda r: r["result"]["mean"] - r["result"]["train_mean"])[:f.top or 3]
        sign, rows = (-1 if f.sort == "best" else 1), []
        for ds in DATASETS:  # 지표가 다른 데이터셋끼리는 줄 세우지 않는다
            rows += sorted((r for r in done if r["dataset"] == ds), key=lambda r: sign * r["result"]["mean"])[:f.top or 1]
    return rows


def query(store: OntologyStore, question: str, filters: Filters | None = None) -> Bundle:
    f = filters or parse(question, {a.id: a.title for a in store.nodes("assumption")})
    bundle = Bundle("ontology", question, note=f.describe())
    if not f:
        return bundle
    rows = rows_with_titles(store)
    picked = _select(store, rows, f)
    if f.proposals:
        ids, scope = {r["id"] for r in picked}, {r["id"] for r in rows if r["dataset"] in (f.datasets or DATASETS)}
        for n in sorted(store.nodes("proposal"), key=lambda n: (n.data.get("priority", 9), n.id)):
            cites = [e for e in store.out(n.id, "evidence") if e in scope]
            if ids & set(cites):
                bundle.items.append(Item(f"제안 {n.id} | {n.title} | {n.body} | 근거 {', '.join(cites)}", tuple(cites), n.id))
        if bundle.items:
            return bundle
        # 맞는 제안이 없으면 제안을 생각할 근거라도 보여준다.
    bundle.items = [Item(row_text(r), (r["id"],), r["id"], OUTCOMES[r["result"]["outcome"]]) for r in picked]
    if f.params or f.ids:  # 바꾼 효과를 읽으려면 바로 앞의 비교 대상도 필요하다
        ids = {r["id"] for r in picked}
        parents = {r["parent"] for r in picked} - ids
        bundle.items += [Item(row_text(r), (r["id"],), r["id"], "비교 대상") for r in rows if r["id"] in parents]
    return bundle
