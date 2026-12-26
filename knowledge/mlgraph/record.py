"""실험 하나를 온톨로지에 남긴다. 앞 실험과의 차이와 가설 판정은 여기서 계산하고, 부르는 쪽 말은 믿지 않는다."""

from __future__ import annotations

import json
import math
import re
from dataclasses import dataclass
from typing import Any, Callable, Mapping, Sequence

import numpy as np

from mlgraph_knowledge.schema import LINKS, OUTCOMES, RELATIONS, VERDICTS, Edge, Node
from mlgraph_knowledge.stats import Comparison, compare, outcome, verdict
from mlgraph_knowledge.store import OntologyError, OntologyStore

from .directions import AREAS
from .layers import check_layer

JUDGE = "rule:corrected-resampled-t/v1"
COMBINES = "combines"  # 여러 실험을 합친 것도 설정 변경 하나로 남긴다. 값은 재료가 된 실험 id 목록
SOURCES = {"code": "학습 코드가 직접 기록", "reported": "AI가 옮겨 적음"}
EXPECT = {"improve": "좋아진다", "hurt": "나빠진다", "same": "그대로다"}
_HIGHER = re.compile(r"(^|_)(acc|accuracy|f1|auc|auroc|auprc|ap|map|precision|recall|r2|bleu|rouge|iou|miou|dice|ndcg|mrr|kappa|mcc|psnr|ssim)(_|$)")
_LOWER = re.compile(r"(^|_)(loss|logloss|mse|rmse|mae|mape|smape|error|err|wer|cer|fid|perplexity|nll|brier|crps|pinball)(_|$)")


# 값 정리 --------------------------------------------------------------------


def plain(v: Any) -> Any:
    """설정값을 JSON에 담을 수 있는 모양으로 바꾼다."""
    if hasattr(v, "item") and getattr(v, "ndim", 1) == 0:
        v = v.item()
    if isinstance(v, float) and not math.isfinite(v):
        return str(v)
    if v is None or isinstance(v, (bool, int, float, str)):
        return v
    if isinstance(v, (list, tuple)):
        return [plain(x) for x in v]
    return getattr(v, "__name__", None) or str(v)


def flatten(config: Mapping[str, Any], prefix: str = "") -> dict[str, Any]:
    """{"optimizer": {"lr": 0.1}}을 {"optimizer.lr": 0.1}로 편다."""
    out: dict[str, Any] = {}
    for k, v in config.items():
        key = f"{prefix}{k}"
        if isinstance(v, Mapping) and v:
            out |= flatten(v, key + ".")
        else:
            out[key] = plain(v) if not isinstance(v, Mapping) else None
    return out


def show(v: Any) -> str:
    if v is None:
        return "없음"
    if isinstance(v, bool):
        return "켬" if v else "끔"
    return f"{v:g}" if isinstance(v, float) else str(v)


def config_changes(before: Mapping[str, Any], after: Mapping[str, Any]) -> list[dict[str, Any]]:
    keys = [*after, *(k for k in before if k not in after)]
    return [{"param": k, "before": before.get(k), "after": after.get(k)} for k in keys if before.get(k) != after.get(k)]


def tidy(x: float) -> float:
    """저장할 자릿수. 아주 작은 손실은 유효 숫자로 줄여 0이 되지 않게 한다."""
    return round(x, 6) if abs(x) >= 1e-3 else float(f"{x:.6g}")


def num(x: float, sign: bool = False) -> str:
    text = f"{x:.4f}" if abs(x) >= 1e-3 or not x else f"{x:.3g}"
    return f"+{text}" if sign and x >= 0 else text


def change_title(c: Mapping[str, Any]) -> str:
    if c["param"] == COMBINES:
        return f"합치기: {' + '.join(c['after'])}"
    return f"{c['param']}: {show(c['before'])} → {show(c['after'])}"


# 비교 -----------------------------------------------------------------------


@dataclass(frozen=True)
class Contrast:
    diff: float | None = None              # 점수 그대로의 차이
    ci: tuple[float, float] | None = None
    better: Comparison | None = None       # 클수록 좋은 쪽으로 부호를 맞춘 비교
    why_no_ci: str = ""


