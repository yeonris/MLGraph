"""데이터에서 알게 된 것(발견)과 그것으로 만드는 피처. 피처의 효과는 적지 않고, 넣거나 뺀 실험의 결과에서 계산한다."""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field
from typing import Any, Mapping, Sequence

from mlgraph_knowledge.schema import OUTCOMES, Edge, Node
from mlgraph_knowledge.store import OntologyError, OntologyStore

from .charts import check_chart, numbers
from .record import SOURCES, _get, _positive, check_features, choices, next_id, num

SCOPES = {"train": "학습용 행만", "all": "시험용까지 모든 행"}
EFFECTS = {"helped": "효과 있음", "hurt": "악화", "mixed": "조건에 따라 다름", "same": "차이 없음", "unclear": "불분명", "new": "확인 전"}
FLIP = {"improved": "worsened", "worsened": "improved"}
TRIES = {"adds": "넣음", "removes": "뺌"}


def _columns(columns: str | Sequence[str]) -> list[str]:
    out = list(dict.fromkeys(str(c).strip() for c in ([columns] if isinstance(columns, str) else columns) if str(c).strip()))
    if not out:
        raise OntologyError("본 열(columns)을 하나 이상 적어 주세요")
    if len(out) > 200:
        raise OntologyError("columns는 200개까지 넣을 수 있습니다. 많으면 '전체 열'처럼 묶어 적으세요")
    return out


def _known_dataset(store: OntologyStore, dataset: str) -> str:
    if not (dataset := str(dataset).strip()):
        raise OntologyError("dataset 이름이 필요합니다")
    names = sorted({n.data["dataset"] for k in ("experiment", "finding", "feature") for n in store.nodes(k)})
    if close := [n for n in names if n != dataset and n.casefold() == dataset.casefold()]:
        raise OntologyError(f"데이터 이름이 기록과 다릅니다. '{close[0]}'로 적어 주세요")
    return dataset


def newest(store: OntologyStore, finding: str) -> str:
    """고쳐 쓴 발견이면 가장 새 것의 id."""
    while new := store.into(finding, "supersedes"):
        finding = new[-1]
    return finding


def add_finding(store: OntologyStore, dataset: str, title: str, detail: str, columns: str | Sequence[str], rows: str, n_rows: int | None = None,
                chart: Mapping[str, Any] | None = None, experiment: str | None = None, replaces: str | None = None,
                source: str = "reported", provenance: str = "llm", author: str = "AI") -> tuple[str, bool]:
    """(발견 id, 새로 만들었는지). rows는 어떤 행을 보고 알았는지다. 시험용 행까지 봤으면 그렇게 적어야 한다."""
    title, detail = " ".join(title.split()), detail.strip()
    if not title or not detail:
        raise OntologyError("알게 된 것(title)과 설명(detail)이 모두 필요합니다")
    if rows not in SCOPES:
        raise OntologyError(f"rows는 {', '.join(f'{k}({v})' for k, v in SCOPES.items())} 중 하나여야 합니다")
    if source not in SOURCES:
        raise OntologyError(f"모르는 기록 방식: {source}")
    data = {"columns": _columns(columns), "rows": rows, "n_rows": _positive("n_rows", n_rows), "chart": check_chart(chart) if chart else None, "source": source}
    store.upgrade()
    with store.transaction():
        data["dataset"] = dataset = _known_dataset(store, dataset)
        for n in store.nodes("finding"):
            if n.title == title and n.data["dataset"] == dataset and n.id != replaces:
                if n.body == detail and n.data == data:
                    return n.id, False
                raise OntologyError(f"같은 제목의 발견 {n.id}이(가) 있습니다. 고쳐 쓰려면 replaces='{n.id}'를 주세요")
        if replaces:
            old = _get(store, replaces, "finding", "대체할 발견")
            if old.data["dataset"] != dataset:
                raise OntologyError(f"{replaces}은(는) 다른 데이터({old.data['dataset']})의 발견입니다")
            if (now := newest(store, replaces)) != replaces:
                raise OntologyError(f"{replaces}은(는) 이미 {now}(으)로 대체되었습니다. replaces에 {now}을(를) 주세요")
        if experiment:
            _get(store, experiment, "experiment", "실험")
        fid = next_id(store, "find")
        store.add_node(Node(fid, "finding", title, detail, provenance, author, data, dataset))
        if experiment:
            store.add_edge(Edge(fid, "observed_in", experiment, provenance, author))
        if replaces:
            store.add_edge(Edge(fid, "supersedes", replaces, provenance, author))
    return fid, True


