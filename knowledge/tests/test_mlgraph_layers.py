import numpy as np
import pytest
from sklearn.compose import ColumnTransformer
from sklearn.decomposition import PCA
from sklearn.ensemble import RandomForestClassifier, StackingClassifier, VotingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GridSearchCV
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import FeatureUnion, make_pipeline
from sklearn.preprocessing import FunctionTransformer, StandardScaler

from mlgraph.layers import MAX_LAYERS, _count, describe_model, outline

rng = np.random.default_rng(0)
X = rng.normal(size=(60, 6))
y = (X[:, 0] + X[:, 1] > 0).astype(int)


def test_pipeline_sizes_and_changed_settings():
    got = describe_model(make_pipeline(StandardScaler(), PCA(2, random_state=3), LogisticRegression(max_iter=500)).fit(X, y))
    assert [(x["type"], x.get("in"), x.get("out")) for x in got] == [("StandardScaler", 6, 6), ("PCA", 6, 2), ("LogisticRegression", 2, None)]
    assert got[1]["detail"] == "n_components=2" and got[2]["detail"] == "max_iter=500" and got[2]["params"] == 3


def test_network_forest_and_wrappers():
    mlp = describe_model(MLPClassifier((8, 3), activation="tanh", max_iter=5).fit(X, y))[0]
    assert [(c["in"], c["out"], c["detail"]) for c in mlp["children"]] == [(6, 8, "tanh"), (8, 3, "tanh"), (3, 1, "logistic")]
    assert mlp["params"] == 7 * 8 + 9 * 3 + 4
    forest = describe_model(RandomForestClassifier(7, max_depth=2, random_state=0).fit(X, y))[0]
    assert "트리 7개, 가장 깊은 트리 2단계" in forest["detail"] and "children" not in forest
    grid = describe_model(GridSearchCV(LogisticRegression(), {"max_iter": [50, 60]}, cv=2).fit(X, y))[0]
    assert [c["name"] for c in grid["children"]] == ["best_estimator_"]
    cols = describe_model(ColumnTransformer([("num", StandardScaler(), [0, 1]), ("rest", "drop", [2])]).fit(X))[0]
    assert [(c["name"], c["in"]) for c in cols["children"]] == [("num", 2), ("rest", 1), ("remainder", 3)]


def test_models_side_by_side():
    parts = [("a", make_pipeline(StandardScaler(), LogisticRegression())), ("b", RandomForestClassifier(3, max_depth=2, random_state=0)), ("c", "drop")]
    want = [("a", "Pipeline"), ("b", "RandomForestClassifier")]
    names = lambda m: [(c["name"], c["type"]) for c in describe_model(m)[0]["children"]]
    assert names(VotingClassifier(parts)) == names(VotingClassifier(parts).fit(X, y)) == want
    assert "트리 3개" in describe_model(VotingClassifier(parts).fit(X, y))[0]["children"][1]["detail"]
    assert names(StackingClassifier(parts, final_estimator=LogisticRegression(), cv=2).fit(X, y)) == [*want, ("final_estimator_", "LogisticRegression")]
    assert names(FeatureUnion([("p", PCA(2)), ("s", StandardScaler())]).fit(X)) == [("p", "PCA"), ("s", "StandardScaler")]


def test_same_model_gives_same_structure():
    """함수 주소나 시드가 섞이면 바뀌지 않은 구조가 바뀐 것처럼 보인다."""
    def make(seed):
        return describe_model(make_pipeline(FunctionTransformer(lambda a: a), RandomForestClassifier(3, max_depth=1, random_state=seed)))
    assert make(1) == make(2)


def test_manual_layers_and_unknown_model():
    assert describe_model([{"type": "Dense", "in": 4, "out": 2, "detail": None}]) == [{"type": "Dense", "in": 4, "out": 2}]
    for bad in ([{"name": "a"}], [{"type": "Dense", "units": 2}], ["Dense"]):
        with pytest.raises(ValueError):
            describe_model(bad)
    with pytest.raises(TypeError):
        describe_model(object())


torch = pytest.importorskip("torch", reason="PyTorch가 없는 환경") if __import__("importlib").util.find_spec("torch") else None
needs_torch = pytest.mark.skipif(torch is None, reason="PyTorch가 없는 환경")


@needs_torch
def test_torch_shapes_and_training_mode_is_restored():
    nn = torch.nn
    model = nn.Sequential(nn.Linear(6, 4), nn.BatchNorm1d(4), nn.ReLU(), nn.Dropout(0.5), nn.Linear(4, 1))
    model[1].eval()
    before = {k: v.clone() for k, v in model.state_dict().items()}
    got = describe_model(model, torch.zeros(5, 6))[0]
    assert got["children"][0] == {"name": "0", "type": "Linear", "detail": "in_features=6, out_features=4, bias=True",
                                  "in": ["N", 6], "out": ["N", 4], "params": 28}
    assert got["params"] == 28 + 8 + 5 and model.training and not model[1].training and model[3].training
    assert all(torch.equal(before[k], v) for k, v in model.state_dict().items())
    assert not any(m._forward_hooks for m in model.modules())
    assert describe_model(model, torch.zeros(9, 6))[0] == got


@needs_torch
def test_torch_repeated_and_looped_layers():
    nn = torch.nn
    block = lambda: nn.TransformerEncoderLayer(8, 2, 16, batch_first=True)  # noqa: E731
    stacked = describe_model(nn.TransformerEncoder(block(), 4, enable_nested_tensor=False), torch.zeros(2, 3, 8))[0]
    assert stacked["children"][0]["children"][0]["repeat"] == 4

    class Looped(nn.Module):
        def __init__(self):
            super().__init__()
            self.block = nn.Linear(8, 8)

        def forward(self, x, steps):
            for _ in range(steps):
                x = self.block(x)
            return {"out": x}

    looped = describe_model(Looped(), {"x": torch.zeros(2, 8), "steps": 6})[0]
    assert looped["children"][0]["calls"] == 6 and looped["out"] == ["N", 8] and "6번 반복 계산" in "\n".join(outline([looped]))


@needs_torch
def test_torch_without_sample_error_and_huge_model():
    nn = torch.nn
    model = nn.Sequential(nn.Linear(6, 4))
    assert "in" not in describe_model(model)[0]["children"][0]
    with pytest.raises(RuntimeError):
        describe_model(model, torch.zeros(2, 5))
    assert model.training and not model[0]._forward_hooks
    huge = nn.Sequential(*(nn.Sequential(nn.Linear(2, i + 1), nn.ReLU()) for i in range(300)))
    assert _count(describe_model(huge)) <= MAX_LAYERS