def contrast(new: Mapping[str, Any], old: Mapping[str, Any]) -> Contrast:
    """결과 두 개의 차이. 같은 시드끼리 짝지을 수 없으면 구간을 만들지 않고 이유를 남긴다."""
    if new.get("status") != "completed" or old.get("status") != "completed":
        failed = "failed" in (new.get("status"), old.get("status"))
        return Contrast(why_no_ci="실행에 실패한 실험이 있어 비교할 수 없습니다" if failed else "점수가 없는 실험이 있어 비교할 수 없습니다")
    if new["metric"] != old["metric"]:
        return Contrast(why_no_ci="지표가 다릅니다")
    diff = new["mean"] - old["mean"]
    if not new.get("seeds") or not old.get("seeds"):
        return Contrast(diff, why_no_ci="시드 번호가 없어 같은 시드끼리 짝지을 수 없습니다")
    a, b = dict(zip(new["seeds"], new["scores"])), dict(zip(old["seeds"], old["scores"]))
    both = [s for s in a if s in b]
    if len(both) < 2:
        return Contrast(diff, why_no_ci="두 실험이 함께 쓴 시드가 2개보다 적습니다")
    if new.get("split") != old.get("split"):
        return Contrast(diff, why_no_ci="데이터를 나눈 방식이 다릅니다")
    if new.get("split") == "fixed":
        ratio = 0.0
    else:
        sizes = [(r.get("n_train"), r.get("n_test")) for r in (new, old)]
        if not all(sizes[0]) or not all(sizes[1]):
            return Contrast(diff, why_no_ci="학습 행 수와 시험 행 수가 없습니다")
        if sizes[0] != sizes[1]:
            return Contrast(diff, why_no_ci="학습 행 수나 시험 행 수가 다릅니다")
        ratio = sizes[0][1] / sizes[0][0]
    sign = 1 if new.get("higher_is_better", True) else -1
    c = compare([sign * a[s] for s in both], [sign * b[s] for s in both], ratio)
    ci = (c.low, c.high) if sign > 0 else (-c.high, -c.low)
    return Contrast(sign * c.diff, ci, c)


# 저장 -----------------------------------------------------------------------


def next_id(store: OntologyStore, prefix: str, width: int = 0) -> str:
    used = [int(m[1]) for (i,) in store.db.execute("SELECT id FROM nodes WHERE id LIKE ?", (f"{prefix}-%",))
            if (m := re.fullmatch(rf"{prefix}-(\d+)", i))]
    return f"{prefix}-{max(used, default=0) + 1:0{width}d}"


def _get(store: OntologyStore, node_id: str, kind: str, name: str) -> Node:
    try:
        node = store.get(node_id)
    except KeyError:
        node = None
    if node is None or node.kind != kind:
        raise OntologyError(f"{name} {node_id}이(가) 기록에 없습니다")
    return node


def _direction(metric: str, given: bool | None) -> bool:
    if given is not None:
        return bool(given)
    name = re.sub(r"[^a-z0-9]+", "_", metric.lower())
    if name.startswith("neg_"):  # scikit-learn은 손실에 음수를 붙여 클수록 좋게 만든다
        return True
    up, down = bool(_HIGHER.search(name)), bool(_LOWER.search(name))
    if up == down:
        raise OntologyError(f"{metric}은(는) 클수록 좋은지 알 수 없습니다. higher_is_better를 True나 False로 정해 주세요")
    return up


def _positive(name: str, v: Any) -> int | None:
    if v is None:
        return None
    if isinstance(v, bool) or int(v) != v or v <= 0:
        raise OntologyError(f"{name}은(는) 1 이상의 정수여야 합니다")
    return int(v)


def _floats(name: str, values: Any) -> list[float]:
    if isinstance(values, (int, float)) or getattr(values, "ndim", None) == 0:
        values = [values]
    try:
        return [float(v) for v in values]
    except (TypeError, ValueError) as exc:
        raise OntologyError(f"{name}은(는) 숫자 목록이어야 합니다") from exc


def _parts(combines: Sequence[str], parent: str | None, load: Callable[[str], tuple[Node, Node]]) -> list[tuple[Node, Node]]:
    """합칠 실험을 읽는다. 평균이 가장 좋은 것이 맨 앞에 온다. 점수가 없는 실험은 뒤로 간다."""
    if parent:
        raise OntologyError("parent와 combines는 함께 쓸 수 없습니다. 합친 실험은 combines만 주세요. 기준은 가장 좋은 재료로 정해집니다")
    if isinstance(combines, str) or len(ids := list(dict.fromkeys(combines))) < 2:
        raise OntologyError("combines에는 서로 다른 실험 id를 둘 이상 넣어야 합니다. 하나에서 이어진 실험이면 parent를 쓰세요")
    parts = [load(i) for i in ids]
    kinds = {(r.data["metric"], r.data["higher_is_better"]) for _, r in parts if r.data.get("metric")}
    if len(kinds) > 1:
        raise OntologyError("합칠 실험들의 지표가 다릅니다: " + ", ".join(f"{e.id} {r.data.get('metric', '없음')}" for e, r in parts))
    sign = -1 if any(not higher for _, higher in kinds) else 1
    return sorted(parts, key=lambda p: -sign * p[1].data["mean"] if p[1].data["status"] == "completed" else math.inf)


def _against(result: Mapping[str, Any], exp: Node, res: Node, margin: float) -> dict[str, Any]:
    c = contrast(result, res.data)
    out: dict[str, Any] = {"id": exp.id}
    if c.diff is not None:
        out["diff"] = tidy(c.diff)
    if c.ci:
        out |= {"ci": [tidy(x) for x in c.ci], "outcome": outcome(c.better, margin)}
    else:
        out["why_no_ci"] = c.why_no_ci
    return out


