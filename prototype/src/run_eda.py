"""데이터 탭에 넣을 차트와 피처 실험 8개를 실제로 계산해 eda.json과 records.json에 쓴다. 다시 돌리면 같은 번호를 바꿔 쓴다.

knowledge 폴더에서: .venv/Scripts/python ../prototype/src/run_eda.py
피처, 가설, 기대 방향은 실행 전에 정했다. 판정은 다른 실험과 같은 규칙(시드별 차이의 95% 구간)으로 한다.
차트에는 집계한 값만 담고 원본 행은 담지 않는다. 차트는 시험 행까지 포함한 전체 행으로 계산했다.
"""
import json, os, warnings
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "1"); os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
import numpy as np
from scipy.stats import skew
from sklearn.base import BaseEstimator, TransformerMixin
from sklearn.datasets import load_breast_cancer, load_diabetes
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.metrics import f1_score, r2_score, roc_auc_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from mlgraph_knowledge.stats import compare, outcome, verdict

HERE = Path(__file__).parent
MARGIN = {"bc": 0.01, "db": 0.02}
AGE, SEX, BMI, BP, S1, S2 = range(6)
RAD, PTS = 20, 27  # 최댓값 반지름, 최댓값 오목점


class Feature(TransformerMixin, BaseEstimator):
    """열을 더하거나 뺀다. 평균, 표준편차, 중앙값은 학습 행에서만 구한다."""
    def __init__(self, kind=None): self.kind = kind
    def fit(self, X, y=None):
        self.m_, self.s_, self.md_ = X.mean(0), X.std(0), np.median(X, 0)
        return self
    def transform(self, X):
        z = (X - self.m_) / self.s_; pair = lambda *p: np.hstack([X] + [(z[:, a] * z[:, b])[:, None] for a, b in p])
        return {None: lambda: X, "log": lambda: np.log1p(X / self.md_), "worst": lambda: X[:, 20:], "ratio": lambda: np.hstack([X, X[:, 20:] / np.maximum(X[:, :10], 1e-9).clip(self.md_[:10] * .05)]),
                "sizept": lambda: pair((RAD, PTS)), "bmibp": lambda: pair((BMI, BP)), "agesex": lambda: pair((AGE, SEX)), "both": lambda: pair((BMI, BP), (AGE, SEX)), "nos1": lambda: np.delete(X, S1, 1)}[self.kind]()


# id: (부모, 피처, 열 수, 가설, 기대, 가설 문장, 이유, 전제)
NEW = {
    "bc-25": ("bc-02", "log", 30, "h-log", "improve", "로그로 바꾸면 선형 모델의 점수가 오른다", "길게 치우친 열에서 몇 개의 큰 값이 학습을 끌고 간다고 보았다.", ["a-margin"]),
    "bc-26": ("bc-02", "worst", 10, "h-worst", "same", "최댓값 10열만 써도 점수가 유지된다", "최댓값 열이 악성과 양성을 가장 잘 나눈다고 보았다.", ["a-redundant", "a-margin"]),
    "bc-27": ("bc-02", "sizept", 31, "h-sizept", "improve", "크기와 오목점을 곱한 열을 더하면 점수가 오른다", "둘이 함께 클 때 거의 다 악성이라, 곱이 새 정보를 준다고 보았다.", ["a-margin"]),
    "bc-28": ("bc-02", "ratio", 40, "h-ratio", "improve", "최댓값과 평균의 비율을 더하면 점수가 오른다", "악성은 가장 큰 세포가 평균보다 훨씬 크다고 보았다.", ["a-margin"]),
    "db-10": ("db-02", "bmibp", 11, "h-bmibp", "improve", "BMI와 혈압을 곱한 열을 더하면 점수가 오른다", "둘이 함께 높을 때 진행이 더 크다고 보았다.", ["a-margin"]),
    "db-11": ("db-02", "agesex", 11, "h-agesex", "improve", "나이와 성별을 곱한 열을 더하면 점수가 오른다", "나이의 영향이 성별마다 다르다고 보았다.", ["a-margin"]),
    "db-12": ("db-02", "both", 12, "h-both", "improve", "곱한 열 두 개를 함께 넣으면 점수가 오른다", "두 열이 서로 다른 정보를 준다고 보았다.", ["a-margin"]),
    "db-13": ("db-02", "nos1", 9, "h-nos1", "same", "s1을 빼도 점수가 유지된다", "s1은 s2와 거의 같은 정보를 담는다고 보았다.", ["a-redundant", "a-margin"]),
}


