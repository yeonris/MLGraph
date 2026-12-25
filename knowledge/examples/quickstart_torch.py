"""PyTorch 학습에 기록을 붙인 예. 같은 블록을 3번 도는 작은 모델과 6번 도는 모델을 비교한다.

    python examples/quickstart_torch.py
"""

import torch
from sklearn.datasets import load_breast_cancer
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import train_test_split
from torch import nn

import mlgraph

X, y = load_breast_cancer(return_X_y=True)


class Looped(nn.Module):
    def __init__(self, width: int, loops: int) -> None:
        super().__init__()
        self.loops = loops
        self.enter = nn.Linear(X.shape[1], width)
        self.block = nn.Sequential(nn.LayerNorm(width), nn.Linear(width, width), nn.GELU())
        self.leave = nn.Linear(width, 1)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        x = self.enter(x)
        for _ in range(self.loops):
            x = x + self.block(x)
        return self.leave(x).squeeze(1)


def train(config: dict, seed: int):
    a, b, ya, yb = train_test_split(X, y, test_size=0.2, stratify=y, random_state=seed)
    mean, std = a.mean(0), a.std(0)
    a, b, ya = (torch.tensor(v, dtype=torch.float32) for v in ((a - mean) / std, (b - mean) / std, ya))
    torch.manual_seed(seed)
    model = Looped(config["width"], config["loops"])
    opt = torch.optim.AdamW(model.parameters(), lr=config["lr"])
    for _ in range(config["steps"]):
        opt.zero_grad()
        nn.functional.binary_cross_entropy_with_logits(model(a), ya).backward()
        opt.step()
    with torch.no_grad():
        return model, a, roc_auc_score(yb, model(b)), roc_auc_score(ya, model(a))


def experiment(config: dict, parent: str | None = None, hypothesis: str | None = None) -> str:
    with mlgraph.run(dataset="breast_cancer", metric="roc_auc", margin=0.005, config=config, parent=parent, hypothesis=hypothesis,
                     n_train=455, n_test=114) as run:
        for seed in range(5):
            model, a, test, train_score = train(config, seed)
            run.score(seed, test, train_score)
        run.model(model, sample=a[:2])
    return run.id


if __name__ == "__main__":
    base = {"width": 16, "loops": 3, "lr": 0.01, "steps": 60}
    idea = mlgraph.hypothesis("같은 블록을 더 여러 번 돌면 점수가 오른다", "improve", "값을 늘리지 않고 깊어진다고 보았다")
    first = experiment(base)
    experiment({**base, "loops": 6}, parent=first, hypothesis=idea)