def against_text(c: Mapping[str, Any]) -> str:
    """재료 실험 하나와의 비교 한 토막."""
    if "diff" not in c:
        return f"{c['id']} 비교할 점수 없음"
    return f"{c['id']}보다 {num(c['diff'], True)} ({OUTCOMES[c['outcome']] if 'outcome' in c else '구간 없음'})"


def check_features(store: OntologyStore, dataset: str, adds: Sequence[str] | None, removes: Sequence[str] | None) -> list[tuple[str, str]]:
    """실험이 넣거나 뺀 피처. [(관계, 피처 id)]"""
    out = [(rel, i) for rel, ids in (("adds", adds), ("removes", removes)) for i in dict.fromkeys([ids] if isinstance(ids, str) else ids or ())]
    for _, i in out:
        if (n := _get(store, i, "feature", "피처")).data["dataset"] != dataset:
            raise OntologyError(f"피처 {i}은(는) 다른 데이터({n.data['dataset']})의 피처입니다")
    if both := {i for _, i in out if sum(i == j for _, j in out) > 1}:
        raise OntologyError(f"{', '.join(sorted(both))}을(를) 넣으면서 뺄 수는 없습니다")
    return out


def record_experiment(
    store: OntologyStore,
    *,
    dataset: str,
    config: Mapping[str, Any],
    metric: str | None = None,
    scores: float | Sequence[float] | None = None,
    seeds: Sequence[int] | None = None,
    train_scores: float | Sequence[float] | None = None,
    other_metrics: Mapping[str, float] | None = None,
    error: str | None = None,
    finding: str | None = None,
    parent: str | None = None,
    combines: Sequence[str] | None = None,
    links: Mapping[str, Sequence[str]] | None = None,
    adds: Sequence[str] | None = None,
    removes: Sequence[str] | None = None,
    hypothesis: str | None = None,
    proposal: str | None = None,
    title: str | None = None,
    note: str = "",
    higher_is_better: bool | None = None,
    margin: float | None = None,
    n_train: int | None = None,
    n_test: int | None = None,
    split: str | None = None,
    structure: Sequence[Mapping[str, Any]] | None = None,
    code: Mapping[str, Any] | None = None,
    source: str = "code",
    recorder: str = "mlgraph.log",
) -> dict[str, Any]:
    """실험을 저장하고 {id, text, warnings, duplicate}를 돌려준다. 무엇이든 틀리면 아무것도 남지 않는다.

    combines에 실험을 둘 이상 주면 그 결과를 합친 실험이다. 모두와 비교하고, 평균이 가장 좋은 재료를 앞 실험으로 삼아 판정한다.
    finding은 데이터 분석이나 점검처럼 점수를 내지 않은 실험에서 알게 된 것이다. scores 대신 준다.
    links는 {"motivated_by": ["exp-001"]}처럼 점수를 비교하지 않는 연결이다. 종류는 LINKS에 있다.
    adds와 removes는 앞 실험에 견주어 새로 넣거나 뺀 피처의 id다. 피처의 효과는 이 실험의 결과에서 계산한다.
    """
    dataset = str(dataset).strip()
    if not dataset:
        raise OntologyError("dataset 이름이 필요합니다")
    if not isinstance(config, Mapping):
        raise OntologyError("config는 설정 이름과 값의 dict여야 합니다")
    if sum(x is not None for x in (scores, error, finding)) != 1:
        raise OntologyError("scores, error, finding 중 하나만 주세요. 실패한 실험은 error에 이유를, 점수를 내지 않은 실험은 finding에 알게 된 것을 적습니다")
    if finding is not None:
        if not (finding := str(finding).strip()):
            raise OntologyError("finding에 이 실험에서 알게 된 것을 적어 주세요")
        if seeds is not None or train_scores is not None:
            raise OntologyError("점수가 없는 실험에는 seeds나 train_scores를 줄 수 없습니다")
    if source not in SOURCES:
        raise OntologyError(f"모르는 기록 방식: {source}")
    config, warnings = flatten(config), []
    layers = [check_layer(dict(x)) for x in structure] if structure else None

    with store.transaction():
        def load(node_id: str) -> tuple[Node, Node]:
            exp = _get(store, node_id, "experiment", "앞 실험")
            if exp.data["dataset"] != dataset:
                raise OntologyError(f"앞 실험 {node_id}은(는) 다른 데이터({exp.data['dataset']})의 실험입니다")
            return exp, store.get(store.one(node_id, "produced"))

        parts = _parts(combines, parent, load) if combines is not None else []
        base = parts[0] if parts else load(parent) if parent else None
        parent = base[0].id if base else None
        parents = [e.id for e, _ in parts] or ([parent] if parent else [])
        old = base[1].data if base else {}
        metric = str(metric or old.get("metric") or "").strip()
        if not metric and finding is None:
            raise OntologyError("metric(점수 이름)이 필요합니다")
        if metric and old.get("metric") not in (None, metric):
            raise OntologyError(f"앞 실험의 지표는 {old['metric']}입니다. 같은 지표로 기록해야 비교할 수 있습니다")
        if hypothesis:
            hyp = _get(store, hypothesis, "hypothesis", "가설")
        if proposal:
            _get(store, proposal, "proposal", "제안")
        used = check_features(store, dataset, adds, removes)

        def inherit(name: str, given: Any, default: Any = None) -> Any:
            return given if given is not None else old.get(name, default)

        higher = _direction(metric, inherit("higher_is_better", higher_is_better)) if metric else None
        if metric and "higher_is_better" in old and higher != old["higher_is_better"]:
            raise OntologyError(f"앞 실험에서는 {metric}이(가) {'클' if not higher else '작을'}수록 좋다고 기록했습니다")
        margin = float(inherit("margin", margin, 0.0))
        if not (math.isfinite(margin) and margin >= 0):
            raise OntologyError("margin은 0 이상의 숫자여야 합니다")
        split = inherit("split", split, "resampled")
        if split not in ("resampled", "fixed"):
            raise OntologyError("split은 resampled(시드마다 다시 나눔)나 fixed(시험 데이터 고정)여야 합니다")
        result: dict[str, Any] = {
            **({"metric": metric, "higher_is_better": higher} if metric else {}), "margin": margin, "split": split,
            "n_train": _positive("n_train", inherit("n_train", n_train)),
            "n_test": _positive("n_test", inherit("n_test", n_test)),
        }

        values = _floats("scores", scores) if scores is not None else []
        if scores is not None:
            if not values:
                raise OntologyError("scores가 비어 있습니다")
            if seeds is not None:
                seeds = [int(s) for s in seeds]
                if len(seeds) != len(values) or len(set(seeds)) != len(seeds):
                    raise OntologyError("seeds는 점수마다 하나씩, 겹치지 않게 주세요")
            if bad := [i for i, v in enumerate(values) if not math.isfinite(v)]:
                error = f"점수가 숫자가 아닙니다: {seeds[bad[0]] if seeds else bad[0] + 1}번 {'시드' if seeds else '점수'}에서 {values[bad[0]]}"

        if other_metrics and error is None:
            result["other_metrics"] = {str(k): _floats(str(k), v)[0] for k, v in other_metrics.items()}
            if not all(map(math.isfinite, result["other_metrics"].values())):
                raise OntologyError("other_metrics에 숫자가 아닌 값이 있습니다")

        gap = Contrast()
        if finding is not None:
            result |= {"status": "unscored", "outcome": "unscored", "finding": finding}
            text = f"{OUTCOMES['unscored']}. 알게 된 것: {finding}"
        elif error is not None:
            error = str(error).strip()[:2000] or "이유를 적지 않은 실패"
            result |= {"status": "failed", "outcome": "failed", "error": error}
            text = f"{OUTCOMES['failed']}. 점수가 없다. 오류: {error}"
        else:
            result |= {"status": "completed", "scores": values, "n_seeds": len(values), "outcome": "baseline",
                       "mean": tidy(float(np.mean(values))),
                       "std": tidy(float(np.std(values, ddof=1))) if len(values) > 1 else None}
            if seeds is not None:
                result["seeds"] = seeds
            if train_scores is not None:
                train = _floats("train_scores", train_scores)
                if train and all(map(math.isfinite, train)):
                    result["train_mean"] = tidy(float(np.mean(train)))
            text = f"{metric} {num(result['mean'])}"
            text += f" ± {num(result['std'])} ({len(values)}회 반복)" if len(values) > 1 else " (1회)"
            text += f", 학습 점수 {num(result['train_mean'])}." if "train_mean" in result else "."
            if base:
                gap = contrast(result, old)
                result["outcome"] = outcome(gap.better, margin) if gap.better else "unclear"
                if gap.diff is None:
                    result["outcome"] = "baseline"
                    text += f" 앞 실험 {parent}" + ("이(가) 실패해서 비교할 점수가 없다." if old["status"] == "failed" else "에 점수가 없어 비교하지 못했다.")
                else:
                    result["diff"] = tidy(gap.diff)
                    text += f" {parent}보다 {num(gap.diff, True)}"
                    if gap.ci:
                        result["ci"] = [tidy(x) for x in gap.ci]
                        text += f" (95% 구간 {num(gap.ci[0], True)} ~ {num(gap.ci[1], True)}). {OUTCOMES[result['outcome']]}."
                    else:
                        result["why_no_ci"] = gap.why_no_ci
                        text += f". 우연인지 가릴 수 없다: {gap.why_no_ci}."
                        warnings.append(f"신뢰구간을 만들지 못했습니다: {gap.why_no_ci}")
                if parts:
                    text = text.replace(f" {parent}보다", f" 합친 실험 중 가장 좋은 {parent}보다", 1)
                    result["combined"] = [_against(result, e, r, margin) for e, r in parts]
                    text += " 나머지: " + ", ".join(map(against_text, result["combined"][1:])) + "."
            else:
                text += f" {OUTCOMES['baseline']}."

        if parts:
            changes = [{"param": COMBINES, "before": None, "after": parents}]
            if any(e.data["config"] == config for e, _ in parts):
                warnings.append("재료 실험 하나와 설정이 같습니다. 다수결이나 평균처럼 합친 방법을 config에 적어야 다음에 다시 만들 수 있습니다")
            for status, why in (("failed", "실패한"), ("unscored", "점수가 없는")):
                if out := [e.id for e, r in parts if r.data["status"] == status]:
                    warnings.append(f"{', '.join(out)}은(는) {why} 실험이라 비교에서 뺐습니다")
        else:
            changes = config_changes(base[0].data["config"], config) if base else []
        if base and not changes:
            warnings.append("앞 실험과 설정이 같습니다. 데이터나 코드를 바꿨다면 config에 적어야 무엇을 바꿨는지 남습니다")
        if len(changes) > 1:
            warnings.append(f"설정 {len(changes)}개를 한꺼번에 바꿨습니다. 어느 것 때문인지는 이 실험만으로 알 수 없습니다")
        if not parent and finding is None and store.db.execute("SELECT 1 FROM nodes WHERE kind = 'experiment' AND json_extract(data, '$.dataset') = ?",
                                           (dataset,)).fetchone():
            warnings.append("앞 실험(parent)을 정하지 않아 비교 없이 저장했습니다")
        if used and not parent:
            warnings.append("앞 실험(parent)이 없어 피처의 효과를 알 수 없습니다. 피처를 넣기 전 실험을 parent로 주세요")
        elif len(used) > 1:
            warnings.append(f"피처 {len(used)}개를 함께 바꿔 어느 쪽의 효과인지 알 수 없습니다")
        if margin == 0 and not base and values and error is None:
            warnings.append("의미 있는 차이의 크기(margin)가 0입니다. 정해 두면 작은 차이를 '차이 없음'으로 가릅니다")

        # 같은 기록을 두 번 보내면 새로 만들지 않는다.
        for row in store.db.execute(
                "SELECT e.id, e.data AS exp, r.data AS res FROM nodes e JOIN edges p ON p.src = e.id AND p.rel = 'produced'"
                " JOIN nodes r ON r.id = p.dst WHERE json_extract(e.data, '$.dataset') = ?", (dataset,)):
            exp, res = json.loads(row["exp"]), json.loads(row["res"])
            if exp["config"] == config and exp.get("source") == source and set(store.out(row["id"], "compared_to")) == set(parents) and \
                    store.one(row["id"], "tests") == hypothesis and all(res.get(k) == result.get(k) for k in ("metric", "scores", "seeds", "error", "finding")):
                return {"id": row["id"], "text": text, "duplicate": True, "warnings": ["이미 같은 기록이 있어 새로 만들지 않았습니다"
                        + (". 피처는 link_feature로 이으세요" if any(not store.edges(row["id"], rel, i) for rel, i in used) else "")]}

        exp_id = next_id(store, "exp", 3)
        if not title:
            title = f"{dataset}: " + (", ".join(change_title(c) for c in changes[:3]) or ("설정 그대로" if base else finding.splitlines()[0][:60] if finding else "기준"))
            title += f" 외 {len(changes) - 3}개" if len(changes) > 3 else ""
        data = {"dataset": dataset, "config": config, "source": source}
        data |= {k: v for k, v in (("structure", layers), ("code", dict(code) if code else None)) if v}
        store.add_node(Node(exp_id, "experiment", title, note.strip(), "measured", recorder, data, dataset))
        store.add_node(Node(f"r-{exp_id}", "result", f"{exp_id} 결과", text, "measured", recorder, result, dataset))
        store.add_edge(Edge(exp_id, "produced", f"r-{exp_id}", "measured", recorder))
        for p in parents:  # 판정에 쓴 실험이 첫 번째다. 하나만 읽는 곳도 같은 기준을 보게 된다
            store.add_edge(Edge(exp_id, "compared_to", p, "measured", recorder))
        for i, c in enumerate(changes, 1):
            cid = f"c-{exp_id}" + (f"-{i}" if len(changes) > 1 else "")
            store.add_node(Node(cid, "change", change_title(c), "", "measured", recorder, c, dataset))
            store.add_edge(Edge(exp_id, "applies", cid, "measured", recorder))
        if hypothesis:
            judged = verdict(hyp.data["expect"], gap.better, margin) if gap.better else "inconclusive"
            store.add_edge(Edge(exp_id, "tests", hypothesis, hyp.provenance, recorder))
            store.add_edge(Edge(f"r-{exp_id}", judged, hypothesis, "rule", JUDGE, {"label": VERDICTS[judged]}))
            text += f" 가설 '{hyp.title}': {VERDICTS[judged]}."
        if proposal:
            store.add_edge(Edge(proposal, "leads_to", exp_id, "measured", recorder))
        for rel, feature in used:
            store.add_edge(Edge(exp_id, rel, feature, "measured" if source == "code" else "llm", recorder))
        for kind, targets in (links or {}).items():
            for target in [targets] if isinstance(targets, str) else targets:
                add_link(store, exp_id, kind, target, "", "measured" if source == "code" else "llm", recorder)
    return {"id": exp_id, "text": text, "warnings": warnings, "duplicate": False}