def one(job):
    d, kind, seed = job; bc = d == "bc"; X, y = (load_breast_cancer if bc else load_diabetes)(return_X_y=True)
    Xa, Xb, ya, yb = train_test_split(X, y, test_size=.2, random_state=seed, stratify=y if bc else None)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        m = make_pipeline(Feature(kind), StandardScaler(), LogisticRegression(alpha=1.0, max_iter=5000) if bc else Ridge(alpha=1.0)).fit(Xa, ya)
    f = lambda a, b: round(float(f1_score(a, b, average="macro") if bc else r2_score(a, b)), 6)
    return f(yb, m.predict(Xb)), f(ya, m.predict(Xa)), len(Xb), len(Xa), m[1].n_features_in_


def charts():
    r = lambda a, n=4: np.round(np.asarray(a, float), n).tolist(); C = {}
    X, y = load_breast_cancer(return_X_y=True); mal = 1 - y; sd = X.std(0, ddof=1); cut = lambda v, q=(1/3, 2/3): np.digitize(v, np.quantile(v, q))
    C["unit"] = dict(k=[23, 3, 13, 0, 21, 7, 4, 19], v=r(sd[[23, 3, 13, 0, 21, 7, 4, 19]], 6), ratio=round(float(sd.max() / sd.min())))
    six = [0, 2, 3, 20, 22, 23]; R = np.corrcoef(X, rowvar=False); C["same"] = dict(k=six, m=r(R[np.ix_(six, six)], 2), pairs=int((np.abs(np.triu(R, 1)) > .9).sum()))
    a = X[:, 13]; b = np.log1p(a / np.median(a)); h = lambda v: dict(n=np.histogram(v, 24)[0].tolist(), lo=round(float(v.min()), 2), hi=round(float(v.max()), 2), sk=round(float(skew(v)), 2)); S = skew(X)
    C["skew"] = dict(a=h(a), b=h(b), many=int((S > 2).sum()))
    A = [roc_auc_score(mal, X[:, i]) for i in range(30)]; C["worst"] = dict(mean=r(A[:10], 3), worst=r(A[20:], 3), win=int(sum(A[i + 20] > A[i] for i in range(10))))
    q = X[:, 20] / X[:, 0]; e = np.linspace(1, 1.6, 25); C["ratio"] = dict(e=r(e[[0, -1]], 2), mal=np.histogram(q[mal == 1].clip(1, 1.599), e)[0].tolist(), ben=np.histogram(q[mal == 0].clip(1, 1.599), e)[0].tolist(), md=r([np.median(q[mal == 1]), np.median(q[mal == 0])], 2), auc=round(float(roc_auc_score(mal, q)), 3))
    def heat(a, b, t): return dict(m=[[round(float(t[(a == i) & (b == j)].mean()), 4) for j in range(3)] for i in range(3)], n=[[int(((a == i) & (b == j)).sum()) for j in range(3)] for i in range(3)])
    C["sizept"] = heat(cut(X[:, RAD]), cut(X[:, PTS]), mal); z = X[:, 6] == 0; C["zero"] = dict(n=[int(z.sum()), int((~z).sum())], v=r([mal[z].mean(), mal[~z].mean()]))
    D, t = load_diabetes(return_X_y=True); W = load_diabetes(scaled=False).data
    g = cut(W[:, BMI], (.2, .4, .6, .8)); C["bmi"] = dict(v=[round(float(t[g == i].mean()), 1) for i in range(5)], n=[int((g == i).sum()) for i in range(5)], q=r(np.quantile(W[:, BMI], (.2, .4, .6, .8)), 1), r=round(float(np.corrcoef(W[:, BMI], t)[0, 1]), 2))
    C["bmibp"] = heat(cut(W[:, BMI]), cut(W[:, BP]), t); ag = cut(W[:, AGE])
    C["agesex"] = dict(q=r(np.quantile(W[:, AGE], (1/3, 2/3)), 0), v=[[round(float(t[(W[:, SEX] == s) & (ag == i)].mean()), 1) for i in range(3)] for s in (1, 2)], n=[int((W[:, SEX] == s).sum()) for s in (1, 2)], r=[round(float(np.corrcoef(W[W[:, SEX] == s, AGE], t[W[:, SEX] == s])[0, 1]), 2) for s in (1, 2)])
    n, ex, ey = np.histogram2d(W[:, S1], W[:, S2], 14); C["s12"] = dict(n=n.astype(int).tolist(), x=r(ex[[0, -1]], 0), y=r(ey[[0, -1]], 0), r=round(float(np.corrcoef(W[:, S1], W[:, S2])[0, 1]), 2))
    C["flat"] = dict(v=r(D.std(0), 4)); return C


