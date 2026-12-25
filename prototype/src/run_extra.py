"""시안에 넣을 실험 4개를 실제로 돌려 records.json에 더한다. 다시 돌리면 같은 번호를 바꿔 쓴다.

knowledge 폴더에서: .venv/Scripts/python ../prototype/src/run_extra.py
판정 규칙은 실행 전에 정했다: 합친 실험은 재료가 된 실험 중 평균이 가장 높은 것보다 나아야 개선이다.
"""
import json, os, sys, warnings
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "1"); os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
import numpy as np
from sklearn.base import BaseEstimator, TransformerMixin
from sklearn.datasets import load_breast_cancer
from sklearn.ensemble import VotingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import f1_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from mlgraph_knowledge.experiments import ASSUMPTIONS, SPECS, _build
from mlgraph_knowledge.stats import compare, outcome, verdict

BY = {s.id: s for s in SPECS}
MARGIN = 0.01
VOTE = ("bc-08", "bc-15", "bc-18")


class DropCorrelated(TransformerMixin, BaseEstimator):
    """학습 행에서 앞쪽 열과 상관이 limit보다 높은 열을 뺀다."""
    def __init__(self, limit=0.9): self.limit = limit
    def fit(self, X, y=None):
        r = np.abs(np.corrcoef(X, rowvar=False)); keep = []
        for j in range(X.shape[1]):
            if all(r[j, k] <= self.limit for k in keep): keep.append(j)
        self.keep_ = keep
        return self
    def transform(self, X): return X[:, self.keep_]


def model(kind, seed):
    if kind == "drop": return make_pipeline(DropCorrelated(0.9), StandardScaler(), LogisticRegression(alpha=1.0, max_iter=5000))
    if kind == "vote": return VotingClassifier([(i, _build(BY[i], seed)) for i in VOTE], voting="hard")
    return _build(BY[kind], seed)


def one(job):
    kind, test, seed = job
    X, y = load_breast_cancer(return_X_y=True)
    Xa, Xb, ya, yb = train_test_split(X, y, test_size=test, random_state=seed, stratify=y)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore"); m = model(kind, seed).fit(Xa, ya)
    f = lambda a, b: round(float(f1_score(a, b, average="macro")), 6)
    return f(yb, m.predict(Xb)), f(ya, m.predict(Xa)), len(getattr(m[0], "keep_", [])) if kind == "drop" else 0, len(Xb), len(Xa)


