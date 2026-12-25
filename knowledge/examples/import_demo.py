"""시험 실험 29개를 새 프로젝트 폴더에 기록해 바로 눌러볼 수 있게 한다.

    python examples/import_demo.py path/to/mlgraph-demo

점수는 output/records.json에 저장된 실제 실행 결과다. 층 구조는 실험마다 시드 0으로 한 번 다시 학습해서 읽는다.
"""

from __future__ import annotations

import json
import sys
import warnings
from pathlib import Path

from sklearn.datasets import load_breast_cancer, load_diabetes
from sklearn.model_selection import train_test_split

from mlgraph import describe_model
from mlgraph.project import open_store
from mlgraph.record import add_hypothesis, record_experiment
from mlgraph_knowledge.experiments import ASSUMPTIONS, DATASETS, HYPOTHESES, SPECS, TEST_SIZE, _build
from mlgraph_knowledge.ingest import DESIGNER

RECORDS = Path(__file__).resolve().parent.parent / "output" / "records.json"


def structure(spec):
    clf = spec.dataset == "breast_cancer"
    X, y = (load_breast_cancer if clf else load_diabetes)(return_X_y=True)
    Xa, _, ya, _ = train_test_split(X, y, test_size=TEST_SIZE, random_state=0, stratify=y if clf else None)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        return describe_model(_build(spec, 0).fit(Xa, ya))


def import_demo(project: Path, with_structure: bool = True) -> dict[str, str]:
    """{원래 실험 id: 새 id}."""
    runs, ids, hyps = json.loads(RECORDS.read_text(encoding="utf-8"))["runs"], {}, {}
    with open_store(project, create=True) as store:
        if store.nodes("experiment"):
            raise SystemExit(f"{project}에 이미 기록이 있습니다. 빈 폴더를 주세요.")
        for h in HYPOTHESES:
            hyps[h.id] = add_hypothesis(store, h.title, h.expect, h.why, [ASSUMPTIONS[a] for a in h.assumes], "llm", DESIGNER)[0]
        for spec in SPECS:
            rows, ds = runs[spec.id], DATASETS[spec.dataset]
            failed = next((r["error"] for r in rows if "error" in r), None)
            score = {"error": failed} if failed else {
                "scores": [r["test"] for r in rows], "seeds": [r["seed"] for r in rows], "train_scores": [r["train"] for r in rows],
                "n_train": rows[0]["n_train"], "n_test": rows[0]["n_test"]}
            ids[spec.id] = record_experiment(
                store, dataset=spec.dataset, metric=ds["metric"], margin=ds["margin"], config=spec.config, title=spec.title,
                parent=ids.get(spec.parent), hypothesis=hyps.get(spec.hypothesis), recorder="examples/import_demo.py",
                structure=structure(spec) if with_structure and not failed else None, **score)["id"]
    return ids


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    target = Path(sys.argv[1]).resolve()
    target.mkdir(parents=True, exist_ok=True)
    print(f"실험 {len(import_demo(target))}개를 {target}에 기록했습니다.")
