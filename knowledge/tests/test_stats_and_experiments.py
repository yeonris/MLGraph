import math

import numpy as np
import pytest

from mlgraph_knowledge.experiments import HYPOTHESES, SPECS, run_seed
from mlgraph_knowledge.stats import Comparison, compare, outcome, verdict


def test_corrected_interval_matches_hand_calculation():
    d = [0.01, 0.03, 0.02, 0.04]
    c = compare([0.5 + x for x in d], [0.5] * 4, 0.25)
    half = 3.182446 * math.sqrt((1 / 4 + 0.25) * np.var(d, ddof=1))
    assert c.diff == pytest.approx(0.025)
    assert (c.low, c.high) == pytest.approx((0.025 - half, 0.025 + half), abs=1e-6)


@pytest.mark.parametrize("low, high, kind, improve, hurt, same", [
    (0.02, 0.05, "improved", "supports", "refutes", "refutes"),
    (-0.05, -0.02, "worsened", "refutes", "supports", "refutes"),
    (-0.004, 0.004, "equivalent", "refutes", "refutes", "supports"),
    (-0.03, 0.03, "unclear", "inconclusive", "inconclusive", "inconclusive"),
    (0.002, 0.008, "equivalent", "refutes", "refutes", "supports"),  # 0은 넘지만 의미 없는 크기
])
def test_verdicts(low, high, kind, improve, hurt, same):
    c = Comparison((low + high) / 2, low, high)
    assert outcome(c, 0.01) == kind
    assert [verdict(e, c, 0.01) for e in ("improve", "hurt", "same")] == [improve, hurt, same]


def test_plan_is_consistent():
    ids = [s.id for s in SPECS]
    assert 15 <= len(ids) <= 30 and len(set(ids)) == len(ids)
    for s in SPECS:
        assert (s.parent is None) == (s.hypothesis is None)
        if s.parent:
            assert ids.index(s.parent) < ids.index(s.id) and s.before != s.after
    assert {s.hypothesis for s in SPECS} - {None} == {h.id for h in HYPOTHESES}


def test_real_runs_are_repeatable_and_record_failures():
    by = {s.id: s for s in SPECS}
    assert run_seed(by["bc-02"], 3) == run_seed(by["bc-02"], 3)
    assert len({run_seed(by["bc-02"], s)["test"] for s in range(5)}) > 1
    assert "n_components=40" in run_seed(by["bc-09"], 0)["error"]


@pytest.mark.parametrize("spec", [s for s in SPECS if s.id != "bc-09"], ids=lambda s: s.id)
def test_only_the_planned_failure_fails(spec):
    """코드 실수로 생긴 오류가 '실패한 실험'으로 기록되지 않게 한다."""
    assert "error" not in run_seed(spec, 0)