if __name__ == "__main__":
    path = HERE / "records.json"; D = json.loads(path.read_text(encoding="utf-8")); jobs = [("bc", None), ("db", None)] + [(i[:2], n[1]) for i, n in NEW.items()]
    with ProcessPoolExecutor(max(1, (os.cpu_count() or 2) // 2)) as pool: out = list(pool.map(one, [(d, k, s) for d, k in jobs for s in range(20)], chunksize=5))
    R = dict(zip(["bc", "db", *NEW], [out[i:i + 20] for i in range(0, len(out), 20)])); E = {e["id"]: e for e in D["E"]}
    for d in ("bc", "db"): assert np.allclose([r[0] for r in R[d]], E[d + "-02"]["s"], atol=2e-6), f"이미 있는 {d}-02와 점수가 다르다"
    hs = {n[3] for n in NEW.values()}; own = set(NEW) | hs | {f"{a}-{b}" for a in "rc" for b in NEW} | {f"l-{h[2:]}-v1" for h in hs}
    D["E"] = [e for e in D["E"] if e["id"] not in NEW]; D["H"] = [h for h in D["H"] if h["id"] not in hs]; D["N"] = [n for n in D["N"] if n[0] not in own]; D["X"] = [x for x in D["X"] if x[0] not in own and x[2] not in own]
    N, X, by, ai = D["N"], D["X"], "prototype/run_eda.py", "claude-opus-5-6 (피처 설계)"; word = {"supports": "지지", "refutes": "반박"}; known = {n[0] for n in N}
    NAME = {"log": "로그 변환", "worst": "최댓값 열만", "sizept": "크기 × 오목점", "ratio": "최댓값 / 평균", "bmibp": "BMI × 혈압", "agesex": "나이 × 성별", "both": "곱한 열 두 개", "nos1": "s1 제거"}
    for i, (p, kind, cols, h, exp, t, why, a) in NEW.items():
        assert set(a) <= known and {r[4] for r in R[i]} == {cols}, i
        s, mg = [r[0] for r in R[i]], MARGIN[i[:2]]; c = compare(s, E[p]["s"], R[i][0][2] / R[i][0][3]); v = verdict(exp, c, mg)
        e = dict(id=i, p=p, h=h, v=v, ch=f"피처: 없음 → {NAME[kind]}", cfg={**E[p]["cfg"], "feat": kind}, s=s, m=round(float(np.mean(s)), 4), tr=round(float(np.mean([r[1] for r in R[i]])), 4), d=round(c.diff, 4), ci=[round(c.low, 4), round(c.high, 4)], o=outcome(c, mg), err=None, cols=cols)
        D["E"].append(e); D["H"].append(dict(id=h, t=t, why=why, a=a)); l = f"l-{h[2:]}-v1"
        N += [[h, "hypothesis", t, why, "llm", ai], [i, "experiment", f"{'Breast Cancer' if i[:2] == 'bc' else 'Diabetes'}: {e['ch']}", "", "measured", by], [f"r-{i}", "result", f"{i} 결과", "", "measured", by], [f"c-{i}", "change", e["ch"], "", "measured", by],
              [l, "lesson", f"{t}: 지금까지의 실험은 이 가설을 {word[v]}한다" if v in word else f"{t}: 아직 판단할 수 없다", f"{i} {e['d']:+.4f}", "rule", by]]
        X += [[h, "assumes", x, "llm"] for x in a] + [[i, "produced", f"r-{i}", "measured"], [i, "applies", f"c-{i}", "measured"], [i, "compared_to", p, "measured"], [i, "tests", h, "llm"], [f"r-{i}", v, h, "rule"], [l, "evidence", i, "rule"], [l, "about", h, "rule"]]
        d = np.array(s) - E[p]["s"]; print(i, kind, e["m"], e["d"], e["ci"], e["o"], v, "train", e["tr"], "up/down", (d > 0).sum(), (d < 0).sum())
    c = compare([r[0] for r in R["db-12"]], [r[0] for r in R["db-11"]], R["db-12"][0][2] / R["db-12"][0][3]); print("db-12 vs db-11", round(c.diff, 4), round(c.low, 4), round(c.high, 4), outcome(c, .02))
    D["E"].sort(key=lambda e: e["id"]); path.write_text(json.dumps(D, ensure_ascii=False, separators=(",", ":")), encoding="utf-8", newline="\n")
    C = charts(); (HERE / "eda.json").write_text(json.dumps(C, ensure_ascii=False, separators=(",", ":")), encoding="utf-8", newline="\n")
    print(len(D["E"]), len(D["H"]), len(N), len(X)); print(json.dumps(C)[:3500])
