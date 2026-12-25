"""실제로 돌리는 실험 29개. 점수는 모두 이 파일을 실행해서 나온 값이다.

각 실험은 부모 실험에서 설정 하나만 바꾼다. 프로토타입에서 블록의 설정을 바꾸는 일이
곧 실험 기록이 되는 구조와 같다.
"""

from __future__ import annotations

import os
import platform
import warnings
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass, field
from typing import Any

SEEDS = 20
TEST_SIZE = 0.2

DATASETS = {
    "breast_cancer": {
        "label": "Breast Cancer(유방암 분류)", "task": "classification", "metric": "macro_f1",
        "metric_label": "Macro F1", "margin": 0.01,
    },
    "diabetes": {
        "label": "Diabetes(당뇨 진행도 회귀)", "task": "regression", "metric": "r2",
        "metric_label": "R²", "margin": 0.02,
    },
}

MODELS = {
    "linear": "선형 모델", "random_forest": "랜덤 포레스트", "gradient_boosting": "그래디언트 부스팅",
    "knn": "kNN", "svm_rbf": "RBF SVM",
}

# 바꿀 수 있는 설정. 이름은 프로토타입 블록의 설정 이름을 따랐다.
PARAMS = {
    "scale": "표준화", "regularization": "규제 강도", "latent_dim": "잠재 차원", "encoder": "인코더 종류",
    "model": "모델 종류", "max_depth": "최대 깊이", "class_weight": "클래스 가중치", "square": "제곱한 열 추가",
}


@dataclass(frozen=True)
class Hypothesis:
    id: str
    title: str
    expect: str  # improve | hurt | same
    why: str
    assumes: tuple[str, ...] = ()


ASSUMPTIONS = {
    "a-split": "같은 데이터를 다시 나눠 20번 반복한 점수가 새 데이터에서의 성능을 대신할 수 있다",
    "a-margin": "Macro F1 0.01, R² 0.02보다 작은 차이는 실제로 쓸 때 의미가 없다",
    "a-defaults": "바꾸지 않은 설정은 scikit-learn 기본값으로 두어도 비교가 공정하다",
    "a-units": "입력 열의 단위가 서로 달라 큰 값이 학습을 좌우한다",
    "a-redundant": "입력 열끼리 상관이 높아 적은 차원에 정보가 모여 있다",
    "a-nonlinear": "입력과 정답 사이에 선형으로 잡히지 않는 관계가 있다",
}