if __name__ == "__main__":
    path = Path(__file__).parent / "records.json"; D = json.loads(path.read_text(encoding="utf-8"))
    jobs = {"check": ("bc-02", .2), "bc-21": ("bc-01", .4), "bc-22": ("bc-02", .4), "bc-23": ("drop", .2), "bc-24": ("vote", .2)}
    with ProcessPoolExecutor(max(1, (os.cpu_count() or 2) // 2)) as pool:
        out = list(pool.map(one, [(k, t, s) for k, t in jobs.values() for s in range(20)], chunksize=4))
    R = {k: out[i * 20:(i + 1) * 20] for i, k in enumerate(jobs)}; E = {e["id"]: e for e in D["E"]}
    assert [r[0] for r in R["check"]] == E["bc-02"]["s"], "이미 있는 bc-02와 점수가 다르다"
    cols = [r[2] for r in R["bc-23"]]; print("남은 열", sorted(set(cols)), cols)

    new = {
        "bc-21": dict(p="bc-01", h=None, expect=None, ch="분할: 80 / 20 → 60 / 40", cfg={"test_size": .4}),
        "bc-22": dict(p="bc-21", h="h-split", expect="improve", ch="표준화: 끔 → 켬", cfg={"test_size": .4, "scale": True}),
        "bc-23": dict(p="bc-02", h="h-drop", expect="same", ch="겹치는 열 제거: 끔 → 상관 0.9 초과", cfg={"scale": True, "drop": .9}),
        "bc-24": dict(p="bc-08", h="h-vote", expect="improve", ch="합치기: " + " + ".join(VOTE), cfg={"scale": True, "model": "vote"}),
    }
    H = [("h-split", "분할을 60 / 40으로 바꿔도 표준화하면 점수가 오른다", "시험 행이 늘어도 단위 차이 문제는 그대로라고 보았다.", ["a-units", "a-split"]),
         ("h-drop", "서로 겹치는 열을 빼도 점수가 유지된다", "상관이 높은 열은 같은 정보를 반복한다고 보았다.", ["a-redundant", "a-margin"]),
         ("h-vote", "서로 다른 모델을 합치면 가장 좋은 하나보다 낫다", "모델마다 틀리는 표본이 다르면 다수결이 실수를 덮는다고 보았다.", ["a-nonlinear", "a-defaults"])]
    ids = set(new) | {h[0] for h in H}; own = ids | {f"{a}-{b}" for a in "rc" for b in new} | {f"l-{h[0][2:]}-v1" for h in H}
    D["E"] = [e for e in D["E"] if e["id"] not in ids]; D["H"] = [h for h in D["H"] if h["id"] not in ids]
    D["N"] = [n for n in D["N"] if n[0] not in own]; D["X"] = [x for x in D["X"] if x[0] not in own and x[2] not in own]
    by = "prototype/run_extra.py"; ai = "claude-opus-5-6 (실험 설계)"; N, X = D["N"], D["X"]; word = {"supports": "지지", "refutes": "반박", "inconclusive": "판단 불가"}
    if not any(n[0] == "a-split" for n in N):
        N.append(["a-split", "assumption", ASSUMPTIONS["a-split"], "", "llm", ai])
    for i, t, why, a in H:
        D["H"].append(dict(id=i, t=t, why=why, a=a)); N.append([i, "hypothesis", t, why, "llm", ai]); X += [[i, "assumes", x, "llm"] for x in a]
    for i, n in new.items():
        s = [r[0] for r in R[i]]; base = E[n["p"]]; cfg = {**E["bc-01"]["cfg"], **n["cfg"]}; ratio = R[i][0][3] / R[i][0][4]
        e = dict(id=i, p=n["p"], h=n["h"], v=None, ch=n["ch"], cfg=cfg, s=s, m=round(float(np.mean(s)), 4), tr=round(float(np.mean([r[1] for r in R[i]])), 4), d=None, ci=None, o="rebase", err=None)
        if i == "bc-23": e["cols"] = [min(cols), max(cols)]
        if i == "bc-24":
            ps = sorted(VOTE, key=lambda v: -E[v]["m"]); e["p"], e["ps"] = ps[0], ps; base = E[ps[0]]
        if n["expect"]:
            c = compare(s, base["s"], ratio); e.update(d=round(c.diff, 4), ci=[round(c.low, 4), round(c.high, 4)], o=outcome(c, MARGIN), v=verdict(n["expect"], c, MARGIN))
        D["E"].append(e); E[i] = e
        N += [[i, "experiment", f"Breast Cancer: {n['ch']}", "", "measured", by], [f"r-{i}", "result", f"{i} 결과", "", "measured", by], [f"c-{i}", "change", n["ch"], "", "measured", by]]
        X += [[i, "produced", f"r-{i}", "measured"], [i, "applies", f"c-{i}", "measured"]] + [[i, "compared_to", p, "measured"] for p in e.get("ps", [e["p"]])]
        if n["h"]:
            l = f"l-{n['h'][2:]}-v1"; t = next(h[1] for h in H if h[0] == n["h"])
            N.append([l, "lesson", f"{t}: 지금까지의 실험은 이 가설을 {word[e['v']]}한다" if e["v"] != "inconclusive" else f"{t}: 아직 판단할 수 없다", f"{i} {e['d']:+.4f}", "rule", by])
            X += [[i, "tests", n["h"], "llm"], [f"r-{i}", e["v"], n["h"], "rule"], [l, "evidence", i, "rule"], [l, "about", n["h"], "rule"]]
        print(i, e["m"], "std", round(float(np.std(s, ddof=1)), 4), e["d"], e["ci"], e["o"], e["v"], "train", e["tr"])
        for p in e.get("ps", []): c = compare(s, E[p]["s"], ratio); print("  vs", p, round(c.diff, 4), round(c.low, 4), round(c.high, 4), outcome(c, MARGIN))
    D["E"].sort(key=lambda e: e["id"])
    path.write_text(json.dumps(D, ensure_ascii=False, separators=(",", ":")), encoding="utf-8"); print(len(D["E"]), len(D["H"]), len(N), len(X))