def _link_kind(kind: str) -> str:
    if kind not in LINKS:
        raise OntologyError(f"연결 종류 '{kind}'이(가) 없습니다. 있는 것: {', '.join(f'{k}({v})' for k, v in LINKS.items())}")
    return kind


def add_link(store: OntologyStore, experiment: str, kind: str, target: str, note: str = "",
             provenance: str = "llm", author: str = "AI") -> bool:
    """experiment가 앞선 target과 어떻게 이어지는지 남긴다. 점수를 비교하지 않으므로 데이터가 달라도 된다. 이미 있으면 False."""
    _link_kind(kind)
    if experiment == target:
        raise OntologyError("실험을 자기 자신과 이을 수 없습니다")
    with store.transaction():
        for i in (experiment, target):
            _get(store, i, "experiment", "실험")
        if store.edges(experiment, kind, target):
            return False
        store.add_edge(Edge(experiment, kind, target, provenance, author, {"note": note.strip()} if note.strip() else {}))
    return True


def remove_link(store: OntologyStore, experiment: str, kind: str, target: str) -> None:
    """잘못 이은 연결을 지운다. 피처를 넣거나 뺐다는 연결도 지울 수 있다. 비교에 쓴 앞 실험은 결과의 일부라 지울 수 없다. 사람이 명령줄에서만 쓴다."""
    with store.transaction():
        if not store.edges(experiment, kind if kind in ("adds", "removes") else _link_kind(kind), target):
            raise OntologyError(f"{experiment}에서 {target}(으)로 가는 {RELATIONS[kind][0]} 연결이 없습니다")
        store.db.execute("DELETE FROM edges WHERE src = ? AND rel = ? AND dst = ?", (experiment, kind, target))