HYPOTHESES = [
    Hypothesis("h-scale-linear", "표준화하면 선형 모델의 점수가 오른다", "improve",
               "단위가 큰 열이 규제를 덜 받아 계수가 치우친다고 보았다.", ("a-units",)),
    Hypothesis("h-scale-knn", "표준화하면 kNN의 점수가 오른다", "improve",
               "거리 계산이 단위가 큰 열에 끌려간다고 보았다.", ("a-units",)),
    Hypothesis("h-scale-tree", "표준화해도 랜덤 포레스트의 점수는 그대로다", "same",
               "트리는 값의 순서만 쓴다.", ("a-margin",)),
    Hypothesis("h-reg-strong", "규제를 강하게 하면 선형 모델의 점수가 오른다", "improve",
               "행이 적어 과적합이 있다고 보았다.", ("a-defaults",)),
    Hypothesis("h-reg-weak", "규제를 약하게 하면 선형 모델의 점수가 떨어진다", "hurt",
               "규제가 과적합을 막고 있다고 보았다.", ("a-defaults",)),
    Hypothesis("h-latent-small", "입력을 잠재 차원 2개로 줄여도 점수가 유지된다", "same",
               "앞쪽 주성분 몇 개에 분산이 몰려 있다.", ("a-redundant", "a-margin")),
    Hypothesis("h-latent-more", "잠재 차원을 늘리면 점수가 오른다", "improve",
               "차원을 줄이면서 버린 정보가 예측에 필요하다고 보았다.", ("a-redundant",)),
    Hypothesis("h-ae-pca", "같은 잠재 차원이면 오토인코더가 PCA보다 낫다", "improve",
               "비선형 압축이 더 많은 정보를 담는다고 보았다.", ("a-nonlinear", "a-defaults")),
    Hypothesis("h-tree-linear", "트리 앙상블이 표준화한 선형 모델보다 낫다", "improve",
               "정형 데이터에서는 트리 앙상블이 강하다고 알려져 있다.", ("a-nonlinear", "a-defaults")),
    Hypothesis("h-knn-linear", "표준화하지 않은 상태에서 kNN이 선형 모델보다 낫다", "improve",
               "가까운 표본끼리 정답이 비슷하다고 보았다.", ("a-nonlinear",)),
    Hypothesis("h-depth", "랜덤 포레스트의 최대 깊이를 3으로 제한하면 점수가 오른다", "improve",
               "깊은 트리가 적은 행을 외운다고 보았다.", ("a-defaults",)),
    Hypothesis("h-rbf", "RBF SVM이 표준화한 선형 모델보다 낫다", "improve",
               "부드러운 비선형 경계가 필요하다고 보았다.", ("a-nonlinear", "a-defaults")),
    Hypothesis("h-balance", "클래스 가중치를 맞추면 선형 모델의 Macro F1이 오른다", "improve",
               "악성이 37%로 적어 손해를 본다고 보았다.", ("a-defaults",)),
    Hypothesis("h-square", "제곱한 열을 추가하면 선형 모델의 점수가 오른다", "improve",
               "휘어진 관계를 선형 모델이 잡게 한다.", ("a-nonlinear",)),
]


@dataclass(frozen=True)
class Spec:
    id: str
    dataset: str
    config: dict[str, Any]
    parent: str | None = None
    param: str | None = None
    hypothesis: str | None = None
    before: Any = None
    after: Any = None
    title: str = field(default="")


BASE = {"scale": False, "regularization": 1.0, "latent_dim": None, "encoder": None, "model": "linear",
        "max_depth": None, "class_weight": None, "square": False}


def show(param: str, value: Any) -> str:
    if param == "scale" or param == "square":
        return "켬" if value else "끔"
    if param == "model":
        return MODELS[value]
    if param == "regularization":
        return f"alpha={value:g}"
    if param == "encoder":
        return {"pca": "PCA", "autoencoder": "오토인코더"}.get(value, "없음")
    if param == "class_weight":
        return "균형" if value else "없음"
    return "제한 없음" if value is None and param == "max_depth" else "압축 없음" if value is None else str(value)


