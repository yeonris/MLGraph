"""학습 코드에서 쓰는 기록 함수. 화면과 MCP 서버는 여기서 남긴 기록을 읽는다.

    import mlgraph

    with mlgraph.run(dataset="churn", metric="auc", config=config, parent="exp-001") as run:
        for seed in range(5):
            run.score(seed, test=..., train=...)
        run.model(model, sample=X[:2])
"""

from .api import feature, finding, hypothesis, log, run
from .layers import describe_model

__all__ = ["run", "log", "hypothesis", "finding", "feature", "describe_model"]
__version__ = "0.1.0"