def add_feature(store: OntologyStore, dataset: str, title: str, how: str, why: str = "", findings: Sequence[str] = (), columns: str = "",
                provenance: str = "llm", author: str = "AI") -> tuple[str, bool]:
    """(피처 id, 새로 만들었는지). 왜 만드는지 알 수 있도록 발견이나 이유 중 하나는 있어야 한다."""
    title, how, why, columns = " ".join(title.split()), how.strip(), why.strip(), columns.strip()
    if not title or not how:
        raise OntologyError("피처 이름(title)과 만드는 방법(how)이 모두 필요합니다")
    findings = list(dict.fromkeys([findings] if isinstance(findings, str) else findings))
    if not findings and not why:
        raise OntologyError("피처를 만드는 까닭이 필요합니다. 발견 id를 findings에 넣거나, 데이터를 보고 알게 된 것이 아니면 why에 이유를 적으세요")
    store.upgrade()
    with store.transaction():
        dataset, seen = _known_dataset(store, dataset), []
        for f in findings:
            n = _get(store, f, "finding", "발견")
            if n.data["dataset"] != dataset:
                raise OntologyError(f"{f}은(는) 다른 데이터({n.data['dataset']})의 발견입니다")
            seen.append(newest(store, f))
        for n in store.nodes("feature"):
            if n.title == title and n.data["dataset"] == dataset:
                if n.data["how"] != how:
                    raise OntologyError(f"같은 이름의 피처 {n.id}이(가) 다른 방법({n.data['how']})으로 있습니다. 방법이 드러나는 이름으로 나눠 주세요")
                for f in dict.fromkeys(seen):  # 같은 피처의 이유가 늘어난 것
                    if f not in {newest(store, x) for x in store.out(n.id, "derived_from")}:
                        store.add_edge(Edge(n.id, "derived_from", f, provenance, author))
                return n.id, False
        xid = next_id(store, "feat")
        store.add_node(Node(xid, "feature", title, why, provenance, author, {"dataset": dataset, "how": how, "columns": columns}, dataset))
        for f in dict.fromkeys(seen):
            store.add_edge(Edge(xid, "derived_from", f, provenance, author))
    return xid, True


def link_feature(store: OntologyStore, experiment: str, feature: str, kind: str = "adds", provenance: str = "llm", author: str = "AI") -> bool:
    """이미 기록한 실험이 앞 실험에 견주어 피처를 넣었는지 뺐는지 남긴다. 이미 있으면 False."""
    if kind not in TRIES:
        raise OntologyError(f"kind는 {', '.join(f'{k}({v})' for k, v in TRIES.items())} 중 하나여야 합니다")
    with store.transaction():
        exp = _get(store, experiment, "experiment", "실험")
        check_features(store, exp.data["dataset"], [feature], None)
        if store.edges(experiment, kind, feature):
            return False
        if store.edges(experiment, next(k for k in TRIES if k != kind), feature):
            raise OntologyError(f"{experiment}은(는) 이미 {feature}을(를) {'뺀' if kind == 'adds' else '넣은'} 실험으로 이어져 있습니다")
        store.add_edge(Edge(experiment, kind, feature, provenance, author))
    return True


# 읽기 -----------------------------------------------------------------------


@dataclass
class Try:
    """피처를 넣거나 뺀 실험 하나."""
    id: str
    off: bool           # 피처를 뺀 실험
    outcome: str        # 그 실험의 결과. 뒤집지 않은 것
    diff: float | None
    alone: bool         # 이 피처만 바꿨다. 아니면 효과를 가릴 수 없다

    @property
    def told(self) -> str | None:
        """이 실험이 피처에 대해 알려 주는 것. 뺐더니 나빠졌으면 피처는 도움이 된 것이다."""
        if self.outcome not in ("improved", "worsened", "equivalent", "unclear"):
            return None
        return (FLIP.get(self.outcome, self.outcome) if self.off else self.outcome) if self.alone else "unclear"