def _plan() -> list[Spec]:
    # (번호, 부모, 바꾼 설정, 새 값, 가설, 함께 정하는 설정)
    plan = {
        "bc": ("breast_cancer", [
            ("02", "01", "scale", True, "h-scale-linear", {}),
            ("03", "02", "regularization", 100.0, "h-reg-strong", {}),
            ("04", "02", "regularization", 0.01, "h-reg-weak", {}),
            ("05", "02", "latent_dim", 2, "h-latent-small", {"encoder": "pca"}),
            ("06", "05", "latent_dim", 5, "h-latent-more", {}),
            ("07", "06", "latent_dim", 10, "h-latent-more", {}),
            ("08", "07", "latent_dim", 20, "h-latent-more", {}),
            ("09", "08", "latent_dim", 40, "h-latent-more", {}),
            ("10", "05", "encoder", "autoencoder", "h-ae-pca", {}),
            ("11", "10", "latent_dim", 8, "h-latent-more", {}),
            ("12", "02", "model", "random_forest", "h-tree-linear", {}),
            ("13", "12", "max_depth", 3, "h-depth", {}),
            ("14", "12", "scale", False, "h-scale-tree", {}),
            ("15", "02", "model", "gradient_boosting", "h-tree-linear", {}),
            ("16", "01", "model", "knn", "h-knn-linear", {}),
            ("17", "16", "scale", True, "h-scale-knn", {}),
            ("18", "02", "model", "svm_rbf", "h-rbf", {}),
            ("19", "02", "class_weight", "balanced", "h-balance", {}),
            ("20", "02", "square", True, "h-square", {}),
        ]),
        "db": ("diabetes", [
            ("02", "01", "scale", True, "h-scale-linear", {}),
            ("03", "02", "regularization", 100.0, "h-reg-strong", {}),
            ("04", "02", "model", "random_forest", "h-tree-linear", {}),
            ("05", "02", "latent_dim", 2, "h-latent-small", {"encoder": "pca"}),
            ("06", "05", "latent_dim", 5, "h-latent-more", {}),
            ("07", "02", "square", True, "h-square", {}),
            ("08", "02", "model", "gradient_boosting", "h-tree-linear", {}),
            ("09", "04", "max_depth", 3, "h-depth", {}),
        ]),
    }
    specs: list[Spec] = []
    for prefix, (dataset, rows) in plan.items():
        name = DATASETS[dataset]["label"].split("(")[0]
        first = Spec(f"{prefix}-01", dataset, dict(BASE), title=f"{name} 기준: 선형 모델, 표준화 없음")
        done = {first.id: first}
        for num, parent, param, value, hyp, extra in rows:
            base = done[f"{prefix}-{parent}"]
            spec = Spec(
                f"{prefix}-{num}", dataset, {**base.config, **extra, param: value}, base.id, param, hyp,
                base.config[param], value,
                f"{name}: {PARAMS[param]} {show(param, base.config[param])} → {show(param, value)}",
            )
            done[spec.id] = spec
        specs += done.values()
    return specs


SPECS = _plan()


# 데이터 자체에 대해 미리 알아야 하는 사실.
DATASET_NOTES = {
    "diabetes": "scikit-learn이 배포하는 Diabetes는 열마다 크기를 이미 똑같이 줄여 둔 데이터다. "
                "여기서 표준화는 단위를 맞추는 것이 아니라 값을 키워 규제를 상대적으로 약하게 만든다.",
}


def describe(spec: Spec) -> str:
    c = spec.config
    parts = [f"모델 {MODELS[c['model']]}", f"표준화 {show('scale', c['scale'])}"]
    if c["model"] == "linear":
        parts.append(f"규제 강도 {show('regularization', c['regularization'])}")
    if c["latent_dim"]:
        parts.append(f"{show('encoder', c['encoder'])}로 잠재 차원 {c['latent_dim']}")
    if c["max_depth"]:
        parts.append(f"최대 깊이 {c['max_depth']}")
    if c["class_weight"]:
        parts.append("클래스 가중치 균형")
    if c["square"]:
        parts.append("제곱한 열 추가")
    return ", ".join(parts)


# 실행 -----------------------------------------------------------------------