def add_hypothesis(store: OntologyStore, title: str, expect: str, why: str = "", assumptions: Sequence[str] = (),
                   provenance: str = "human", author: str = "사용자") -> tuple[str, bool]:
    """(가설 id, 새로 만들었는지). 같은 문장이 있으면 그것을 쓴다."""
    title = title.strip()
    if expect not in EXPECT:
        raise OntologyError(f"expect는 {', '.join(EXPECT)} 중 하나여야 합니다")

    def same(kind: str, text: str) -> Node | None:
        return next((n for n in store.nodes(kind) if n.title == text), None)

    with store.transaction():
        if found := same("hypothesis", title):
            if found.data.get("expect") != expect:
                raise OntologyError(f"같은 문장의 가설 {found.id}이(가) 다른 예상({found.data.get('expect')})으로 있습니다")
            return found.id, False
        hid = next_id(store, "hyp")
        store.add_node(Node(hid, "hypothesis", title, why.strip(), provenance, author, {"expect": expect}))
        for text in dict.fromkeys(a.strip() for a in assumptions if a.strip()):
            if not (a := same("assumption", text)):
                a = Node(next_id(store, "asm"), "assumption", text, "", provenance, author)
                store.add_node(a)
            store.add_edge(Edge(hid, "assumes", a.id, provenance, author))
    return hid, True


