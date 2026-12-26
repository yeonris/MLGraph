"""Record the 29 demo experiments into a new project folder, ready to explore.

    python examples/import_demo.py path/to/mlgraph-demo          # notes in English
    python examples/import_demo.py path/to/mlgraph-demo --ko     # notes in Korean

Scores are real runs stored in output/records.json. Each model is refitted once with seed 0 to read its layers.
The findings about the data in demo_findings.py are computed from the datasets while importing.
The hypotheses, readings, conclusions and proposals in demo_notes.json were written by an AI from those scores.
The project rules and the user's decisions are made up to show where they go.
"""

from __future__ import annotations

import json
import re
import sys
import warnings
from pathlib import Path

from sklearn.datasets import load_breast_cancer, load_diabetes
from sklearn.model_selection import train_test_split

from mlgraph import describe_model
from mlgraph.project import open_store
from mlgraph.record import add_decision, add_hypothesis, add_interpretation, add_lesson, add_proposal, add_summary, record_experiment
from mlgraph.rules import add_rule
from mlgraph_knowledge.experiments import ASSUMPTIONS, DATASETS, HYPOTHESES, SPECS, TEST_SIZE, _build

sys.path.insert(0, str(Path(__file__).resolve().parent))
from demo_findings import add_findings  # noqa: E402

RECORDS = Path(__file__).resolve().parent.parent / "output" / "records.json"
NOTES = Path(__file__).resolve().parent / "demo_notes.json"
AUTHOR = "Claude"


def structure(spec):
    clf = spec.dataset == "breast_cancer"
    X, y = (load_breast_cancer if clf else load_diabetes)(return_X_y=True)
    Xa, _, ya, _ = train_test_split(X, y, test_size=TEST_SIZE, random_state=0, stratify=y if clf else None)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        return describe_model(_build(spec, 0).fit(Xa, ya))


def title_of(spec, notes) -> str:
    if "change" not in notes:  # Korean titles come with the original experiments
        return spec.title
    name = notes["names"][spec.dataset]
    if not spec.param:
        return notes["baseline"].format(name=name)
    show = lambda v: notes["none"][spec.param] if v is None else notes["values"].get(str(v), f"{v:g}" if isinstance(v, float) else str(v))
    return notes["change"].format(name=name, param=notes["params"][spec.param], before=show(spec.before), after=show(spec.after))


def import_demo(project: Path, with_structure: bool = True, lang: str = "en") -> dict[str, str]:
    """{original experiment id: new id}."""
    runs, ids, hyps, planned = json.loads(RECORDS.read_text(encoding="utf-8"))["runs"], {}, {}, {}
    notes = json.loads(NOTES.read_text(encoding="utf-8"))[lang]
    with open_store(project, create=True) as store:
        if store.nodes("experiment"):
            raise SystemExit(f"{project} already has records. Give an empty folder.")
        for text, why in notes["rules"]:
            add_rule(store, text, why, author=notes["user"])
        for h in HYPOTHESES:
            title, why = notes.get("hypotheses", {}).get(h.id, (h.title, h.why))
            hyps[h.id] = add_hypothesis(store, title, h.expect, why, [notes.get("assumptions", ASSUMPTIONS)[a] for a in h.assumes], "llm", notes["author"])[0]
        for spec in SPECS:
            rows, ds = runs[spec.id], DATASETS[spec.dataset]
            failed = next((r["error"] for r in rows if "error" in r), None)
            score = {"error": failed} if failed else {
                "scores": [r["test"] for r in rows], "seeds": [r["seed"] for r in rows], "train_scores": [r["train"] for r in rows],
                "n_train": rows[0]["n_train"], "n_test": rows[0]["n_test"]}
            ids[spec.id] = record_experiment(
                store, dataset=spec.dataset, metric=ds["metric"], margin=ds["margin"], config=spec.config, title=title_of(spec, notes),
                parent=ids.get(spec.parent), hypothesis=hyps.get(spec.hypothesis), proposal=planned.get(spec.id), recorder="examples/import_demo.py",
                structure=structure(spec) if with_structure and not failed else None, **score)["id"]
            if x := notes["decisions"].get(spec.id):
                planned[x.get("run")] = add_decision(store, ids[spec.id], x["text"], x.get("next", ""), author=notes["user"])[1]

        named = lambda text: re.sub(r"\{([a-z]+-\d+)\}", lambda m: ids[m[1]], text)
        real = lambda keys: [ids[k] for k in keys]
        for key, (summary, detail) in notes["readings"].items():
            add_interpretation(store, ids[key], summary, detail, author=AUTHOR)
        for x in notes["lessons"]:
            add_lesson(store, x["text"], real(x["evidence"]), hyps[x["about"]], x["detail"], author=AUTHOR)
        for x in notes["proposals"]:
            add_proposal(store, x["title"], x["why"], real(x["evidence"]), priority=x["priority"], author=AUTHOR, combines=real(x.get("combines", [])) or None, direction=x.get("direction"))
        for dataset, parts in notes["summaries"].items():
            add_summary(store, dataset, {k: named(v) for k, v in parts.items()}, author=AUTHOR)
        add_findings(store, ids, lang, AUTHOR)
    return ids


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if a != "--ko"]
    if len(args) != 1:
        raise SystemExit(__doc__)
    ko, target = "--ko" in sys.argv, Path(args[0]).resolve()
    target.mkdir(parents=True, exist_ok=True)
    n = len(import_demo(target, lang="ko" if ko else "en"))
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    print(f"실험 {n}개를 {target}에 기록했습니다." if ko else f"Recorded {n} experiments in {target}")
