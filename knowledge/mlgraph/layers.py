"""모델에서 층 구조를 읽는다. scikit-learn 방식의 모델과 PyTorch 모듈은 자동, 나머지는 목록을 직접 준다.

층 하나는 {name, type, detail, in, out, params, calls, repeat, children} 가운데 아는 것만 담은 dict다.
calls는 한 번 계산하는 동안 불린 횟수(looped transformer처럼 같은 층을 여러 번 쓰는 경우),
repeat는 똑같은 층이 연달아 몇 개 있는지다.
"""

from __future__ import annotations

import inspect
import sys
from typing import Any

MAX_LAYERS = 400
KEYS = ("name", "type", "detail", "in", "out", "params", "calls", "repeat", "children")
_RUNTIME = {"random_state", "n_jobs", "verbose", "verbosity", "seed", "thread_count"}


def describe_model(model: Any, sample: Any = None) -> list[dict[str, Any]]:
    """sample은 PyTorch에서만 쓴다. 넣으면 실제로 한 번 계산해 층마다 입출력 크기와 불린 횟수를 적는다."""
    if isinstance(model, (list, tuple)):
        return [check_layer(m) for m in model]
    torch = sys.modules.get("torch")
    if torch is not None and isinstance(model, torch.nn.Module):
        tree = [_torch(torch, model, sample)]
    elif hasattr(model, "get_params") and not isinstance(model, type):
        tree = _sklearn("", model)
        tree = tree["children"] if hasattr(model, "steps") else [tree]
    else:
        raise TypeError(f"{type(model).__name__}의 구조는 자동으로 읽지 못합니다. "
                        '[{"name": ..., "type": ..., "in": ..., "out": ...}] 목록을 주세요')
    return _limit(tree)


def check_layer(layer: Any) -> dict[str, Any]:
    if not isinstance(layer, dict) or not str(layer.get("type") or "").strip():
        raise ValueError("층마다 type이 필요합니다")
    if extra := set(layer) - set(KEYS):
        raise ValueError(f"층에 쓸 수 없는 항목: {', '.join(sorted(map(str, extra)))}. 설명은 detail에 적으세요")
    out = {k: layer[k] for k in KEYS if layer.get(k) not in (None, "", [])}
    if "children" in out:
        out["children"] = [check_layer(c) for c in out["children"]]
    return out


def outline(layers: list[dict[str, Any]], depth: int = 0) -> list[str]:
    """들여쓴 글로 편다."""
    lines = []
    for x in layers:
        text = f"{x['name']}: {x['type']}" if x.get("name") else x["type"]
        if x.get("detail"):
            text += f"({x['detail']})"
        if "in" in x or "out" in x:
            text += f" {_size(x.get('in'))} → {_size(x.get('out'))}"
        if x.get("params"):
            text += f", 학습하는 값 {x['params']:,}개" if isinstance(x["params"], int) else f", 학습하는 값 {x['params']}"
        if x.get("repeat"):
            text += f", 같은 층 {x['repeat']}개"
        if x.get("calls"):
            text += f", {x['calls']}번 반복 계산"
        lines.append("  " * depth + text)
        lines += outline(x.get("children", []), depth + 1)
    return lines


def _size(v: Any) -> str:
    return "?" if v is None else "×".join(map(str, v)) if isinstance(v, (list, tuple)) else str(v)


def _count(layers: list[dict[str, Any]]) -> int:
    return sum(1 + _count(x.get("children", [])) for x in layers)