def add_lesson(store: OntologyStore, text: str, evidence: Sequence[str], about: str | None = None, detail: str = "",
               provenance: str = "llm", author: str = "AI", data: Mapping[str, Any] | None = None) -> tuple[str, str | None]:
    """(결론 id, 대체한 이전 결론 id). AI의 새 결론은 같은 가설에 대한 AI의 이전 결론을 대체한다. 사람의 말은 대체하지 않는다."""
    with store.transaction():
        for e in evidence:
            _get(store, e, "experiment", "근거 실험")
        old = None
        if about:
            _get(store, about, "hypothesis", "가설")
            if provenance != "human":
                linked = set(store.into(about, "about"))
                old = next((n.id for n in reversed(store.nodes("lesson")) if n.id in linked and n.provenance != "human"), None)
        lid = next_id(store, "les")
        store.add_claim(Node(lid, "lesson", text.strip(), detail.strip(), provenance, author, dict(data or {})), evidence, about, old)
    return lid, old


@dataclass(frozen=True)
class Decision:
    """사용자가 실험 하나를 보고 정한 것. 사용자의 의견과 같은 노드에 표시만 달고, 이어서 할 실험은 제안으로 둔다."""

    node: Node
    experiment: str
    next: Node | None = None
    run: str | None = None  # 이어서 한 실험

    def __str__(self) -> str:
        after = f" → 다음 실험 {self.next.id} {self.next.title} ({f'{self.run}에서 함' if self.run else '아직 안 함'})" if self.next else ""
        return f"{self.node.id} {self.experiment}을(를) 보고: {self.node.title}{after}"


def is_decision(n: Node) -> bool:
    return n.kind == "lesson" and "decides" in n.data