@dataclass
class Feature:
    node: Node
    findings: list[str]
    tries: list[Try] = field(default_factory=list)

    @property
    def effect(self) -> str:
        told = {t.told for t in self.tries} - {None}
        if not told:
            return "new"
        if {"improved", "worsened"} <= told:
            return "mixed"
        return "helped" if "improved" in told else "hurt" if "worsened" in told else "same" if told == {"equivalent"} else "unclear"


def _alone(store: OntologyStore, exp: str, off: bool) -> bool:
    """설정을 하나만 바꿨거나, 바뀐 것이 모두 피처와 함께 생기거나 사라진 설정이면 피처의 효과로 볼 수 있다."""
    changes = [store.get(i).data for i in store.out(exp, "applies")]
    return len(store.out(exp, "compared_to")) <= 1 and (len(changes) <= 1 or all(c["after" if off else "before"] is None for c in changes))


def features(store: OntologyStore) -> list[Feature]:
    touched = Counter(e.src for rel in TRIES for e in store.edges(rel=rel))
    out = {n.id: Feature(n, list(dict.fromkeys(newest(store, f) for f in store.out(n.id, "derived_from")))) for n in store.nodes("feature")}
    order = {n.id: i for i, n in enumerate(store.nodes("experiment"))}
    for rel in TRIES:
        for e in store.edges(rel=rel):
            res = store.get(store.one(e.src, "produced")).data
            alone = touched[e.src] == 1 and _alone(store, e.src, rel == "removes")
            out[e.dst].tries.append(Try(e.src, rel == "removes", res["outcome"], res.get("diff"), alone))
    for x in out.values():
        x.tries.sort(key=lambda t: order[t.id])
    return list(out.values())


def _try(t: Try) -> str:
    return f"{t.id} {'뺐을 때 ' if t.off else ''}{OUTCOMES[t.outcome]}" + (f" {num(t.diff, True)}" if t.diff is not None else "") + ("" if t.alone else ", 다른 것도 함께 바꿈")


def feature_line(x: Feature) -> str:
    n = x.node
    return " | ".join([f"{n.id} {n.title}: {EFFECTS[x.effect]}" + (f" ({'; '.join(map(_try, x.tries))})" if x.tries else ""), f"방법: {n.data['how']}",
                       *([f"열: {n.data['columns']}"] if n.data["columns"] else []), *([f"이유: {n.body}"] if n.body else []),
                       *([f"발견 {', '.join(x.findings)}"] if x.findings else [])])


def _finding_line(store: OntologyStore, n: Node, made: list[Feature], full: bool) -> list[str]:
    d = n.data
    cols = d["columns"] if full or len(d["columns"]) < 9 else [*d["columns"][:8], f"외 {len(d['columns']) - 8}개"]
    out = [f"{n.id} [{d['dataset']}] {n.title}", f"  {n.body}", f"  본 열: {', '.join(cols)} | 본 행: {SCOPES[d['rows']]}" + (f" {d['n_rows']}행" if d.get("n_rows") else "")]
    if full:
        out.append(f"  기록: {SOURCES[d['source']]}, {n.generator}, {n.created_at}")
        out += [f"  나온 실험: {', '.join(e)}"] if (e := store.out(n.id, "observed_in")) else []
        out += [f"  대체한 이전 발견: {', '.join(e)}"] if (e := store.out(n.id, "supersedes")) else []
        out += [f"  차트({numbers(d['chart'])})"] if d.get("chart") else []
    return out + [f"  피처 {feature_line(x)}" for x in made]


def _warn(found: list[Node]) -> list[str]:
    return ["시험용 행까지 보고 알게 된 발견으로 고른 피처의 점수는 실제보다 좋게 나올 수 있습니다."] if any(n.data["rows"] == "all" for n in found) else []


