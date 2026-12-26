"""어느 방향을 해 봤는지와, 한곳에만 머물러 있는지.

방향은 바꾼 설정의 이름과 실험에 넣고 뺀 피처로 정한다. 이름으로 알 수 없는 설정은 추측하지 않고 그대로 알린다.
"""

from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Iterable

from mlgraph_knowledge.store import OntologyStore

if TYPE_CHECKING:
    from .query import Row

LEAST, SHARE = 5, 0.8  # 실험이 이만큼은 이어지고, 그 가운데 이만큼이 같은 방향일 때 알린다

AREAS = {
    "feature": ("피처와 입력", "묶어서 낸 통계, 비율, 시차, 입력 길이"),
    "prep": ("전처리", "값 변환, 빠진 값과 이상값 처리, 범주 바꾸기"),
    "reduce": ("차원 축소와 표현", "주성분, 임베딩, 미리 학습한 표현"),
    "balance": ("데이터 양과 균형", "증강, 다시 뽑기, 가중치, 외부 데이터"),
    "model": ("모델 종류", "계열이 다른 모델, 미리 학습한 모델"),
    "tuning": ("모델 세부 설정", "크기, 학습률, 규제"),
    "loss": ("손실 함수와 목표", "평가 지표에 맞춘 손실, 목표값 변환"),
    "ensemble": ("앙상블", "평균, 투표, 스태킹"),
    "post": ("후처리", "기준값 조정, 확률 보정"),
    "valid": ("검증 방식", "묶음이나 시간 순서로 나누기, 겹수"),
}

# 위에서부터 맞춰 본다. 'feature_fraction'은 피처가 아니라 모델 설정이므로 좁은 이름이 앞에 온다.
_NAMES = [(area, re.compile(rf"(?:^|_)(?:{words})(?:_|$)")) for area, words in (
    ("ensemble", r"combines|ensembl\w*|blend\w*|stack(?:ing)?|voting|vote|bagging|tta|n_models"),
    ("post", r"threshold|cutoff|calibrat\w*|post_?process\w*|postproc|temperature_scaling"),
    ("balance", r"class_weights?|sample_weights?|scale_pos_weight|pos_weight|is_unbalance|balanced?|imbalance|(?:over|under|re)_?sampl\w*|smote|sampler|augment\w*|aug|mixup|cutmix|pseudo\w*|extra_data|external\w*|train_size|n_train"),
    ("tuning", r"(?:feature|bagging)_fraction|max_features|bagging_freq|(?:sub|col)_?sample\w*|min_\w+|max_(?:depth|leaves|leaf\w*|bins?|iter)|label_smoothing|grad\w*|clip_grad\w*|lr_\w+|\w+_lr"),
    ("loss", r"loss\w*|objective|criterion|target_transform|log_target|target_log|target(?!_enc)|focal\w*|quantiles?"),
    ("prep", r"scal(?:e|er|ing)|standardi[sz]e\w*|normali[sz]e\w*|normali[sz]ation|imput\w*|missing|fill_?na|outliers?|clip(?:ping)?|winsor\w*|log1?p?|(?:target|label|cat\w*|one_?hot|ordinal)_enc\w*|encoding|one_?hot|binning|transform\w*|preprocess\w*|denois\w*|detrend\w*|tokeni[sz]er"),
    ("reduce", r"latent\w*|encoder|pca|svd|umap|n_components|autoencoder|embed\w*|embedding|bottleneck|projection|pretrained_features"),
    ("feature", r"feat\w*|features?|columns?|cols|inputs?|lags?|rolling|lookback|seq_len\w*|context_len\w*|window\w*|poly\w*|square\w*|interactions?|degree|max_len\w*"),
    ("valid", r"split\w*|folds?|n_folds|n_splits|cv|kfold|group_by|holdout|validation|val_size|test_size"),
    ("tuning", r"depth|n?_?layers?|num_layers|hidden\w*|units|width|heads?|n_heads|num_heads|\w*leaves|n_estimators|trees|n_trees|neighbors|n_neighbors|kernel\w*|patch\w*|d_model|blocks|channels|filters|size|dim"
               r"|lr|learning_rate|eta|epochs?|batch\w*|optimi[sz]er|momentum|schedul\w*|warmup\w*|early_stopping\w*|patience|betas?|grad\w*|iterations|n_iter|num_boost_round|steps|activation"
               r"|regulari[sz]ation|alpha|lambda|reg_\w+|l1\w*|l2\w*|c|k|gamma|weight_decay|dropout\w*|penalty|temperature|norm"),
    ("model", r"model\w*|algo\w*|estimator|arch\w*|backbone|network|classifier|regressor|booster|pretrained"),
)]


def area_of(param: str) -> str | None:
    """설정 이름이 가리키는 방향. 'optimizer.name'처럼 이어진 이름은 뒤에서부터 본다."""
    for part in reversed(re.split(r"[./:]+", re.sub(r"(?<=[a-z0-9])(?=[A-Z])", "_", param))):
        name = re.sub(r"[\s\-]+", "_", part.strip()).lower()
        if hit := next((area for area, rx in _NAMES if rx.search(name)), None):
            return hit
    return None


def label(area: str) -> str:
    return AREAS[area][0] if area in AREAS else area