def decisions(store: OntologyStore) -> list[Decision]:
    out = []
    for n in filter(is_decision, store.nodes("lesson")):
        pid = store.one(n.id, "leads_to")
        out.append(Decision(n, n.data["decides"], store.get(pid) if pid else None, store.one(pid, "leads_to") if pid else None))
    return out


def add_decision(store: OntologyStore, experiment: str, text: str, then: str = "", proposal: str | None = None, author: str = "사용자") -> tuple[str, str | None]:
    """(결정 id, 이어질 제안 id). then은 새로 할 실험이고, proposal은 이미 있는 제안을 하기로 했을 때 준다."""
    text, then = " ".join(text.split()), " ".join(then.split())
    if not text:
        raise OntologyError("정한 것을 적어 주세요")
    if then and proposal:
        raise OntologyError("next와 proposal은 하나만 주세요. 이미 있는 제안이면 proposal입니다")
    with store.transaction():
        _get(store, experiment, "experiment", "실험")
        if proposal:
            _get(store, proposal, "proposal", "제안")
            if done := store.one(proposal, "leads_to"):
                raise OntologyError(f"{proposal}은(는) 이미 {done}에서 했습니다")
        same = next((d for d in decisions(store) if d.experiment == experiment and d.node.title == text), None)
        if same and (same.next or not (then or proposal)):
            return same.node.id, same.next.id if same.next else None
        did = same.node.id if same else add_lesson(store, text, [experiment], provenance="human", author=author, data={"decides": experiment})[0]
        pid = add_proposal(store, then, text, [experiment], provenance="human", author=author) if then else proposal
        if pid:
            store.add_edge(Edge(did, "leads_to", pid, "human", author, {"made": True} if then else {}))
            choose(store, pid, "go", choices(store).get(pid, ("", ""))[1])
    return did, pid


def is_note(n: Node) -> bool:
    """실험 하나의 해석이나 데이터의 요약. 결론과 같은 노드에 표시만 달아 저장하므로 스키마는 그대로다."""
    return "interprets" in n.data or "sums" in n.data


def interpretations(store: OntologyStore, current_only: bool = True) -> dict[str, list[Node]]:
    """{실험 id: 그 실험의 해석}. 실험마다 현재 해석은 하나다."""
    out: dict[str, list[Node]] = {}
    for n in store.nodes("lesson", current_only):
        if exp := n.data.get("interprets"):
            out.setdefault(exp, []).append(n)
    return out


def add_interpretation(store: OntologyStore, experiment: str, summary: str, detail: str,
                       provenance: str = "llm", author: str = "AI") -> tuple[str, str | None]:
    """실험 하나의 결과를 풀이한 글. (해석 id, 대체한 이전 해석 id). 실험마다 현재 해석은 하나다."""
    summary, detail = " ".join(summary.split()), detail.strip()
    if not summary or not detail:
        raise OntologyError("한 줄 해석(summary)과 자세한 해석(detail)이 모두 필요합니다")
    with store.transaction():
        _get(store, experiment, "experiment", "실험")
        old = next((n.id for n in interpretations(store).get(experiment, [])), None)
        iid = next_id(store, "int")
        store.add_claim(Node(iid, "lesson", summary, detail, provenance, author, {"interprets": experiment}), [experiment], None, old)
    return iid, old


PARTS = {"helped": "오른 것", "hurt": "떨어진 것", "no_effect": "효과 없던 것", "unknown": "아직 모르는 것"}


def summaries(store: OntologyStore) -> dict[str, Node]:
    """{데이터 이름: 현재 요약}."""
    return {n.data["sums"]: n for n in store.nodes("lesson") if "sums" in n.data}


def unseen(store: OntologyStore, summary: Node) -> list[str]:
    """요약을 쓴 뒤에 기록된 실험."""
    return [n.id for n in store.nodes("experiment") if n.data["dataset"] == summary.data["sums"] and n.id not in summary.data["seen"]]


def add_summary(store: OntologyStore, dataset: str, parts: Mapping[str, str], provenance: str = "llm", author: str = "AI") -> tuple[str, str | None]:
    """데이터 하나의 실험 전체를 네 칸으로 요약한다. (요약 id, 대체한 이전 요약 id)."""
    parts = {k: " ".join(str(parts.get(k) or "").split()) for k in PARTS}
    if not any(parts.values()):
        raise OntologyError("요약 내용이 필요합니다")
    with store.transaction():
        known = [n.id for n in store.nodes("experiment") if n.data["dataset"] == dataset]
        if not known:
            names = sorted({n.data["dataset"] for n in store.nodes("experiment")})
            raise OntologyError(f"데이터 '{dataset}'의 실험이 없습니다. 있는 것: {', '.join(names) or '없음'}")
        cited = list(dict.fromkeys(re.findall(r"\bexp-\d+", " ".join(parts.values()))))
        if bad := [i for i in cited if i not in known]:
            raise OntologyError(f"{', '.join(bad)}은(는) 이 데이터의 실험이 아닙니다")
        old = summaries(store).get(dataset)
        sid = next_id(store, "sum")
        store.add_claim(Node(sid, "lesson", f"{dataset} 요약", "", provenance, author, {"sums": dataset, "parts": parts, "seen": known}),
                        cited or known[-1:], None, old.id if old else None)
    return sid, old.id if old else None


