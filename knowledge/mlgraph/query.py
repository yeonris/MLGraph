"""기록을 읽어 짧은 글로 돌려준다. AI가 읽는 글이라 군더더기 없이 id와 숫자를 앞세운다."""

from __future__ import annotations

import difflib
from collections import Counter
from dataclasses import dataclass, field
from typing import Any

from mlgraph_knowledge.schema import LINKS, OUTCOMES, PROVENANCE, VERDICTS, Node
from mlgraph_knowledge.store import OntologyError, OntologyStore

from . import data, directions, rules
from .layers import outline
from .record import (EXPECT, PARTS, SOURCES, against_text, change_title, choices, config_changes, contrast, decisions, interpretations, is_decision, is_note, num, show,
                     summaries, unseen)

SORTS = {"recent": "최근 순", "best": "점수가 좋은 순", "worst": "점수가 나쁜 순", "overfit": "학습 점수와 시험 점수의 차이가 큰 순"}


@dataclass
class Row:
    node: Node
    result: dict[str, Any]
    text: str
    changes: list[dict[str, Any]] = field(default_factory=list)
    parents: list[str] = field(default_factory=list)  # 합친 실험이면 여럿. 첫 번째가 판정의 기준
    hypothesis: Node | None = None
    verdict: str | None = None
    reading: Node | None = None  # 이 실험의 해석
    links: list[tuple[str, str, str]] = field(default_factory=list)  # (종류, 앞선 실험, 메모). 점수 비교가 아닌 연결

    @property
    def id(self) -> str:
        return self.node.id

    @property
    def parent(self) -> str | None:
        return self.parents[0] if self.parents else None

    @property
    def dataset(self) -> str:
        return self.node.data["dataset"]

    @property
    def config(self) -> dict[str, Any]:
        return self.node.data["config"]

    @property
    def goodness(self) -> float | None:
        """클수록 좋은 쪽으로 맞춘 점수."""
        if "mean" not in self.result:
            return None
        return self.result["mean"] if self.result.get("higher_is_better", True) else -self.result["mean"]

    @property
    def overfit(self) -> float | None:
        if "mean" not in self.result or "train_mean" not in self.result:
            return None
        gap = self.result["train_mean"] - self.result["mean"]
        return gap if self.result.get("higher_is_better", True) else -gap


def rows(store: OntologyStore) -> list[Row]:
    out, read = [], interpretations(store)
    links: dict[str, list[tuple[str, str, str]]] = {}
    for kind in LINKS:
        for e in store.edges(rel=kind):
            links.setdefault(e.src, []).append((kind, e.dst, e.data.get("note", "")))
    for n in store.nodes("experiment"):
        res = store.get(store.one(n.id, "produced"))
        hyp = store.one(n.id, "tests")
        out.append(Row(n, res.data, res.body, [store.get(c).data for c in store.out(n.id, "applies")],
                       store.out(n.id, "compared_to"), store.get(hyp) if hyp else None,
                       next((e.rel for e in store.edges(src=res.id, dst=hyp) if e.rel in VERDICTS), None) if hyp else None,
                       next(iter(read.get(n.id, [])), None), links.get(n.id, [])))
    return out


def line(r: Row) -> str:
    what = ", ".join(change_title(c) for c in r.changes) or r.node.title
    parts = [f"{r.id} [{r.dataset}] {what}", r.text]
    if r.hypothesis:
        parts.append(f"가설 {r.hypothesis.id} {VERDICTS[r.verdict]}")
    if r.node.data.get("source") == "reported":
        parts.append(SOURCES["reported"])
    if r.reading:
        parts.append(f"해석: {r.reading.title}")
    return " | ".join(parts)


def _known(name: str, value: str, known: list[str]) -> None:
    if value not in known:
        raise OntologyError(f"{name} '{value}'이(가) 기록에 없습니다. 있는 것: {', '.join(known[:40]) or '없음'}")