def search(store: OntologyStore, *, dataset: str | None = None, text: str | None = None, effect: str | None = None, id: str | None = None, limit: int = 30) -> str:
    """발견과 그것으로 만든 피처. 발견 없이 만든 피처는 뒤에 따로 적는다."""
    every, found = features(store), store.nodes("finding")
    if id:
        if x := next((x for x in every if x.node.id == id), None):
            return feature_line(x)
        node = _get(store, newest(store, id), "finding", "발견")
        return "\n".join(([f"{id}은(는) {node.id}(으)로 고쳐 썼습니다."] if node.id != id else []) + _finding_line(store, node, [x for x in every if node.id in x.findings], True) + _warn([node]))
    if not found and not every:
        return "아직 발견과 피처가 없습니다. 데이터를 분석해 알게 된 것은 add_finding으로 남기세요."
    if dataset:
        names = sorted({n.data["dataset"] for n in [*found, *(x.node for x in every)]})
        if dataset not in names:
            raise OntologyError(f"데이터 '{dataset}'의 발견이나 피처가 없습니다. 있는 것: {', '.join(names)}")
        found, every = [n for n in found if n.data["dataset"] == dataset], [x for x in every if x.node.data["dataset"] == dataset]
    if effect:
        if effect not in EFFECTS:
            raise OntologyError(f"effect는 {', '.join(EFFECTS)} 중 하나여야 합니다")
        every = [x for x in every if x.effect == effect]
        found = [n for n in found if any(n.id in x.findings for x in every)]
    if text:
        has = lambda *parts: text.casefold() in " ".join(parts).casefold()
        hit = {x.node.id for x in every if has(x.node.title, x.node.body, x.node.data["how"], x.node.data["columns"])}
        near = {n.id for n in found if has(n.title, n.body, *n.data["columns"])}
        found = [n for n in found if n.id in near or any(n.id in x.findings for x in every if x.node.id in hit)]
        every = [x for x in every if x.node.id in hit or near & set(x.findings)]
    alone = [x for x in every if not x.findings]
    if not found and not alone:
        return "조건에 맞는 발견과 피처가 없습니다."
    limit = max(1, min(int(limit), 100))
    out = [f"발견 {len(found)}개, 피처 {len(every)}개" + (f". 앞의 {limit}개만" if len(found) > limit else "")]
    for n in found[:limit]:
        out += _finding_line(store, n, [x for x in every if n.id in x.findings], False)
    out += _warn(found[:limit])
    if alone:
        out += ["발견 없이 만든 피처:", *(f"  {feature_line(x)}" for x in alone[:limit])]
    return "\n".join(out)


def overview(store: OntologyStore) -> list[str]:
    """전체 요약에 넣을 줄."""
    every, found, picked, out = features(store), store.nodes("finding"), choices(store), []
    for name in dict.fromkeys(n.data["dataset"] for n in [*found, *(x.node for x in every)]):
        fs, xs = [n for n in found if n.data["dataset"] == name], [x for x in every if x.node.data["dataset"] == name]
        out.append(f"[{name}] 데이터에서 알게 된 것 {len(fs)}개" + (f", 그 밖에 {len(fs) - 12}개는 search_findings로 보기" if len(fs) > 12 else "") + ("" if not xs else f". 피처 {len(xs)}개: " + ", ".join(
            f"{EFFECTS[k]} {n}" for k in EFFECTS if (n := sum(x.effect == k for x in xs)))))
        out += [f"  {n.id} {n.title}" for n in fs[-12:]]
        out += [f"  {x.node.id} {x.node.title}: {EFFECTS[x.effect]}" for x in xs if x.tries][-12:]
    todo = [x for x in every if not x.tries]
    for value, head in (("go", "사용자가 화면에서 실험하기로 고른 피처"), ("", "아직 실험하지 않은 피처"), ("drop", "사용자가 보류한 피처. 다시 권하지 않는다")):
        if some := [x for x in todo if picked.get(x.node.id, ("",))[0] == value]:
            out += [f"{head} {len(some)}개:", *(f"  {feature_line(x)}" + (f" | 사용자의 말: {picked[x.node.id][1]}" if picked.get(x.node.id, ("", ""))[1] else "") for x in some[:10])]
    return out