def _limit(layers: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """너무 크면 가장 깊은 단계부터 접는다."""

    def cut(xs: list[dict[str, Any]], depth: int) -> list[dict[str, Any]]:
        return [{**{k: v for k, v in x.items() if k != "children"},
                 **({"children": cut(x["children"], depth - 1)} if depth > 1 and x.get("children") else {})} for x in xs]

    for depth in range(30, 0, -1):
        if _count(layers) <= MAX_LAYERS:
            break
        layers = cut(layers, depth)
    return layers


# scikit-learn 방식 (XGBoost, LightGBM, CatBoost의 sklearn 클래스 포함) ---------------


def _text(v: Any) -> str:
    if callable(v):  # 함수의 repr에는 실행마다 바뀌는 주소가 들어간다
        return getattr(v, "__name__", type(v).__name__)
    text = f"{v:g}" if isinstance(v, float) else str(v)
    return text if len(text) <= 60 else text[:57] + "..."


def _changed(est: Any) -> dict[str, Any]:
    """기본값에서 바꾼 설정만."""
    params = est.get_params(deep=False)
    defaults = {k: p.default for k, p in inspect.signature(type(est).__init__).parameters.items()}
    out = {}
    for k, v in params.items():
        default = defaults.get(k, None)
        if k in _RUNTIME or v is None or hasattr(v, "get_params") or isinstance(v, (list, dict)) and not v:
            continue
        if k in ("steps", "transformers", "estimators", "transformer_list") or _text(v) == _text(default):
            continue
        out[k] = v
    return out


def _sklearn(name: str, est: Any) -> dict[str, Any]:
    node: dict[str, Any] = {"name": name, "type": type(est).__name__}
    notes = [f"{k}={_text(v)}" for k, v in _changed(est).items()]
    if (n := getattr(est, "n_features_in_", None)) is not None:
        node["in"] = int(n)
    children: list[dict[str, Any]] = []

    if hasattr(est, "steps"):
        steps = [(k, s) for k, s in est.steps if s is not None and not isinstance(s, str)]
        children = [_sklearn(k, s) for k, s in steps]
        for a, b in zip(children, children[1:]):
            if "in" in b:
                a["out"] = b["in"]
    elif hasattr(est, "transformers_"):
        for key, part, cols in est.transformers_:
            child = _sklearn(key, part) if hasattr(part, "get_params") else {"name": key, "type": str(part)}
            if hasattr(cols, "__len__") and not isinstance(cols, str):
                child["in"] = len(cols)
            children.append(child)
    elif hasattr(est, "coefs_"):  # 다층 신경망
        last = len(est.coefs_) - 1
        for i, (w, b) in enumerate(zip(est.coefs_, est.intercepts_)):
            act = est.out_activation_ if i == last else est.activation
            children.append({"name": f"{i + 1}층", "type": "Dense", "detail": act, "in": w.shape[0], "out": w.shape[1],
                             "params": int(w.size + b.size)})
        node["params"] = sum(c["params"] for c in children)
    else:
        # 다수결, 스태킹, FeatureUnion처럼 이름 붙은 모델을 나란히 둔 것
        parts = getattr(est, "named_estimators_", None) or getattr(est, "estimators", None) or getattr(est, "transformer_list", None)
        parts = parts.items() if hasattr(parts, "items") else parts if isinstance(parts, list) else []
        children = [_sklearn(p[0], p[1]) for p in parts if isinstance(p, tuple) and len(p) == 2 and hasattr(p[1], "get_params")]
        inner = {**est.get_params(deep=False), **{k: v for k, v in vars(est).items() if k.endswith("_")}}
        fitted = {"init_"} | {k[:-1] for k in inner if k.endswith("_")}  # init_은 부스팅의 시작값일 뿐이다
        for k, v in inner.items():  # 학습된 best_estimator_가 있으면 학습 전 estimator는 되풀이하지 않는다
            if hasattr(v, "get_params") and not isinstance(v, type) and k not in fitted and k != "le_" \
                    and not (k == "estimator" and "best_estimator_" in inner) \
                    and not (k == "estimator_" and "estimators_" in inner):
                children.append(_sklearn(k, v))
        if hasattr(est, "coef_") and hasattr(est.coef_, "size"):
            import numpy as np
            node["params"] = int(np.size(est.coef_) + np.size(getattr(est, "intercept_", 0)))
        trees = getattr(est, "estimators_", None)
        flat = list(trees.ravel()) if hasattr(trees, "ravel") else trees
        if isinstance(flat, list) and flat and hasattr(flat[0], "get_depth"):
            notes.append(f"트리 {len(flat)}개, 가장 깊은 트리 {max(t.get_depth() for t in flat)}단계")
    if (k := getattr(est, "n_components_", None)) is not None and "out" not in node:
        node["out"] = int(k)
    if notes:
        node["detail"] = ", ".join(notes)
    if children:
        node["children"] = children
    return {k: v for k, v in node.items() if v != ""}


# PyTorch ------------------------------------------------------------------------


def _first_tensor(torch: Any, x: Any) -> Any:
    if isinstance(x, torch.Tensor):
        return x
    if isinstance(x, dict):
        x = x.values()
    elif hasattr(x, "to_tuple"):
        x = x.to_tuple()
    elif not isinstance(x, (list, tuple)):
        return None
    return next((t for t in (_first_tensor(torch, v) for v in x) if t is not None), None)


def _torch(torch: Any, model: Any, sample: Any) -> dict[str, Any]:
    model = getattr(model, "_orig_mod", model)  # torch.compile로 감싼 모델
    seen: dict[Any, dict[str, Any]] = {}
    if sample is not None:
        head = _first_tensor(torch, sample)
        batch = head.shape[0] if head is not None and head.dim() else None

        def shape(x: Any) -> list[Any] | None:
            t = _first_tensor(torch, x)
            if t is None:
                return None
            dims: list[Any] = list(t.shape)
            return ["N", *dims[1:]] if dims and dims[0] == batch else dims

        def hook(module: Any, args: Any, kwargs: Any, output: Any) -> None:
            rec = seen.setdefault(module, {"calls": 0, "in": shape(args) or shape(kwargs), "out": shape(output)})
            rec["calls"] += 1

        modes = {m: m.training for m in model.modules()}
        hooks = [m.register_forward_hook(hook, with_kwargs=True) for m in model.modules()]
        try:
            model.eval()
            with torch.no_grad():
                if isinstance(sample, dict):
                    model(**sample)
                elif isinstance(sample, tuple):
                    model(*sample)
                else:
                    model(sample)
        finally:
            for h in hooks:
                h.remove()
            for m, training in modes.items():
                m.training = training

    def build(name: str, m: Any) -> dict[str, Any]:
        node: dict[str, Any] = {"name": name, "type": type(m).__name__, "detail": " ".join(m.extra_repr().split())}
        if rec := seen.get(m):
            node |= {"in": rec["in"], "out": rec["out"], "calls": rec["calls"] if rec["calls"] > 1 else None}
        node["params"] = sum(p.numel() for p in m.parameters())
        node["children"] = _merge([build(n, c) for n, c in m.named_children()])
        return {k: v for k, v in node.items() if v not in (None, "", [], 0)}

    return build("", model)


def _merge(children: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """이름만 다르고 내용이 같은 이웃 층을 하나로 묶는다."""

    def same(a: dict[str, Any], b: dict[str, Any]) -> bool:
        return {k: v for k, v in a.items() if k != "name"} == {k: v for k, v in b.items() if k != "name"}

    out: list[dict[str, Any]] = []
    for group in _runs(children, same):
        first = group[0]
        if len(group) > 1:
            first = {**first, "name": f"{first.get('name', '')}~{group[-1].get('name', '')}", "repeat": len(group)}
        out.append(first)
    return out


def _runs(xs: list[Any], same: Any) -> list[list[Any]]:
    groups: list[list[Any]] = []
    for x in xs:
        if groups and same(groups[-1][0], x):
            groups[-1].append(x)
        else:
            groups.append([x])
    return groups