def search(store: OntologyStore, *, dataset: str | None = None, changed: str | None = None, uses: dict[str, Any] | None = None,
           outcome: str | None = None, verdict: str | None = None, hypothesis: str | None = None, text: str | None = None,
           min_score: float | None = None, max_score: float | None = None, sort: str = "recent", limit: int = 20) -> str:
    found = everything = rows(store)
    if not found:
        return "아직 실험이 없습니다."
    if sort not in SORTS:
        raise OntologyError(f"sort는 {', '.join(SORTS)} 중 하나여야 합니다")
    if dataset:
        _known("데이터", dataset, sorted({r.dataset for r in everything}))
        found = [r for r in found if r.dataset == dataset]
    if changed:
        _known("바꾼 설정", changed, sorted({c["param"] for r in everything for c in r.changes}))
        found = [r for r in found if any(c["param"] == changed for c in r.changes)]
    for k, v in (uses or {}).items():
        _known("설정", k, sorted({k for r in everything for k in r.config}))
        found = [r for r in found if k in r.config and (r.config[k] == v and isinstance(r.config[k], bool) == isinstance(v, bool)
                                                        or str(r.config[k]).lower() == str(v).lower() or show(r.config[k]) == str(v))]
    if outcome:
        _known("결과", outcome, list(OUTCOMES))
        found = [r for r in found if r.result["outcome"] == outcome]
    if verdict:
        _known("판정", verdict, list(VERDICTS))
        found = [r for r in found if r.verdict == verdict]
    if hypothesis:
        _known("가설", hypothesis, [n.id for n in store.nodes("hypothesis")])
        found = [r for r in found if r.hypothesis and r.hypothesis.id == hypothesis]
    if text:
        found = [r for r in found if text.lower() in f"{r.node.title} {r.node.body} {r.text} {r.config} {r.reading.title if r.reading else ''} {r.reading.body if r.reading else ''}".lower()]
    if min_score is not None or max_score is not None:
        if len({(r.dataset, r.result.get("metric")) for r in found if "mean" in r.result}) > 1:
            raise OntologyError("데이터나 지표가 여러 가지라 점수로 거를 수 없습니다. dataset을 정해 주세요")
        found = [r for r in found if "mean" in r.result and (min_score is None or r.result["mean"] >= min_score)
                 and (max_score is None or r.result["mean"] <= max_score)]

    total = len(found)
    if sort == "recent":
        found = found[::-1]
    elif sort == "overfit":
        found = sorted((r for r in found if r.overfit is not None), key=lambda r: -r.overfit)
    else:  # 데이터와 지표가 다른 점수는 한 줄로 세우지 않는다
        groups: dict[Any, list[Row]] = {}
        for r in found:
            if r.goodness is not None:
                groups.setdefault((r.dataset, r.result["metric"]), []).append(r)
        found = [r for g in groups.values() for r in sorted(g, key=lambda r: r.goodness, reverse=sort == "best")]
    if not found:
        return f"조건에 맞는 실험이 없습니다. 전체 {len(everything)}개를 찾아봤습니다."
    limit = max(1, min(int(limit), 100))
    head = f"조건에 맞는 실험 {total}개" + (f" 가운데 {limit}개, " if len(found) > limit else ", ") + SORTS[sort]
    if len(found) < total:
        head += f" (점수가 없는 {total - len(found)}개는 뺌)"
    return "\n".join([head, *(line(r) for r in found[:limit])])


def _claims(store: OntologyStore, nodes: list[Node]) -> list[str]:
    return [f"{n.id} ({PROVENANCE[n.provenance]}, {n.generator}) {n.title}" + (f" {n.body}" if n.body else "")
            + f" | 근거 {', '.join(store.out(n.id, 'evidence'))}" for n in nodes]


