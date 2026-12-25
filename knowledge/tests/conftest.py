"""테스트는 저장된 실제 기록 대신 작은 가짜 점수를 쓴다. 가짜 점수는 테스트 밖으로 나가지 않는다."""

import numpy as np
import pytest

from mlgraph_knowledge.experiments import SPECS
from mlgraph_knowledge.ingest import ingest
from mlgraph_knowledge.interpret import interpret
from mlgraph_knowledge.layer import KnowledgeLayer
from mlgraph_knowledge.llm import RuleProvider
from mlgraph_knowledge.store import OntologyStore


@pytest.fixture(autouse=True)
def shared_home(tmp_path_factory, monkeypatch):
    """테스트가 사용자의 실제 지식 저장소를 건드리지 않게 한다."""
    home = tmp_path_factory.mktemp("home")
    monkeypatch.setenv("MLGRAPH_HOME", str(home))
    for name in ("CLAUDE_CONFIG_DIR", "CODEX_HOME", "APPDATA", "LOCALAPPDATA"):  # AI 앱의 실제 설정도
        monkeypatch.setenv(name, str(home / name))
    monkeypatch.setattr("mlgraph.connect.desktop_config", lambda: home / "desktop.json")
    for name in ("CLAUDE_PROJECT_DIR", "MLGRAPH_PROJECT"):
        monkeypatch.delenv(name, raising=False)
    return home


@pytest.fixture(scope="session")
def fake_records():
    """bc-02, bc-03, db-02, db-03만 있는 기록. bc-09는 실행 실패."""
    rng = np.random.default_rng(1)
    noise = rng.normal(0, 0.002, 10)
    level = {"bc-01": 0.90, "bc-02": 0.95, "bc-03": 0.90, "db-01": 0.40, "db-02": 0.50, "db-03": 0.50}
    runs = {}
    for spec in SPECS:
        if spec.id in level:
            jitter = rng.normal(0, 0.002, 10)
            runs[spec.id] = [{"seed": i, "test": float(level[spec.id] + noise[i] + jitter[i]), "train": 0.96,
                              "warnings": [], "n_train": 80, "n_test": 20} for i in range(10)]
    runs["bc-09"] = [{"seed": i, "error": "ValueError: n_components=40"} for i in range(10)]
    # bc-09의 부모 사슬은 없지만 실행 실패는 비교 없이 기록된다. 부모 노드는 있어야 하므로 함께 넣는다.
    for parent in ("bc-05", "bc-06", "bc-07", "bc-08"):
        runs[parent] = [dict(r) for r in runs["bc-02"]]
    return {"environment": {}, "seeds": 10, "test_size": 0.2, "runs": runs}


@pytest.fixture
def layer(tmp_path, fake_records):
    k = KnowledgeLayer(tmp_path / "out", provider=RuleProvider())
    with OntologyStore(k.ontology_path) as store:
        ingest(store, fake_records)
        interpret(store, k.provider)
    k.refresh()
    return k


@pytest.fixture
def store(layer):
    with OntologyStore(layer.ontology_path) as s:
        yield s
