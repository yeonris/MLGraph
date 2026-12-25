"""측정된 결과에서 교훈과 다음 제안을 만들어 온톨로지에 넣는다."""

from __future__ import annotations

from typing import Any

from .experiments import DATASETS, PARAMS
from .llm import Provider, check_cites
from .schema import Edge, Node
from .store import OntologyStore


def lesson_payload(store: OntologyStore, hyp_id: str, rows: list[dict[str, Any]]) -> dict[str, Any]:
    hyp = store.get(hyp_id)
    by_parent = {(r["parent"], r["change"].data["param"]) for r in rows if r["change"]}
    tests = []
    for r in rows:
        if r["hypothesis"] != hyp_id:
            continue
        change = r["change"].data
        tests.append({
            "id": r["id"], "dataset_label": DATASETS[r["dataset"]]["label"].split("(")[0],
            "change": r["change"].title, "param_label": PARAMS[change["param"]],
            "numeric": isinstance(change["after"], (int, float)) and not isinstance(change["after"], bool),
            "has_followup": (r["id"], change["param"]) in by_parent,
            "config": r["body"], "result": r["result_text"], "outcome": r["result"]["outcome"],
            "diff": r["result"].get("diff"), "error": r["result"].get("error"), "verdict": r["verdict"],
        })
    return {"hypothesis": {"id": hyp.id, "title": hyp.title, "why": hyp.body}, "tests": tests}


def current_lesson(store: OntologyStore, hyp_id: str) -> Node | None:
    """사람이 쓴 교훈은 자동으로 대체하지 않는다."""
    about = set(store.into(hyp_id, "about"))
    found = [n for n in store.nodes("lesson") if n.id in about and n.provenance != "human"]
    return found[-1] if found else None


def interpret(store: OntologyStore, provider: Provider) -> list[str]:
    """새 실험이 생긴 가설만 다시 해석한다. 이전 교훈은 지우지 않고 대체 관계로 남긴다."""
    rows, written = store.experiment_rows(), []
    for hyp in store.nodes("hypothesis"):
        payload = lesson_payload(store, hyp.id, rows)
        tested = {t["id"] for t in payload["tests"]}
        old = current_lesson(store, hyp.id)
        if not tested or (old and set(store.out(old.id, "evidence")) == tested):
            continue
        out = provider.run("lesson", payload)
        check_cites([out["lesson"], *out["proposals"]], tested, key="evidence")
        version = sum(n.id.startswith(f"l-{hyp.id[2:]}-v") for n in store.nodes("lesson", current_only=False)) + 1
        batch = next(r["batch"] for r in reversed(rows) if r["id"] in tested)
        lesson_id = f"l-{hyp.id[2:]}-v{version}"
        # 교훈의 근거는 모델이 고른 일부가 아니라 검토한 실험 전체다. 무엇까지 보고 쓴 글인지 알아야 낡았는지 안다.
        evidence = [*out["lesson"]["evidence"], *sorted(tested)]
        with store.transaction():
            store.add_claim(Node(lesson_id, "lesson", out["lesson"]["title"], out["lesson"]["body"],
                                 provider.provenance, provider.generator, batch=batch),
                            evidence, about=hyp.id, supersedes=old.id if old else None)
            for i, p in enumerate(out["proposals"], 1):
                pid = f"p-{hyp.id[2:]}-v{version}-{i}"
                store.add_claim(Node(pid, "proposal", p["title"], p["body"], provider.provenance,
                                     provider.generator, {"priority": p["priority"]}, batch), p["evidence"])
                store.add_edge(Edge(lesson_id, "leads_to", pid, provider.provenance, provider.generator))
        written.append(lesson_id)
    return written
