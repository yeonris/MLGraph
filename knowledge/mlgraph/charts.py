"""발견에 붙이는 차트. 그림이 아니라 요약한 숫자를 받아 화면이 그린다. 원본 데이터를 통째로 담지 않도록 크기를 제한한다."""

from __future__ import annotations

import math
from typing import Any, Mapping

from mlgraph_knowledge.store import OntologyError

TYPES = {
    "bar": "항목별 크기. x는 항목 이름, series는 1~3개",
    "dots": "항목마다 여러 값을 견줌. x는 항목 이름, series는 1~4개",
    "line": "차례대로 변하는 값. x는 숫자나 이름, series는 1~4개",
    "hist": "분포. x는 구간의 경계(막대보다 하나 많음), series의 y는 구간마다의 행 수, 1~3개",
    "heatmap": "두 축으로 나눈 값. x와 y는 이름, values는 y줄마다 x칸의 값, counts는 칸마다의 행 수(생략 가능)",
    "scatter": "점. series마다 x와 y",
}
HELP = ("{'type', 'caption', 'x', 'series': [{'name', 'y'}], 'x_label', 'y_label', 'log'}. caption은 무엇을 센 숫자인지와 단위(필수). log는 dots와 line에서 값이 여러 자릿수에 걸칠 때 true. 종류: "
        + "; ".join(f"{k}: {v}" for k, v in TYPES.items()) + ". 원본 행이 아니라 요약한 숫자를 넣는다")
_KEYS = {"type", "caption", "x", "y", "series", "values", "counts", "x_label", "y_label", "log"}


def _list(name: str, v: Any, most: int, least: int = 1) -> list[Any]:
    v = v.tolist() if hasattr(v, "tolist") else v
    if isinstance(v, (str, Mapping)) or not hasattr(v, "__iter__"):
        raise OntologyError(f"차트의 {name}은(는) 목록이어야 합니다")
    v = list(v)
    if not least <= len(v) <= most:
        raise OntologyError(f"차트의 {name}은(는) {least}개 이상 {most}개 이하여야 합니다. 지금은 {len(v)}개입니다. 많으면 요약하거나 중요한 것만 넣으세요")
    return v


def _num(name: str, v: Any, empty: bool = False) -> float | int | None:
    if empty and (v is None or isinstance(v, float) and math.isnan(v)):
        return None
    v = v.item() if hasattr(v, "item") else v
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v):
        raise OntologyError(f"차트의 {name}에 숫자가 아닌 값이 있습니다: {v}")
    return v if isinstance(v, int) else float(f"{v:.6g}")


