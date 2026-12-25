"""세 방식을 따로 켜고 끄고, 만든 것과 답한 것을 따로 기록한다."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from . import graphrag, ontology_query, wiki
from .bundle import Bundle
from .llm import Provider, RuleProvider, check_cites
from .store import OntologyStore, now

LAYERS = ("ontology", "wiki", "graphrag")


@dataclass
class KnowledgeLayer:
    """온톨로지 파일은 언제나 원본으로 남는다. ontology를 끄면 질의 방식으로 쓰지 않는다는 뜻이다.

    위키와 GraphRAG는 각자의 파일만 읽어 답하므로, 다른 방식을 끄거나 지워도 계속 동작한다.
    """

    root: Path
    layers: tuple[str, ...] = LAYERS
    provider: Provider | None = None

    def __post_init__(self) -> None:
        self.root = Path(self.root)
        self._plans: dict[str, dict[str, Any]] = {}
        self.provider = self.provider or RuleProvider()
        if unknown := set(self.layers) - set(LAYERS):
            raise ValueError(f"모르는 방식: {', '.join(sorted(unknown))}")
        self.root.mkdir(parents=True, exist_ok=True)

    @property
    def ontology_path(self) -> Path:
        return self.root / "ontology.db"

    @property
    def wiki_path(self) -> Path:
        return self.root / "wiki"

    @property
    def graph_path(self) -> Path:
        return self.root / "graphrag.db"

    def track(self, layer: str, action: str, **detail: Any) -> None:
        with (self.root / "tracking.jsonl").open("a", encoding="utf-8", newline="\n") as f:
            f.write(json.dumps({"at": now(), "layer": layer, "action": action, **detail}, ensure_ascii=False) + "\n")

    def history(self, layer: str | None = None) -> list[dict[str, Any]]:
        path = self.root / "tracking.jsonl"
        if not path.exists():
            return []
        rows = [json.loads(ln) for ln in path.read_text(encoding="utf-8").splitlines()]
        return [r for r in rows if layer in (None, r["layer"])]

    def refresh(self) -> dict[str, Any]:
        """켜 둔 방식의 파생물만 온톨로지에 맞춰 다시 만든다."""
        report: dict[str, Any] = {}
        with OntologyStore(self.ontology_path) as store:
            revision = store.revision()
            if "wiki" in self.layers:
                report["wiki"] = {k: len(v) for k, v in wiki.update(store, self.provider, self.wiki_path).items()}
                self.track("wiki", "refresh", revision=revision, generator=self.provider.generator, **report["wiki"])
            if "graphrag" in self.layers:
                report["graphrag"] = graphrag.build(store, self.graph_path)
                self.track("graphrag", "refresh", revision=revision, generator="none", **report["graphrag"])
        return report

    def retrieve(self, layer: str, question: str) -> Bundle:
        if layer not in self.layers:
            raise ValueError(f"{layer}은(는) 꺼져 있습니다")
        if layer == "wiki":
            return wiki.query(self.wiki_path, question, self.provider)
        # LLM 제공자는 질문을 질의 조건과 검색어로 바꿔 준다. 규칙 기반에서는 각 방식의 해석기가 직접 읽는다.
        plan = self.plan(question) if self.provider.provenance == "llm" else None
        if layer == "ontology":
            with OntologyStore(self.ontology_path) as store:
                return ontology_query.query(store, question, ontology_query.Filters(**plan["filters"]) if plan else None)
        return graphrag.query(self.graph_path, question, plan["keywords"] if plan else None)

    def plan(self, question: str) -> dict[str, Any]:
        if question not in self._plans:
            with OntologyStore(self.ontology_path) as store:
                assumptions = {a.id: a.title for a in store.nodes("assumption")}
            self._plans[question] = self.provider.run(
                "plan_query", {"question": question, "vocabulary": ontology_query.vocabulary(assumptions)})
        return self._plans[question]

    def ask(self, question: str, write_answer: bool = False) -> dict[str, dict[str, Any]]:
        """켜 둔 방식마다 따로 근거를 찾고, 결과도 따로 돌려주고 따로 기록한다."""
        out = {}
        for layer in self.layers:
            b = self.retrieve(layer, question)
            entry: dict[str, Any] = {"evidence": b.evidence, "context_chars": b.size, "note": b.note,
                                     "items": [vars(i) for i in b.items]}
            if write_answer:
                items = [{"text": i.text, "cites": list(i.cites)} for i in b.items]
                sentences = self.provider.run("answer", {"question": question, "items": items})["sentences"]
                check_cites(sentences, b.evidence)
                entry["answer"] = sentences
                entry["answer_generator"] = self.provider.generator
            self.track(layer, "ask", question=question, evidence=b.evidence, context_chars=b.size,
                       generator=self.provider.generator)
            out[layer] = entry
        return out
