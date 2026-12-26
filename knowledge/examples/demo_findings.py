"""Findings and features for the demo. Every number is computed here from the scikit-learn datasets, so nothing can drift from the data.

The charts use all rows, including rows that some seeds hold out for testing, and the findings say so.
"""

from __future__ import annotations

import numpy as np
from sklearn.datasets import load_breast_cancer, load_diabetes
from sklearn.metrics import roc_auc_score

from mlgraph.data import add_feature, add_finding, link_feature

BC, DB = "breast_cancer", "diabetes"


def add_findings(store, ids: dict[str, str], lang: str, author: str) -> None:
    say = lambda en, ko: ko if lang == "ko" else en
    X, y = load_breast_cancer(return_X_y=True)
    names, bad = [str(n) for n in load_breast_cancer().feature_names], 1 - y
    W, t = load_diabetes(scaled=False).data, load_diabetes().target
    Z = load_diabetes().data
    col = {n: i for i, n in enumerate(names)}
    sd = X.std(0, ddof=1)
    skew = ((X - X.mean(0)) ** 3).mean(0) / X.std(0) ** 3
    R = np.corrcoef(X, rowvar=False)
    third = lambda v: np.digitize(v, np.quantile(v, (1 / 3, 2 / 3)))
    found = {}

    def find(key, dataset, title, detail, columns, chart):
        found[key] = add_finding(store, dataset, title, detail, columns, "all", len(X if dataset == BC else W), chart, author=author)[0]

    def grid(a, b, target, x_label, y_name, caption, digits):
        cell = lambda i, j: (a == i) & (b == j)
        low, mid, high = say("low", "낮음"), say("middle", "중간"), say("high", "높음")
        return {"type": "heatmap", "caption": caption, "x": [low, mid, high], "y": [f"{y_name} {v}" for v in (low, mid, high)], "x_label": x_label,
                "values": [[round(float(target[cell(i, j)].mean()), digits) for j in range(3)] for i in range(3)],
                "counts": [[int(cell(i, j).sum()) for j in range(3)] for i in range(3)]}

    # Breast cancer -----------------------------------------------------------
    wide = sorted(range(30), key=lambda i: -sd[i])[:4] + sorted(range(30), key=lambda i: -sd[i])[-4:]
    find("scale", BC, say("Columns differ hugely in size", "열마다 값의 크기가 크게 다름"),
         say(f"{names[wide[0]]} spreads about {sd.max() / sd.min():,.0f} times wider than {names[wide[-1]]}. Models that use distances or a penalty may follow the large columns.",
             f"가장 넓게 퍼진 {names[wide[0]]}의 표준편차는 가장 좁은 {names[wide[-1]]}의 약 {sd.max() / sd.min():,.0f}배입니다. 거리나 규제를 쓰는 모델은 값이 큰 열에 끌려갈 수 있습니다."),
         names, {"type": "dots", "log": True, "x": [names[i] for i in wide], "series": [{"y": sd[wide]}],
                 "caption": say("Standard deviation of the 4 widest and 4 narrowest columns, log scale", "가장 넓게 퍼진 4열과 가장 좁은 4열의 표준편차, 로그 눈금")})
    six = [col[n] for n in ("mean radius", "mean perimeter", "mean area", "worst radius", "worst perimeter", "worst area")]
    find("same", BC, say("Size columns carry almost the same information", "크기를 재는 열들은 거의 같은 정보임"),
         say(f"Radius, perimeter and area all correlate at {R[np.ix_(six, six)].min():.2f} or more. Across the table, {(np.abs(np.triu(R, 1)) > .9).sum()} column pairs correlate above 0.9.",
             f"반지름, 둘레, 면적은 서로 상관이 {R[np.ix_(six, six)].min():.2f} 이상입니다. 전체로 보면 상관이 0.9를 넘는 열 쌍이 {(np.abs(np.triu(R, 1)) > .9).sum()}개입니다."),
         [names[i] for i in six], {"type": "heatmap", "x": [names[i] for i in six], "y": [names[i] for i in six], "values": R[np.ix_(six, six)].round(2),
                                   "caption": say("Correlation between six size columns", "크기를 재는 6열의 상관")})
    auc = np.array([roc_auc_score(bad, X[:, i]) for i in range(30)])
    wins = int((auc[20:] > auc[:10]).sum())
    find("worst", BC, say("Worst values separate malignant cases better than means", "최댓값 열이 평균 열보다 악성을 잘 가려냄"),
         say(f"The worst value scores higher in {wins} of 10 measurements.", f"10가지 중 {wins}가지에서 최댓값(worst) 쪽이 높습니다."),
         names[:10] + names[20:], {"type": "dots", "x": [n.removeprefix("mean ") for n in names[:10]], "series": [{"name": "mean", "y": auc[:10]}, {"name": "worst", "y": auc[20:]}],
                                   "caption": say("AUC of one column on its own. 0.5 is chance, 1 is perfect", "열 하나로 악성을 가려내는 힘(AUC). 0.5는 못 가려냄, 1은 완벽")})
    a, b = third(X[:, col["worst radius"]]), third(X[:, col["worst concave points"]])
    chart = grid(a, b, bad, "worst concave points", "worst radius", say("Share of malignant cases, with each column cut into three equal groups", "악성 비율. 두 열을 각각 셋으로 나눔"), 3)
    find("sizept", BC, say("Large and concave together is almost always malignant", "크기와 오목점이 함께 크면 거의 다 악성임"),
         say(f"{chart['values'][2][2]:.0%} of the {chart['counts'][2][2]} rows that are high in both are malignant, against {chart['values'][0][0]:.0%} of the {chart['counts'][0][0]} rows that are low in both.",
             f"둘 다 큰 {chart['counts'][2][2]}행은 {chart['values'][2][2]:.0%}가 악성입니다. 둘 다 작은 {chart['counts'][0][0]}행에서는 {chart['values'][0][0]:.0%}입니다."),
         ["worst radius", "worst concave points"], chart)
    area = X[:, col["area error"]]
    count, edge = np.histogram(area, 24)
    logged = np.log1p(area / np.median(area))
    find("skew", BC, say("Error columns have long right tails", "편차 열들은 큰 값 쪽으로 길게 치우침"),
         say(f"{(skew > 2).sum()} columns have a skew above 2, and all of them are error columns. The worst, area error, drops from {skew[col['area error']]:.2f} to {((logged - logged.mean()) ** 3).mean() / logged.std() ** 3:.2f} after a log.",
             f"치우침이 2를 넘는 열이 {(skew > 2).sum()}개이고 모두 편차(error) 열입니다. 가장 심한 area error는 로그를 씌우면 {skew[col['area error']]:.2f}에서 {((logged - logged.mean()) ** 3).mean() / logged.std() ** 3:.2f}까지 줄어듭니다."),
         names[10:20], {"type": "hist", "x": edge, "series": [{"y": count}], "x_label": "area error", "caption": say("Rows per range of area error", "area error 구간마다의 행 수")})
    assert all(10 <= i < 20 for i in np.flatnonzero(skew > 2))

    # Diabetes ----------------------------------------------------------------
    AGE, SEX, BMI, BP, S1, S2 = range(6)
    label = ["age", "sex", "bmi", "bp", "s1", "s2", "s3", "s4", "s5", "s6"]
    find("flat", DB, say("Columns already share one scale", "열 크기가 이미 똑같이 맞춰져 있음"),
         say(f"All 10 columns have a standard deviation of {Z.std(0)[0]:.4f}, so matching units cannot be why the scaled model scored higher. Weaker effective regularization may be the reason; that is a guess.",
             f"10열의 표준편차가 모두 {Z.std(0)[0]:.4f}입니다. 그래서 표준화한 실험의 점수가 오른 까닭은 단위를 맞춘 데 있지 않습니다. 규제가 약해진 효과로 짐작되지만 확인하지 않았습니다."),
         label, {"type": "bar", "x": label, "series": [{"y": Z.std(0).round(4)}], "caption": say("Standard deviation of each column", "열마다의 표준편차")})
    five = np.digitize(W[:, BMI], np.quantile(W[:, BMI], (.2, .4, .6, .8)))
    cuts = [W[:, BMI].min(), *np.quantile(W[:, BMI], (.2, .4, .6, .8)), W[:, BMI].max()]
    level = [round(float(t[five == i].mean()), 1) for i in range(5)]
    find("bmi", DB, say("Progression rises with BMI", "BMI가 높을수록 진행이 큼"),
         say(f"The lowest fifth averages {level[0]:.0f} and the highest {level[4]:.0f}. The correlation is {np.corrcoef(W[:, BMI], t)[0, 1]:.2f}, the strongest of the 10 columns.",
             f"가장 낮은 구간은 평균 {level[0]:.0f}, 가장 높은 구간은 {level[4]:.0f}입니다. 상관 {np.corrcoef(W[:, BMI], t)[0, 1]:.2f}, 10열 중 가장 높습니다."),
         ["bmi"], {"type": "bar", "x": [f"{p:.0f}–{q:.0f}" for p, q in zip(cuts, cuts[1:])], "series": [{"y": level}], "x_label": "BMI",
                   "caption": say("Mean disease progression one year later, in five equal BMI groups", "1년 뒤 진행 정도의 평균. BMI를 다섯 구간으로 나눔")})
    chart = grid(third(W[:, BMI]), third(W[:, BP]), t, say("blood pressure", "혈압"), "BMI", say("Mean disease progression one year later", "1년 뒤 진행 정도의 평균. BMI와 혈압을 각각 셋으로 나눔"), 0)
    v = chart["values"]
    find("bmibp", DB, say("BMI matters more when blood pressure is high", "BMI와 혈압이 함께 높으면 진행이 더 큼"),
         say(f"Going from low to high BMI adds {v[2][0] - v[0][0]:.0f} when blood pressure is low, and {v[2][2] - v[0][2]:.0f} when it is high.",
             f"혈압이 낮을 때 BMI가 오르면 {v[2][0] - v[0][0]:.0f} 커지지만, 혈압이 높을 때는 {v[2][2] - v[0][2]:.0f} 커집니다."), ["bmi", "bp"], chart)
    ages, group = third(W[:, AGE]), [W[:, SEX] == s for s in (1, 2)]
    r = [np.corrcoef(W[g, AGE], t[g])[0, 1] for g in group]
    find("agesex", DB, say("Age matters differently by sex", "나이의 영향이 성별에 따라 다름"),
         say(f"Age and progression correlate at {r[0]:.2f} for sex 1 and {r[1]:.2f} for sex 2. The dataset does not say which is which.",
             f"나이와 진행 정도의 상관이 성별 1은 {r[0]:.2f}, 성별 2는 {r[1]:.2f}입니다. 데이터 설명에 1과 2가 어느 성별인지는 나와 있지 않습니다."),
         ["age", "sex"], {"type": "line", "x": [say("younger", "낮은 나이"), say("middle", "중간"), say("older", "높은 나이")],
                          "series": [{"name": say(f"sex {i + 1}", f"성별 {i + 1}"), "y": [round(float(t[g & (ages == k)].mean()), 1) for k in range(3)]} for i, g in enumerate(group)],
                          "caption": say("Mean disease progression one year later, in three equal age groups", "1년 뒤 진행 정도의 평균. 나이를 셋으로 나눔")})
    find("s12", DB, say("s1 and s2 move together", "s1과 s2는 거의 함께 움직임"),
         say(f"These two blood measurements correlate at {np.corrcoef(W[:, S1], W[:, S2])[0, 1]:.2f}, the highest of any pair. Dropping one may cost little.",
             f"혈액 검사 값인 s1과 s2의 상관이 {np.corrcoef(W[:, S1], W[:, S2])[0, 1]:.2f}, 어느 두 열보다 높습니다. 하나를 빼도 잃는 정보가 적을 수 있습니다."),
         ["s1", "s2"], {"type": "scatter", "x_label": "s1", "y_label": "s2", "series": [{"x": W[:, S1], "y": W[:, S2]}], "caption": say("One point per row. s1 across, s2 up", "한 점이 한 행. 가로는 s1, 세로는 s2")})

    # Features: what was tried in the 29 experiments, then ideas nobody has run ----
    def make(dataset, title, how, why_from, columns, adds=(), removes=(), why=""):
        fid = add_feature(store, dataset, title, how, why, [found[k] for k in why_from], columns, author=author)[0]
        for kind, keys in (("adds", adds), ("removes", removes)):
            for k in keys:
                link_feature(store, ids[k], fid, kind, author=author)

    same = lambda n: say(f"{n} columns, unchanged", f"{n}열 그대로")
    to = lambda a, b: say(f"{a} → {b} columns", f"{a}열 → {b}열")
    make(BC, say("Standard scaling", "표준화"), say("(value − mean) / standard deviation, from the training rows", "(값 − 평균) / 표준편차. 학습 행에서 구함"), ["scale"], same(30), ["bc-02", "bc-17"], ["bc-14"])
    make(BC, say("PCA to 2 columns", "PCA 2열로 압축"), say("Replace all columns with their first two principal components", "모든 열을 주성분 2개로 바꿈"), ["same"], to(30, 2), ["bc-05"])
    make(BC, say("Squared columns", "제곱한 열"), say("Append the square of every column", "모든 열의 제곱을 더함"), [], to(30, 60), ["bc-20"], why=say("A linear model cannot bend. Squares let it.", "선형 모델은 휘어진 관계를 담지 못한다. 제곱한 열이 있으면 담을 수 있다."))
    make(BC, say("Worst columns only", "최댓값 열만"), say("Drop the 10 mean and 10 error columns", "평균 10열과 편차 10열을 뺌"), ["worst"], to(30, 10))
    make(BC, say("Size × concave points", "크기 × 오목점"), "worst radius × worst concave points", ["worst", "sizept"], to(30, 31))
    make(BC, say("Log of the error columns", "편차 열에 로그"), say("log(1 + value / median) on the 10 error columns", "편차 10열에 log(1 + 값 / 중앙값)"), ["skew"], same(30))
    make(DB, say("Standard scaling", "표준화"), say("(value − mean) / standard deviation, from the training rows", "(값 − 평균) / 표준편차. 학습 행에서 구함"), ["flat"], same(10), ["db-02"])
    make(DB, say("PCA to 2 columns", "PCA 2열로 압축"), say("Replace all columns with their first two principal components", "모든 열을 주성분 2개로 바꿈"), ["s12"], to(10, 2), ["db-05"])
    make(DB, say("Squared columns", "제곱한 열"), say("Append the square of every column", "모든 열의 제곱을 더함"), ["bmi"], to(10, 20), ["db-07"])
    make(DB, say("BMI × blood pressure", "BMI × 혈압"), "bmi × bp", ["bmi", "bmibp"], to(10, 11))
    make(DB, say("Age × sex", "나이 × 성별"), "age × sex", ["agesex"], to(10, 11))
    make(DB, say("Drop s1", "s1 제거"), say("Remove the s1 column", "s1 열을 뺌"), ["s12"], to(10, 9))