CHOICES = {"go": "실행하기로 함", "drop": "보류함"}


def choices(store: OntologyStore) -> dict[str, tuple[str, str]]:
    """{제안이나 피처 id: (go나 drop이나 빈 글, 사용자가 붙인 말)}. 둘은 고칠 수 없는 노드라 고른 것만 따로 둔다."""
    if not store.db.execute("SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'choices'").fetchone():
        return {}
    return {r["proposal"]: (r["value"], r["note"]) for r in store.db.execute("SELECT * FROM choices")}


def choose(store: OntologyStore, proposal: str, value: str, note: str = "") -> None:
    if value not in ("", *CHOICES):
        raise OntologyError("go, drop, 빈 글 중 하나여야 합니다")
    with store.transaction():
        _get(store, proposal, "feature" if proposal.startswith("feat-") else "proposal", "제안")
        store.db.execute("CREATE TABLE IF NOT EXISTS choices (proposal TEXT PRIMARY KEY REFERENCES nodes(id) ON DELETE CASCADE,"
                         " value TEXT NOT NULL, note TEXT NOT NULL)")
        store.db.execute("INSERT OR REPLACE INTO choices VALUES (?, ?, ?)", (proposal, value, note.strip()))


def add_proposal(store: OntologyStore, title: str, why: str, evidence: Sequence[str], lesson: str | None = None,
                 priority: int = 3, provenance: str = "llm", author: str = "AI", combines: Sequence[str] | None = None, direction: str | None = None) -> str:
    """combines는 결과를 합쳐 보자는 제안의 재료 실험이다. direction은 directions.AREAS의 이름이다."""
    if direction and direction not in AREAS:
        raise OntologyError(f"방향 '{direction}'이(가) 없습니다. 있는 것: {', '.join(AREAS)}")
    direction = direction or ("ensemble" if combines else None)
    if combines and (len(set(combines)) < 2 or not set(combines) <= set(evidence)):
        raise OntologyError("합칠 실험은 둘 이상이고 모두 근거에 들어 있어야 합니다")
    with store.transaction():
        for e in evidence:
            _get(store, e, "experiment", "근거 실험")
        if lesson:
            if is_note(_get(store, lesson, "lesson", "결론")):
                raise OntologyError(f"{lesson}은(는) 해석이나 요약입니다. lesson에는 결론 id를 주고, 실험은 evidence에 넣으세요")
        pid = next_id(store, "prop")
        store.add_claim(Node(pid, "proposal", title.strip(), why.strip(), provenance, author, {"priority": priority} | ({"combines": list(combines)} if combines else {}) | ({"direction": direction} if direction else {})), evidence)
        if lesson:
            store.add_edge(Edge(lesson, "leads_to", pid, provenance, author))
    return pid


def remove(store: OntologyStore, node_id: str) -> list[str]:
    """잘못 넣은 기록을 지운다. 다른 기록이 기대고 있으면 지우지 않는다. 사람이 명령줄에서만 쓴다."""
    with store.transaction():
        try:
            node = store.get(node_id)
        except KeyError:
            raise OntologyError(f"{node_id}이(가) 기록에 없습니다") from None
        if node.kind in ("result", "change", "assumption"):
            raise OntologyError("실험, 가설, 해석, 결론, 제안, 발견, 피처만 지울 수 있습니다")
        ids = [node_id]
        if node.kind == "experiment":
            ids += store.out(node_id, "produced") + store.out(node_id, "applies")
            ids += [n.id for n in interpretations(store, current_only=False).get(node_id, [])]  # 해석은 실험 없이 뜻이 없다
        if is_decision(node):  # 결정하면서 함께 만든 다음 실험은 아직 안 했으면 같이 지운다
            ids += [e.dst for e in store.edges(node_id, "leads_to") if e.data.get("made") and not store.out(e.dst, "leads_to") and store.into(e.dst, "leads_to") == [node_id]]
        users = sorted({e.src for i in ids for e in store.edges(dst=i) if e.src not in ids and not (e.rel == "leads_to" and is_decision(store.get(e.src)))})
        if users:
            how = f"mlgraph unlink {users[0]} {store.edges(users[0], dst=node_id)[0].rel} {node_id}처럼 연결부터 끊으세요" if node.kind == "feature" else "그 기록부터 지우세요"
            raise OntologyError(f"{', '.join(users)}이(가) {node_id}에 기대고 있어 지울 수 없습니다. {how}")
        store.db.execute("PRAGMA defer_foreign_keys = ON")
        marks = ", ".join("?" * len(ids))
        store.db.execute(f"DELETE FROM nodes WHERE id IN ({marks})", ids)
        store.db.execute(f"DELETE FROM edges WHERE src IN ({marks}) OR dst IN ({marks})", ids * 2)
    return ids