def experiment(store: OntologyStore, exp_id: str) -> str:
    all_rows = {r.id: r for r in rows(store)}
    _known("실험", exp_id, list(all_rows))
    r = all_rows[exp_id]
    d, res = r.node.data, r.result
    out = [f"{r.id} {r.node.title}", f"기록: {SOURCES.get(d.get('source'), r.node.generator)}, {r.node.created_at}", f"결과: {r.text}"]
    if res.get("n_train") or res.get("n_test"):
        out.append("행 수: " + ", ".join(f"{t} {res[k]}행" for t, k in (("학습", "n_train"), ("시험", "n_test")) if res.get(k)))
    if res.get("margin"):
        out.append(f"의미 있는 차이의 크기(margin): {res['margin']:g}. 구간이 모두 이 안에 들면 '차이 없음', 0을 포함하면서 벗어나면 '차이 불분명'")
    if res.get("scores"):
        names = res.get("seeds") or range(1, len(res["scores"]) + 1)
        out.append(("시드별 점수: " if res.get("seeds") else "점수: ") + ", ".join(f"{s}={num(v)}" for s, v in zip(names, res["scores"])))
    if res.get("other_metrics"):
        out.append("다른 지표: " + ", ".join(f"{k} {v:g}" for k, v in res["other_metrics"].items()))
    if len(r.parents) > 1:
        out.append(f"합친 실험: {', '.join(r.parents)}. 판정 기준은 평균이 가장 좋은 {r.parent}")
        out += [f"  {against_text(c)}" + (f", 95% 구간 {num(c['ci'][0], True)} ~ {num(c['ci'][1], True)}" if c.get("ci") else "") for c in res.get("combined", [])]
    elif r.parent:
        out.append(f"앞 실험: {r.parent}, 바꾼 것: {'; '.join(map(change_title, r.changes)) or '없음'}")
    def linked(found: list[tuple[str, str, str]]) -> str:
        return "; ".join(f"{LINKS[k]} " + ", ".join(i + (f"({note})" if note else "") for kind, i, note in found if kind == k)
                         for k in LINKS if any(kind == k for kind, *_ in found))

    if r.links:
        out.append(f"이어진 앞선 실험(점수 비교 아님): {linked(r.links)}")
    if back := [(k, x.id, note) for x in all_rows.values() for k, i, note in x.links if i == exp_id]:
        out.append(f"이 실험을 가리키는 연결: {linked(back)}")
    if r.hypothesis:
        out.append(f"가설: {r.hypothesis.id} {r.hypothesis.title} → {VERDICTS[r.verdict]}")
    for rel, head in (("adds", "넣은 피처"), ("removes", "뺀 피처")):
        if used := [store.get(i) for i in store.out(exp_id, rel)]:
            out.append(f"{head}: " + ", ".join(f"{n.id} {n.title}" for n in used))
    if found := store.into(exp_id, "observed_in"):
        out.append("이 실험에서 나온 발견: " + ", ".join(f"{i} {store.get(i).title}" for i in found))
    if n := r.reading:
        out.append(f"해석 {n.id} ({PROVENANCE[n.provenance]}, {n.generator}): {n.title}. {n.body}")
    out += [f"사용자가 정한 것: {d}" for d in decisions(store) if d.experiment == exp_id]
    if r.node.body:
        out.append(f"메모: {r.node.body}")
    out.append("설정: " + ", ".join(f"{k}={show(v)}" for k, v in r.config.items()))
    if c := d.get("code"):
        out.append("코드: " + ", ".join(str(x) for x in (c.get("script"), c.get("commit", "")[:10], "커밋 안 된 변경 있음" if c.get("uncommitted") else "") if x))
    out += ["모델 구조:", *("  " + x for x in outline(d["structure"]))] if d.get("structure") else ["모델 구조: 기록 없음"]
    if kids := [x.id for x in all_rows.values() if exp_id in x.parents]:
        out.append(f"이 실험에서 이어진 실험: {', '.join(kids)}")
    cited = set(store.into(exp_id, "evidence"))
    if claims := _claims(store, [n for k in ("lesson", "proposal") for n in store.nodes(k) if n.id in cited and not is_note(n) and not is_decision(n)]):
        out += ["이 실험을 근거로 든 글:", *("  " + c for c in claims)]
    return "\n".join(out)


