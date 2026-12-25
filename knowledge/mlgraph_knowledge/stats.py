"""반복 실험의 판정 규칙.

같은 데이터를 여러 번 다시 나누면 학습 집합이 서로 겹쳐서 보통의 t 검정은 편차를
작게 잡는다. Nadeau와 Bengio(2003)의 보정 분산 (1/n + 시험/학습) * s^2 을 쓴다.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
from scipy.stats import t as student_t


@dataclass(frozen=True)
class Comparison:
    diff: float
    low: float
    high: float


def compare(scores: list[float], base: list[float], test_train_ratio: float, confidence: float = 0.95) -> Comparison:
    """같은 시드끼리 짝지은 차이와 보정된 신뢰구간."""
    if len(scores) != len(base) or len(scores) < 2:
        raise ValueError("같은 시드로 2회 이상 반복한 점수가 필요합니다")
    d = np.asarray(scores) - np.asarray(base)
    half = student_t.ppf(0.5 + confidence / 2, len(d) - 1) * math.sqrt((1 / len(d) + test_train_ratio) * d.var(ddof=1))
    return Comparison(float(d.mean()), float(d.mean() - half), float(d.mean() + half))


def outcome(c: Comparison, margin: float) -> str:
    """기준보다 좋아졌는지. 가설과 무관한 사실 구분이다."""
    if -margin < c.low and c.high < margin:
        return "equivalent"
    if c.low > 0:
        return "improved"
    if c.high < 0:
        return "worsened"
    return "unclear"


def verdict(expect: str, c: Comparison, margin: float) -> str:
    """가설의 예상(improve, hurt, same)과 신뢰구간을 비교한다. margin보다 작은 차이는 의미 없는 크기로 본다."""
    if expect == "hurt":
        c, expect = Comparison(-c.diff, -c.high, -c.low), "improve"
    if expect == "improve":
        if c.high < margin:
            return "refutes"
        return "supports" if c.low > 0 else "inconclusive"
    if expect == "same":
        kind = outcome(c, margin)
        return {"equivalent": "supports", "unclear": "inconclusive"}.get(kind, "refutes")
    raise ValueError(expect)
