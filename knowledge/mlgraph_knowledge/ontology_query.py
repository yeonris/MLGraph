"""온톨로지 질의. 질문에서 스키마의 말(설정, 모델, 데이터셋, 판정 등)을 찾아 조건으로 바꾼다.

LLM 없이 쓰는 해석기라 별칭 목록에 없는 표현은 알아듣지 못한다. 그럴 때는 추측하지 않고 빈 묶음을 준다.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any

from .bundle import Bundle, Item
from .experiments import DATASETS
from .schema import OUTCOMES, VERDICTS
from .store import OntologyStore

PARAM_WORDS = {
    "scale": r"표준화|스케일|단위를? ?맞|크기를? ?맞|standard",
    "regularization": r"규제|정칙|alpha",
    "latent_dim": r"잠재 ?차원|차원|잠재 ?공간|latent|주성분",
    "encoder": r"인코더|autoencoder|비선형 ?압축",
    "model": r"모델 ?종류|모델을? ?(바꾸|바꿔|바꾼|변경)|어떤 ?모델|모델 ?비교",
    "max_depth": r"깊이|depth",
    "class_weight": r"클래스 ?가중치|불균형|class.?weight",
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
    "refutes": r"반박|틀린|틀렸",
    "inconclusive": r"판단 ?불가|판단하지|불분명|애매|확실하지|모호|결론이? ?(안|나지|없)",
}
FAILURE = r"실패|안 ?통한|안 ?먹힌|효과가? ?없었던"
NEXT = r"다음|제안|추천|해볼|해보면|이어서|시도해"
ASSUMPTION = r"가정|전제"
BEST = r"(가장|제일) ?(좋|높|잘)|최고"
WORST = r"(가장|제일) ?(나쁜|나빴|낮|못)|최저"
OVERFIT = r"과적합|학습 ?점수|외운|외웠"


@dataclass
class Filters:
    ids: list[str] = field(default_factory=list)
    params: list[str] = field(default_factory=list)
    models: list[str] = field(default_factory=list)
    datasets: list[str] = field(default_factory=list)
    outcomes: list[str] = field(default_factory=list)
    verdicts: list[str] = field(default_factory=list)
    intents: list[str] = field(default_factory=list)

    def __bool__(self) -> bool:
        # 데이터셋 이름만으로는 무엇을 묻는지 알 수 없다.
        return any((self.ids, self.params, [m for m in self.models if m != "linear"], self.outcomes, self.verdicts,
                    self.intents))

    def describe(self) -> str:
        return ", ".join(f"{k}={'|'.join(v)}" for k, v in vars(self).items() if v) or "알아들은 조건 없음"


def parse(question: str) -> Filters:
    q = question.lower()

    def hit(words: dict[str, str]) -> list[str]:
        return [k for k, p in words.items() if re.search(p, q)]

    f = Filters([f"{a}-{b}" for a, b in re.findall(r"\b(bc|db)-?(\d{2})", q)], hit(PARAM_WORDS), hit(MODEL_WORDS),
                hit(DATASET_WORDS), hit(OUTCOME_WORDS), hit(VERDICT_WORDS))
    f.intents = [n for n, p in (("failure", FAILURE), ("next", NEXT), ("assumption", ASSUMPTION), ("best", BEST),
                                ("worst", WORST), ("overfit", OVERFIT)) if re.search(p, q)]
    if "failed" in f.outcomes and "failure" in f.intents:
        f.intents.remove("failure")
    return f


def row_text(r: dict[str, Any]) -> str:
    parts = [r["id"], DATASETS[r["dataset"]]["label"], r["change"].title if r["change"] else "기준", r["body"], r["result_text"]]
    if r["verdict"]:
        parts.append(f"{r['hypothesis_title']}: {VERDICTS[r['verdict']]}")
    return " | ".join(parts)


def query(store: OntologyStore, question: str) -> Bundle:
    f = parse(question)
    bundle = Bundle("ontology", question, note=f.describe())
    if not f:
        return bundle
    rows = store.experiment_rows()
    for r in rows:
        r["hypothesis_title"] = store.get(r["hypothesis"]).title if r["hypothesis"] else ""
    if f.datasets:
        rows = [r for r in rows if r["dataset"] in f.datasets]
    in_scope = {r["id"] for r in rows}

    def narrow(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """설정과 모델 조건. 결과 표현(좋아졌나 등)은 설정이 있으면 묻는 말이지 조건이 아니다."""
        params, others = f.params, [m for m in f.models if m != "linear"]
        if params and params != ["model"]:
            rows = [r for r in rows if r["change"] and r["change"].data["param"] in params]
            wanted = others or f.models
            return [r for r in rows if r["config"]["model"] in wanted] or rows if wanted else rows
        if params or others:
            rows = [r for r in rows if r["change"] and r["change"].data["param"] == "model"
                    and (not others or r["change"].data["after"] in others)]
        return rows

    if f.ids:
        picked = [r for r in rows if r["id"] in f.ids]
    elif "next" in f.intents:
        chosen = {r["id"] for r in narrow(rows)}
        for n in sorted(store.nodes("proposal"), key=lambda n: (n.data.get("priority", 9), n.id)):
            cites = [e for e in store.out(n.id, "evidence") if e in in_scope]
            if cites and chosen & set(cites):
                bundle.items.append(Item(f"제안 {n.id} | {n.title} | {n.body} | 근거 {', '.join(cites)}", tuple(cites), n.id))
        return bundle
    else:
        picked = narrow(rows)
        scoped = bool(f.params or [m for m in f.models if m != "linear"])
        if "assumption" in f.intents and not scoped:
            # 질문과 낱말이 겹치는 가정을 찾고, 그것을 전제한 가설의 실험을 모은다.
            words = {w[:2] for w in re.findall(r"[가-힣]{2,}", question)} - {"가정", "전제", "실험", "어떤", "무엇"}
            hyps = {h for a in store.nodes("assumption") if any(w in a.title for w in words) for h in store.into(a.id, "assumes")}
            picked = [r for r in picked if r["hypothesis"] in hyps]
        elif not scoped:
            if "failure" in f.intents:
                picked = [r for r in picked if r["result"]["outcome"] in ("worsened", "failed") or r["verdict"] == "refutes"]
            elif f.outcomes or f.verdicts:
                picked = [r for r in picked if r["result"]["outcome"] in f.outcomes or r["verdict"] in f.verdicts]
        done = [r for r in picked if "mean" in r["result"]]
        if "overfit" in f.intents and not scoped:
            picked = sorted(done, key=lambda r: r["result"]["mean"] - r["result"]["train_mean"])[:3]
        elif {"best", "worst"} & set(f.intents):
            sign = -1 if "best" in f.intents else 1
            picked = []
            for ds in DATASETS:  # 지표가 다른 데이터셋끼리는 줄 세우지 않는다
                picked += sorted((r for r in done if r["dataset"] == ds), key=lambda r: sign * r["result"]["mean"])[:1]
    bundle.items = [Item(row_text(r), (r["id"],), r["id"], OUTCOMES[r["result"]["outcome"]]) for r in picked]
    return bundle