def compare(store: OntologyStore, a: str, b: str) -> str:
    """b를 기준으로 a가 어떻게 다른지."""
    all_rows = {r.id: r for r in rows(store)}
    for x in (a, b):
        _known("실험", x, list(all_rows))
    if a == b:
        raise OntologyError("서로 다른 실험 두 개를 주세요")
    x, y = all_rows[a], all_rows[b]
    out = [f"{r.id}: {r.text}" + (f" 해석: {r.reading.title}" if r.reading else "") for r in (x, y)]
    if x.dataset != y.dataset:
        out.append(f"데이터가 다릅니다({x.dataset}, {y.dataset}). 점수 차이는 뜻이 없습니다.")
    else:
        c = contrast(x.result, y.result)
        if c.diff is not None:
            up = x.result.get("higher_is_better", True)
            out.append(f"{x.result['metric']} 차이({a} - {b}): {num(c.diff, True)}, {'클' if up else '작을'}수록 좋음")
        if c.ci:
            from mlgraph_knowledge.stats import outcome
            kind = outcome(c.better, x.result.get("margin", 0.0))
            out.append(f"95% 구간 {num(c.ci[0], True)} ~ {num(c.ci[1], True)}: {b}을(를) 기준으로 {OUTCOMES[kind]}")
        else:
            out.append(f"구간 없음: {c.why_no_ci}")
    diff = config_changes(y.config, x.config)
    out.append(f"다른 설정({b} → {a}): " + ("; ".join(map(change_title, diff)) or "없음"))
    sx, sy = x.node.data.get("structure"), y.node.data.get("structure")
    if sx and sy:
        lines = [d for d in difflib.unified_diff(outline(sy), outline(sx), lineterm="", n=0) if not d.startswith(("---", "+++", "@@"))]
        out += [f"다른 구조(-는 {b}, +는 {a}):", *lines] if lines else ["모델 구조: 같음"]
    else:
        out.append(f"모델 구조: {', '.join(i for i, s in ((a, sx), (b, sy)) if not s)}에 기록 없음")
    return "\n".join(out)


def stuck(store: OntologyStore, exp_id: str) -> list[str]:
    """방금 한 실험까지 한 방향에만 머물렀으면 할 말. 다른 방향 제안이 이미 있으면 되풀이하지 않는다."""
    for d in directions.look(store, rows(store)).values():
        if d.stuck and d.stuck.ids[-1] == exp_id and not d.other:
            return directions.advice(d)
    return []