def check_chart(chart: Mapping[str, Any]) -> dict[str, Any]:
    """그릴 수 있는 차트인지 보고 저장할 모양으로 정리한다."""
    kind = chart.get("type")
    if kind not in TYPES:
        raise OntologyError(f"차트 종류 '{kind}'이(가) 없습니다. {HELP}")
    if extra := set(chart) - _KEYS:
        raise OntologyError(f"차트에 모르는 항목이 있습니다: {', '.join(sorted(map(str, extra)))}. 쓸 수 있는 것: {', '.join(sorted(_KEYS))}")
    out: dict[str, Any] = {"type": kind, "caption": str(chart.get("caption") or "").strip()}
    if not out["caption"]:
        raise OntologyError("차트에 caption이 필요합니다. 무엇을 나타낸 숫자인지와 단위를 적으세요")
    out |= {k: str(chart[k]).strip() for k in ("x_label", "y_label") if str(chart.get(k) or "").strip()}
    names = lambda key, most: [str(v) for v in _list(key, chart.get(key, ()), most)]

    if kind == "heatmap":
        out |= {"x": names("x", 30), "y": names("y", 30)}
        for key in ("values", "counts"):
            if chart.get(key) is None and key == "counts":
                continue
            grid = [_list(key, row, 30) for row in _list(key, chart.get(key, ()), 30)]
            if len(grid) != len(out["y"]) or any(len(row) != len(out["x"]) for row in grid):
                raise OntologyError(f"차트의 {key}는 y {len(out['y'])}줄, x {len(out['x'])}칸이어야 합니다")
            out[key] = [[_num(key, v, True) for v in row] for row in grid]
        if all(v is None for row in out["values"] for v in row):
            raise OntologyError("차트의 values가 모두 비어 있습니다")
        return out

    series = [dict(s) for s in _list("series", chart.get("series", ()), 3 if kind in ("bar", "hist") else 4)]
    if len(series) > 1 and len({str(s.get("name") or "") for s in series} - {""}) < len(series):
        raise OntologyError("차트의 series가 여럿이면 서로 다른 name이 필요합니다")
    if kind == "scatter":
        left, out["series"] = 600, []
        for s in series:
            x, y = _list("x", s.get("x", ()), left), _list("y", s.get("y", ()), left)
            if len(x) != len(y):
                raise OntologyError("차트의 점마다 x와 y가 하나씩 있어야 합니다")
            left -= len(x)
            out["series"].append({"name": str(s.get("name") or ""), "x": [_num("x", v) for v in x], "y": [_num("y", v) for v in y]})
        return out

    if kind == "hist":
        out["x"] = [_num("x", v) for v in _list("x", chart.get("x", ()), 61, 2)]
        if any(b <= a for a, b in zip(out["x"], out["x"][1:])):
            raise OntologyError("차트의 x는 구간의 경계라 커지는 차례여야 합니다")
    elif kind == "line":
        x = _list("x", chart.get("x", ()), 200, 2)
        numeric = all(isinstance(v.item() if hasattr(v, "item") else v, (int, float)) and not isinstance(v, bool) for v in x)
        out["x"] = [_num("x", v) for v in x] if numeric else [str(v) for v in x]
        if numeric and any(b <= a for a, b in zip(out["x"], out["x"][1:])):
            raise OntologyError("차트의 x가 숫자면 커지는 차례여야 합니다")
    else:
        out["x"] = names("x", 40)
    need = len(out["x"]) - (kind == "hist")
    out["series"] = []
    for s in series:
        y = [_num("y", v, kind == "line") for v in _list("y", s.get("y", ()), 200)]
        if len(y) != need:
            raise OntologyError(f"차트의 y는 {need}개여야 합니다. {'경계 사이마다' if kind == 'hist' else 'x마다'} 하나입니다")
        out["series"].append({"name": str(s.get("name") or ""), "y": y})
    values = [v for s in out["series"] for v in s["y"] if v is not None]
    if not values:
        raise OntologyError("차트에 값이 없습니다")
    if kind == "hist" and min(values) < 0:
        raise OntologyError("차트의 행 수는 0보다 작을 수 없습니다")
    if chart.get("log"):
        if kind not in ("dots", "line") or min(values) <= 0:
            raise OntologyError("log는 값이 모두 0보다 큰 dots나 line에서만 쓸 수 있습니다")
        out["log"] = True
    return out


def numbers(chart: Mapping[str, Any], most: int = 40) -> str:
    """AI가 읽을 차트의 숫자. 길면 앞부분만."""
    head = f"{chart['type']}, {chart['caption']}"
    if chart["type"] == "heatmap":
        rows = [f"{y}: " + ", ".join(f"{x}={v}" for x, v in zip(chart["x"], row) if v is not None) for y, row in zip(chart["y"], chart["values"])]
        return "\n  ".join([head, *rows[:most]])
    rows = []
    for s in chart["series"]:
        x = s.get("x") or (chart["x"] if chart["type"] != "hist" else [f"{a}~{b}" for a, b in zip(chart["x"], chart["x"][1:])])
        rows.append((f"{s['name']}: " if s["name"] else "") + ", ".join(f"{a}={b}" for a, b in list(zip(x, s["y"]))[:most]) + (f" 외 {len(x) - most}개" if len(x) > most else ""))
    return "\n  ".join([head, *rows])