def _build(spec: Spec, seed: int):
    import numpy as np
    from sklearn.base import BaseEstimator, TransformerMixin
    from sklearn.decomposition import PCA
    from sklearn.ensemble import (GradientBoostingClassifier, GradientBoostingRegressor,
                                  RandomForestClassifier, RandomForestRegressor)
    from sklearn.linear_model import LogisticRegression, Ridge
    from sklearn.neighbors import KNeighborsClassifier, KNeighborsRegressor
    from sklearn.neural_network import MLPRegressor
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import FunctionTransformer, StandardScaler
    from sklearn.svm import SVC, SVR

    class Encoder(TransformerMixin, BaseEstimator):
        """입력을 되살리도록 학습한 신경망의 앞쪽 절반. VAE가 아니라 일반 오토인코더다."""

        def __init__(self, latent: int, seed: int):
            self.latent, self.seed = latent, seed

        def fit(self, X, y=None):
            self.net_ = MLPRegressor(hidden_layer_sizes=(16, self.latent, 16), activation="tanh", max_iter=600,
                                     learning_rate_init=0.005, random_state=self.seed).fit(X, X)
            return self

        def transform(self, X):
            for w, b in list(zip(self.net_.coefs_, self.net_.intercepts_))[:2]:
                X = np.tanh(X @ w + b)
            return X

    c, clf = spec.config, DATASETS[spec.dataset]["task"] == "classification"
    steps: list[Any] = []
    if c["scale"]:
        steps.append(StandardScaler())
    if c["square"]:
        steps += [FunctionTransformer(lambda X: np.hstack([X, X**2])), StandardScaler()]
    if c["encoder"] == "pca":
        steps.append(PCA(c["latent_dim"], random_state=seed))
    elif c["encoder"] == "autoencoder":
        steps += [Encoder(c["latent_dim"], seed), StandardScaler()]
    depth, alpha = c["max_depth"], c["regularization"]
    steps.append({
        "linear": lambda: LogisticRegression(alpha=alpha, max_iter=5000, class_weight=c["class_weight"])
        if clf else Ridge(alpha=alpha),
        "random_forest": lambda: (RandomForestClassifier if clf else RandomForestRegressor)(
            200, max_depth=depth, random_state=seed),
        "gradient_boosting": lambda: (GradientBoostingClassifier if clf else GradientBoostingRegressor)(
            random_state=seed),
        "knn": lambda: (KNeighborsClassifier if clf else KNeighborsRegressor)(5),
        "svm_rbf": lambda: (SVC if clf else SVR)(),
    }[c["model"]]())
    return make_pipeline(*steps)


def run_seed(spec: Spec, seed: int) -> dict[str, Any]:
    """시드 하나. 분할과 모델이 같은 시드를 쓴다. 전처리는 학습 행에만 맞춘다."""
    from sklearn.datasets import load_breast_cancer, load_diabetes
    from sklearn.metrics import f1_score, r2_score
    from sklearn.model_selection import train_test_split

    clf = spec.dataset == "breast_cancer"
    X, y = (load_breast_cancer if clf else load_diabetes)(return_X_y=True)
    Xa, Xb, ya, yb = train_test_split(X, y, test_size=TEST_SIZE, random_state=seed, stratify=y if clf else None)
    metric = (lambda t, p: f1_score(t, p, average="macro")) if clf else r2_score
    try:
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            model = _build(spec, seed).fit(Xa, ya)
        return {
            "seed": seed, "test": round(float(metric(yb, model.predict(Xb))), 6),
            "train": round(float(metric(ya, model.predict(Xa))), 6),
            "warnings": sorted({w.category.__name__ for w in caught}),
            "n_train": len(Xa), "n_test": len(Xb),
        }
    except ValueError as exc:  # 설정 조합이 잘못되어 학습이 멈춘 경우도 기록으로 남긴다
        return {"seed": seed, "error": f"{type(exc).__name__}: {str(exc).splitlines()[0]}"}


def _run(args: tuple[Spec, int]) -> dict[str, Any]:
    return run_seed(*args)


def run_all(seeds: int = SEEDS, workers: int | None = None, specs: list[Spec] | None = None) -> dict[str, Any]:
    import numpy
    import sklearn

    specs = specs or SPECS
    # 프로세스마다 BLAS 스레드를 하나로 묶어 컴퓨터를 과하게 쓰지 않는다.
    for var in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
        os.environ.setdefault(var, "1")
    workers = workers or max(1, (os.cpu_count() or 2) // 2)
    jobs = [(s, seed) for s in specs for seed in range(seeds)]
    with ProcessPoolExecutor(workers) as pool:
        out = list(pool.map(_run, jobs, chunksize=4))
    runs: dict[str, list[dict[str, Any]]] = {}
    for (spec, _), r in zip(jobs, out):
        runs.setdefault(spec.id, []).append(r)
    return {
        "environment": {"python": platform.python_version(), "numpy": numpy.__version__,
                        "scikit_learn": sklearn.__version__, "platform": platform.system()},
        "seeds": seeds, "test_size": TEST_SIZE, "runs": runs,
    }