@dataclass
class Stuck:
    """확인된 개선 없이 한 방향에 머문 실험들."""

    area: str  # 이름으로 알 수 없는 설정이면 그 설정의 이름
    ids: list[str]  # 이 구간의 실험
    same: int  # 그 가운데 이 방향만 바꾼 실험
    params: Counter[str]

    def __str__(self) -> str:
        n = len(self.ids)
        what = f"설정 {self.area}" if self.area not in AREAS else label(self.area)
        names = f" ({', '.join(f'{k} {v}번' for k, v in self.params.most_common(5))})" if self.area in AREAS and self.params else ""
        return f"최근 실험 {n}개{'가 모두' if self.same == n else f' 중 {self.same}개가'} '{what}'만 바꿨고{names}, 최고 기록을 확실히 넘은 실험이 없다"


@dataclass
class Direction:
    tried: Counter[str] = field(default_factory=Counter)  # 방향마다 바꿔 본 실험 수
    won: Counter[str] = field(default_factory=Counter)  # 그 가운데 앞 실험보다 나아졌다고 확인된 수
    unknown: list[str] = field(default_factory=list)  # 방향을 알 수 없는 설정
    stuck: Stuck | None = None
    other: list[str] = field(default_factory=list)  # 머문 방향이 아닌 제안

    @property
    def untried(self) -> list[str]:
        return [a for a in AREAS if not self.tried[a]]


def look(store: OntologyStore, rows: Iterable[Row]) -> dict[str, Direction]:
    """데이터마다 해 본 방향과 머문 곳. rows는 기록한 순서다."""
    out: dict[str, Direction] = {}
    fed = {e.src for rel in ("adds", "removes") for e in store.edges(rel=rel)}
    runs: dict[str, list[tuple[Row, set[str], list[str]]]] = {}  # 최고 기록을 넘은 뒤의 실험
    best: dict[tuple[str, str], float] = {}
    for r in rows:
        d, since = out.setdefault(r.dataset, Direction()), runs.setdefault(r.dataset, [])
        outcome, at = r.result["outcome"], (r.dataset, r.result.get("metric", ""))
        if not r.parents:
            if r.goodness is not None:  # 새 기준에서 다시 시작했다
                best[at] = max(best.get(at, r.goodness), r.goodness)
                since.clear()
            continue
        if outcome == "unscored":
            continue
        names = [c["param"] for c in r.changes]
        found = {a for p in names if (a := area_of(p))} | ({"feature"} if r.id in fed else set())
        if not found:
            d.unknown += [p for p in names if p not in d.unknown]
        d.tried.update(found)
        if outcome == "improved":
            d.won.update(found)
            if r.goodness is not None and r.goodness > best.get(at, float("-inf")):
                best[at] = r.goodness
                since.clear()
                continue
        if found or names:
            since.append((r, found or set(names), names))
    for name, since in runs.items():
        out[name].stuck = _stuck(since)
    _proposals(store, out)
    return out


def _stuck(since: list[tuple[Row, set[str], list[str]]]) -> Stuck | None:
    if len(since) < LEAST or len(since[-1][1]) != 1:
        return None
    area, hit = next(iter(since[-1][1])), None
    for i in range(len(since) - 1, -1, -1):
        part = since[i:]
        same = [x for x in part if x[1] == {area}]
        if len(part) >= LEAST and since[i][1] == {area} and len(same) >= SHARE * len(part):
            hit = Stuck(area, [r.id for r, *_ in part], len(same), Counter(p for *_, names in same for p in names if area_of(p) == area))
    return hit


def _proposals(store: OntologyStore, out: dict[str, Direction]) -> None:
    """다른 방향의 제안이 이미 있는지. 사용자가 보류한 것도 이번에 머문 실험을 보고 낸 제안이면 답을 들은 것이다."""
    from .record import choices

    if not any(d.stuck for d in out.values()):
        return
    picked = choices(store)
    for p in store.nodes("proposal"):
        area, proof = p.data.get("direction"), store.out(p.id, "evidence")
        if not area or store.out(p.id, "leads_to") or not proof:
            continue
        d = out.get(store.get(proof[0]).data["dataset"])
        if d and d.stuck and area != d.stuck.area and (picked.get(p.id, ("",))[0] != "drop" or set(proof) & set(d.stuck.ids)):
            d.other.append(p.id)


def advice(d: Direction) -> list[str]:
    """머물러 있을 때 AI에게 하는 말."""
    if not d.stuck:
        return []
    if d.other:
        return [f"{d.stuck}. 다른 방향 제안이 있다: {', '.join(d.other[-5:])}. 사용자가 고른 것을 먼저 한다."]
    left = [a for a in d.untried if a != d.stuck.area] or [a for a, _ in sorted(((a, d.tried[a]) for a in AREAS if a != d.stuck.area), key=lambda x: x[1])[:3]]
    return [f"{d.stuck}. 같은 방향을 더 파기 전에 다른 방향을 하나 이상 add_proposal로 남기고(direction을 준다) 사용자에게 알린다.",
            ("  바꿔 본 기록이 없는 방향: " if d.untried else "  적게 해 본 방향: ") + "; ".join(f"{a} {AREAS[a][0]}({AREAS[a][1]})" for a in left),
            *([f"  이름으로 방향을 알 수 없는 설정: {', '.join(d.unknown[:8])}"] if d.unknown else [])]


def summary(d: Direction) -> str | None:
    """방향마다 몇 번 해 봤는지 한 줄."""
    if sum(d.tried.values()) < LEAST:
        return None
    return "  해 본 방향: " + ", ".join(f"{label(a)} {n}" + (f"(개선 {d.won[a]})" if d.won[a] else "") for a, n in d.tried.most_common())