def overview(store: OntologyStore) -> str:
    all_rows = rows(store)
    ways = directions.look(store, all_rows)
    hyps = store.nodes("hypothesis")
    seen, kept = data.overview(store), rules.overview(store)
    if not all_rows and not hyps and not seen:
        return "\n".join(kept) + ("\n" if kept else "") + "아직 기록이 없습니다. 학습 코드에 mlgraph.run을 넣거나 record_experiment로 첫 실험을 남기세요."
    out, gaps = kept, []
    if held := [(name, lines) for name, d in ways.items() if (lines := directions.advice(d))]:
        out += ["한곳에 머물러 있음:", *(line for name, lines in held for line in (f"  [{name}] {lines[0]}", *("  " + x for x in lines[1:])))]
    datasets: dict[str, list[Row]] = {}
    for r in all_rows:
        datasets.setdefault(r.dataset, []).append(r)
    for name, rs in datasets.items():
        out.append(f"[{name}] 실험 {len(rs)}개: " + ", ".join(f"{OUTCOMES[k]} {n}" for k, n in Counter(r.result["outcome"] for r in rs).items()))
        for metric in dict.fromkeys(r.result["metric"] for r in rs if "mean" in r.result):
            done = [r for r in rs if r.result.get("metric") == metric and r.goodness is not None]
            top = max(done, key=lambda r: r.goodness)
            sure = max((r for r in done if r.result["outcome"] == "improved"), key=lambda r: r.goodness, default=None)
            out.append(f"  {metric} 평균 1위 {top.id} {num(top.result['mean'])}" + (
                f", 앞 실험보다 나아졌다고 확인된 것 중 1위 {sure.id} {num(sure.result['mean'])}" if sure and sure is not top else ""))
            if not any(r.result.get("margin") for r in done):
                gaps.append(f"{name}의 {metric}: 의미 있는 차이의 크기(margin)를 정하지 않음")
        if ties := Counter(k for r in rs for k, *_ in r.links):
            out.append("  점수 비교가 아닌 연결: " + ", ".join(f"{LINKS[k]} {ties[k]}" for k in LINKS if ties[k]))
        values: dict[str, list[str]] = {}
        for r in rs:
            for k, v in r.config.items():
                if show(v) not in values.setdefault(k, []):
                    values[k].append(show(v))
        out.append("  써 본 설정: " + "; ".join(f"{k}={'|'.join(v[:8])}{'|…' if len(v) > 8 else ''}" for k, v in list(values.items())[:30]))
        if line := directions.summary(ways[name]):
            out.append(line)

    untold, sums = [], summaries(store)
    for name in datasets:
        if name in sums:
            n = sums[name]
            out += [f"[{name}] 요약 ({PROVENANCE[n.provenance]}, {n.generator}):", *(f"  {PARTS[k]}: {v}" for k, v in n.data["parts"].items() if v)]
            if new := unseen(store, n):
                gaps.append(f"{name}의 요약에 {', '.join(new[-10:])}이(가) 빠져 있음. write_summary로 다시 쓰기")
        elif len(datasets[name]) >= 3:
            gaps.append(f"{name}의 요약이 없음. write_summary로 쓰기")
    out += seen
    lessons, tests = [n for n in store.nodes("lesson") if not is_note(n) and not is_decision(n)], {h.id: [r for r in all_rows if r.hypothesis and r.hypothesis.id == h.id] for h in hyps}
    if hyps:
        out.append(f"가설 {len(hyps)}개:")
    for h in hyps:
        count = Counter(r.verdict for r in tests[h.id])
        state = ", ".join(f"{VERDICTS[v]} {count[v]}" for v in VERDICTS if count[v]) or "실험 없음"
        out.append(f"  {h.id} {h.title} (예상: {EXPECT.get(h.data.get('expect'), '?')}) {state}")
        about = set(store.into(h.id, "about"))
        mine = [n for n in lessons if n.id in about and n.provenance != "human"]
        ids = {r.id for r in tests[h.id]}
        if ids and not mine:
            untold.append(h.id)
        elif mine and (new := ids - set(store.out(mine[-1].id, "evidence"))):
            gaps.append(f"{h.id}: 결론 {mine[-1].id}이(가) 새 실험 {', '.join(sorted(new))}을(를) 보지 않고 쓴 글임")
    humans = [n for n in lessons if n.provenance == "human"]
    if humans:
        out += ["사용자 의견:", *("  " + c for c in _claims(store, humans[-10:]))]
    if decided := [d for d in decisions(store) if not d.run]:
        out += [f"실험을 보고 사용자가 정한 것 {len(decided)}개" + (" (최근 10개만)" if len(decided) > 10 else "") + ":", *(f"  {d}" for d in decided[-10:])]
    if others := [n for n in lessons if n.provenance != "human"]:
        out += [f"결론 {len(others)}개 (AI나 규칙의 해석):", *("  " + c for c in _claims(store, others[-15:]))]
    if todo := [p for p in store.nodes("proposal") if not store.out(p.id, "leads_to")]:
        todo.sort(key=lambda p: p.data.get("priority", 9))
        picked = choices(store)
        for value, head in (("go", "사용자가 실행하기로 고른 제안"), ("", "아직 하지 않은 제안"), ("drop", "사용자가 보류한 제안. 다시 권하지 않는다")):
            if some := [p for p in todo if picked.get(p.id, ("",))[0] == value]:
                out += [f"{head} {len(some)}개:", *("  " + c + (f" | 사용자의 말: {picked[p.id][1]}" if picked.get(p.id, ("", ""))[1] else "") for p, c in zip(some, _claims(store, some[:10])))]
    if silent := [r.id for r in all_rows if not r.reading and "finding" not in r.result]:
        gaps.append(f"해석이 없는 실험 {len(silent)}개: {', '.join(silent[-10:])}" + (" (최근 10개만)" if len(silent) > 10 else ""))
    if untold:
        gaps.append(f"실험은 있는데 결론이 없는 가설: {', '.join(untold)}")
    if gaps:
        out += ["빈틈:", *(f"  {g}" for g in gaps[:20])]
    return "\n".join(out)
