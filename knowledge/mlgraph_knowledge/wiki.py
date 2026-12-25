"""온톨로지에서 마크다운 위키를 만들고, 갱신하고, 점검한다.

Karpathy의 LLM Wiki 패턴을 따른다. 원본은 온톨로지, 위키는 거기서 만든 글, 규약은 WIKI.md다.
질문에 답할 때는 파일만 읽으므로 온톨로지가 없어도 동작한다.
"""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import Any

from .bundle import Bundle, Item
from .experiments import DATASETS, PARAMS
from .llm import Provider, check_cites
from .schema import OUTCOMES, PROVENANCE, VERDICTS
from .store import OntologyStore

CONVENTIONS = """# 위키 규약

- 이 폴더의 글은 온톨로지에서 만든다. 사실을 고치려면 글이 아니라 온톨로지에 기록한다.
- 모든 문장은 끝에 근거 실험 링크를 단다. 예: `[bc-02](../experiments/bc-02.md)`
- `>`로 시작하는 줄은 아직 검증하지 않은 전제나 설명이며 사실로 인용하지 않는다.
- 해석에는 (규칙 기반 해석), (LLM의 해석), (사람의 의견) 중 하나를 붙인다. 표시가 없으면 측정된 사실이다.
- 머리말의 source_hash는 글을 만들 때 쓴 원본의 지문이다. 지금 원본과 다르면 낡은 글이다.
- 손으로 고친 페이지는 자동으로 덮어쓰지 않고 점검에서 알린다.
- index.md는 모든 페이지의 목록이고, log.md는 덧붙이기만 하는 작업 기록이다.
"""
FOLDERS = {"synthesis": "종합", "hypotheses": "가설", "settings": "설정", "datasets": "데이터셋", "experiments": "실험"}
_CITE = re.compile(r"\[([a-z]{2}-\d{2})\]\((?:\.\./experiments/|)([a-z]{2}-\d{2})\.md\)")
_LINK = re.compile(r"\]\(([^)#]+\.md)\)")
_ENTRY = re.compile(r"^- \[(?P<title>.+?)\]\((?P<path>[^)]+)\): (?P<summary>.*)$")


@dataclass
class Line:
    text: str
    cites: list[str] = field(default_factory=list)  # 비어 있으면 전제나 설명


@dataclass
class Plan:
    """페이지에 들어갈 사실. LLM을 부르지 않고 계산하므로 낡았는지 싸게 확인할 수 있다."""

    path: str
    title: str
    summary: str
    sections: list[tuple[str, list[Line]]]
    related: list[tuple[str, str]] = field(default_factory=list)

    @property
    def sources(self) -> list[str]:
        return sorted({c for _, lines in self.sections for ln in lines for c in ln.cites})

    @property
    def hash(self) -> str:
        raw = json.dumps([self.title, self.summary, [(h, [(x.text, x.cites) for x in ls]) for h, ls in self.sections],
                          self.related], ensure_ascii=False)
        return hashlib.sha256(raw.encode()).hexdigest()[:12]


def plan_pages(store: OntologyStore) -> list[Plan]:
    rows = store.experiment_rows()
    by_id = {r["id"]: r for r in rows}
    lessons, proposals = store.nodes("lesson"), store.nodes("proposal")
    hyps = {h.id: h for h in store.nodes("hypothesis")}
    evidence = {n.id: store.out(n.id, "evidence") for n in lessons + proposals}
    about = {n.id: store.one(n.id, "about") for n in lessons}
    source = {n.id: store.into(n.id, "leads_to") for n in proposals}

    def claim(n) -> Line:
        return Line(f"({PROVENANCE[n.provenance]}) {n.title}. {n.body}".strip(), evidence[n.id])

    def short(r) -> Line:
        name = r["change"].title if r["change"] else "기준 실험"
        judged = f" 판정: {VERDICTS[r['verdict']]}." if r["verdict"] else ""
        return Line(f"{DATASETS[r['dataset']]['label']} · {name}: {r['result_text']}{judged}", [r["id"]])

    def hyp_link(h: str) -> tuple[str, str]:
        return hyps[h].title, f"hypotheses/{h}.md"

    pages = []
    for r in rows:
        sections = [("설정", [Line(r["body"], [r["id"]])]), ("결과", [Line(r["result_text"], [r["id"]])])]
        related = [(DATASETS[r["dataset"]]["label"], f"datasets/{r['dataset']}.md")]
        if r["change"]:
            sections[0][1].insert(0, Line(f"{r['parent']}에서 바꾼 것은 {r['change'].title}.", [r["id"], r["parent"]]))
            param = r["change"].data["param"]
            related.append((PARAMS[param], f"settings/{param}.md"))
        if r["hypothesis"]:
            sections.append(("판정", [Line(f"가설 '{hyps[r['hypothesis']].title}'에 대한 판정: {VERDICTS[r['verdict']]}.",
                                         [r["id"]])]))
            related.append(hyp_link(r["hypothesis"]))
        mean = f"{r['result']['mean']:.4f}, " if "mean" in r["result"] else ""
        pages.append(Plan(f"experiments/{r['id']}.md", f"{r['id']} {r['title']}",
                          mean + OUTCOMES[r["result"]["outcome"]], sections, related))

    for h in hyps.values():
        tested = [r for r in rows if r["hypothesis"] == h.id]
        mine = [n for n in lessons if about[n.id] == h.id]
        nexts = [n for n in proposals if any(about.get(s) == h.id for s in source[n.id])]
        count = {v: sum(r["verdict"] == v for r in tested) for v in VERDICTS}
        summary = ", ".join(f"{VERDICTS[v]} {c}" for v, c in count.items() if c)
        pages.append(Plan(f"hypotheses/{h.id}.md", h.title, summary, [
            ("교훈", [claim(n) for n in mine]), ("실험별 결과", [short(r) for r in tested]),
            ("다음 제안", [claim(n) for n in nexts]),
            ("전제", [Line(h.body)] + [Line(store.get(a).title) for a in store.out(h.id, "assumes")]),
        ], [(PARAMS[p], f"settings/{p}.md") for p in dict.fromkeys(r["change"].data["param"] for r in tested)]))

    for param, label in PARAMS.items():
        used = [r for r in rows if r["change"] and r["change"].data["param"] == param]
        if used:
            count = {o: sum(r["result"]["outcome"] == o for r in used) for o in OUTCOMES}
            pages.append(Plan(f"settings/{param}.md", f"설정: {label}",
                              f"바꿔 본 실험 {len(used)}개. " + ", ".join(f"{OUTCOMES[o]} {c}" for o, c in count.items() if c),
                              [("바꿔 본 결과", [short(r) for r in used])],
                              [hyp_link(h) for h in dict.fromkeys(r["hypothesis"] for r in used)]))

    for ds, info in DATASETS.items():
        mine = [r for r in rows if r["dataset"] == ds]
        if not mine:
            continue
        done = sorted((r for r in mine if "mean" in r["result"]), key=lambda r: -r["result"]["mean"])
        base = next(r for r in mine if r["parent"] is None)
        pages.append(Plan(f"datasets/{ds}.md", f"데이터셋: {info['label']}",
                          f"실험 {len(mine)}개, 최고 점수 {done[0]['result']['mean']:.4f}, 최저 점수 {done[-1]['result']['mean']:.4f}",
                          [("기준", [Line(base["body"], [base["id"]]), short(base)]),
                           ("점수가 높은 실험", [short(r) for r in done[:3]]),
                           ("점수가 낮은 실험", [short(r) for r in done[-3:]])]))

    def select(test) -> list[Line]:
        return [short(r) for r in rows if test(r)]

    failures = [("실행 실패", select(lambda r: r["result"]["outcome"] == "failed")),
                ("기준보다 나빠진 실험", select(lambda r: r["result"]["outcome"] == "worsened")),
                ("가설이 반박된 실험", select(lambda r: r["verdict"] == "refutes" and r["result"]["outcome"] != "worsened"))]
    unclear = [("판단하지 못한 실험", select(lambda r: r["verdict"] == "inconclusive" and r["result"]["outcome"] != "failed"))]
    wins = [("점수가 오른 변경", select(lambda r: r["result"]["outcome"] == "improved"))]
    todo = [("먼저 할 순서", [claim(n) for n in sorted(proposals, key=lambda n: (n.data.get("priority", 9), n.id))])]
    for name, title, summary, sections in (
        ("failures", "실패한 시도와 이유", "실행 실패, 점수가 나빠진 실험, 반박된 가설", failures),
        ("improvements", "효과가 확인된 변경", "기준보다 점수가 오른 실험", wins),
        ("unclear", "아직 판단하지 못한 것", "신뢰구간이 넓어 결론을 내지 못한 실험", unclear),
        ("next", "다음에 해볼 실험", "교훈에서 나온 다음 제안", todo),
    ):
        sections = [(h, ls) for h, ls in sections if ls]
        if sections:
            hs = dict.fromkeys(by_id[c]["hypothesis"] for _, ls in sections for ln in ls for c in ln.cites)
            pages.append(Plan(f"synthesis/{name}.md", title, summary, sections, [hyp_link(h) for h in hs if h]))
    order = list(FOLDERS)
    return sorted(pages, key=lambda p: (order.index(p.path.split("/")[0]), p.path))


# 쓰기 -----------------------------------------------------------------------


def _digest(body: str) -> str:
    return hashlib.sha256(body.encode()).hexdigest()[:12]


def _cites(ids: list[str], path: str) -> str:
    prefix = "" if path.startswith("experiments/") else "../experiments/"
    return " ".join(f"[{i}]({prefix}{i}.md)" for i in ids)


def render(plan: Plan, provider: Provider) -> str:
    facts = [{"text": ln.text, "cites": ln.cites} for _, lines in plan.sections for ln in lines if ln.cites]
    out = [f"# {plan.title}", ""]
    # 요약은 여러 실험을 묶는 페이지에만 쓴다. 규칙 기반 요약은 아래 내용을 되풀이할 뿐이라 넣지 않는다.
    if provider.provenance == "llm" and len(plan.sources) > 1:
        sentences = provider.run("page_summary", {"title": plan.title, "facts": facts})["sentences"]
        check_cites(sentences, plan.sources)
        out += ["## 요약", ""]
        out += [f"- ({PROVENANCE['llm']}) {s['text']} {_cites(s['cites'], plan.path)}" for s in sentences] + [""]
    for heading, lines in plan.sections:
        if lines:
            out += [f"## {heading}", ""]
            out += [f"- {ln.text} {_cites(ln.cites, plan.path)}" if ln.cites else f"> {ln.text}\n" for ln in lines]
            out.append("")
    if plan.related:
        out += ["관련: " + ", ".join(f"[{t}](../{p})" for t, p in plan.related), ""]
    body = "\n".join(out)
    head = {"title": plan.title, "summary": plan.summary, "sources": plan.sources, "source_hash": plan.hash,
            "generator": provider.generator, "content_hash": _digest(body)}
    return "---\n" + "\n".join(f"{k}: {json.dumps(v, ensure_ascii=False)}" for k, v in head.items()) + "\n---\n" + body


def read_page(path: Path) -> tuple[dict[str, Any], str]:
    text = path.read_text(encoding="utf-8")
    if not text.startswith("---\n") or "\n---\n" not in text:
        return {}, text
    head, body = text[4:].split("\n---\n", 1)
    meta = {}
    for line in head.splitlines():
        key, _, value = line.partition(": ")
        try:
            meta[key] = json.loads(value)
        except json.JSONDecodeError:
            meta[key] = value
    return meta, body


def _pages(root: Path) -> list[Path]:
    return sorted(p for f in FOLDERS for p in (root / f).glob("*.md"))


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def update(store: OntologyStore, provider: Provider, root: Path, today: str | None = None) -> dict[str, list[str]]:
    """원본이 바뀐 페이지만 다시 쓴다. 바뀌지 않은 페이지에는 LLM을 부르지 않는다."""
    today = today or date.today().isoformat()
    plans = plan_pages(store)
    report: dict[str, list[str]] = {"created": [], "updated": [], "removed": [], "kept_by_hand": []}
    for plan in plans:
        target = root / plan.path
        if target.exists():
            meta, body = read_page(target)
            if meta.get("content_hash") != _digest(body):
                report["kept_by_hand"].append(plan.path)
                continue
            if meta.get("source_hash") == plan.hash and meta.get("generator") == provider.generator:
                continue
        report["updated" if target.exists() else "created"].append(plan.path)
        _write(target, render(plan, provider))
    wanted = {p.path for p in plans}
    for path in _pages(root):
        rel = path.relative_to(root).as_posix()
        if rel not in wanted:
            meta, body = read_page(path)
            if meta.get("content_hash") == _digest(body):
                path.unlink()
                report["removed"].append(rel)
            else:
                report["kept_by_hand"].append(rel)

    index = ["# 실험 위키 색인", ""]
    for folder, label in FOLDERS.items():
        entries = [p for p in plans if p.path.startswith(folder + "/")]
        if entries:
            index += [f"## {label}", ""]
            index += [f"- [{p.title}]({p.path}): {p.summary} (근거 {len(p.sources)}개)" for p in entries] + [""]
    _write(root / "index.md", "\n".join(index))
    _write(root / "WIKI.md", CONVENTIONS)
    if any(report[k] for k in ("created", "updated", "removed")):
        log = root / "log.md"
        old = log.read_text(encoding="utf-8") if log.exists() else "# 작업 기록\n"
        _write(log, old + (f"\n## [{today}] ingest | 실험 {len(store.nodes('experiment'))}개 기준\n\n"
                           f"새 페이지 {len(report['created'])}개, 고친 페이지 {len(report['updated'])}개, "
                           f"지운 페이지 {len(report['removed'])}개. 작성: {provider.generator}\n"))
    return report


# 점검 -----------------------------------------------------------------------


def lint(store: OntologyStore, root: Path) -> list[dict[str, str]]:
    """error는 고쳐야 하는 문제, notice는 사람이 읽고 판단할 거리다."""
    found: list[dict[str, str]] = []

    def add(level: str, kind: str, where: str, message: str) -> None:
        found.append({"level": level, "kind": kind, "where": where, "message": message})

    rows = {r["id"]: r for r in store.experiment_rows()}
    plans = {p.path: p for p in plan_pages(store)}
    present = {p.relative_to(root).as_posix(): p for p in _pages(root)}
    listed = {m["path"] for ln in (root / "index.md").read_text(encoding="utf-8").splitlines()
              if (m := _ENTRY.match(ln))} if (root / "index.md").exists() else set()
    linked: set[str] = set()

    for path in plans.keys() - present.keys():
        add("error", "missing_page", path, "온톨로지에는 있는데 페이지가 없습니다")
    for rel, file in present.items():
        meta, body = read_page(file)
        if rel not in plans:
            add("error", "stale", rel, "원본이 온톨로지에 없는 페이지입니다")
        elif meta.get("source_hash") != plans[rel].hash:
            add("error", "stale", rel, "페이지를 만든 뒤 원본이 바뀌었습니다")
        if meta.get("content_hash") != _digest(body):
            add("error", "edited", rel, "손으로 고친 내용이 있습니다. 사실이라면 온톨로지에 기록하세요")
        if rel not in listed:
            add("error", "orphan", rel, "색인에 없는 페이지입니다")
        for line in body.splitlines():
            cites = [c for pair in _CITE.findall(line) for c in pair[:1]]
            text = line.strip()
            if text and not text.startswith(("#", ">", "관련:")) and not cites:
                add("error", "uncited", rel, f"근거가 없는 문장: {text[:60]}")
            for c in cites:
                if c not in rows:
                    add("error", "broken_cite", rel, f"온톨로지에 없는 실험을 인용합니다: {c}")
            if len(cites) == 1 and cites[0] in rows and (m := re.search(r"판정: (지지함|반박함|판단 불가)", text)):
                actual = VERDICTS.get(rows[cites[0]]["verdict"] or "", "")
                if m[1] != actual:
                    add("error", "contradicts_source", rel, f"{cites[0]}의 판정은 '{actual}'인데 '{m[1]}'라고 썼습니다")
            for target in _LINK.findall(line):
                full = (file.parent / target).resolve()
                if not full.exists():
                    add("error", "broken_link", rel, f"없는 페이지로 가는 링크: {target}")
                elif full != file.resolve():
                    linked.add(full.relative_to(root.resolve()).as_posix())
    for rel in sorted(present.keys() - linked):
        if not rel.startswith(("synthesis/", "datasets/")):
            add("notice", "unlinked", rel, "다른 페이지에서 이 페이지로 오는 링크가 없습니다")

    for h in store.nodes("hypothesis"):
        verdicts = store.verdicts(h.id)
        where = f"hypotheses/{h.id}.md"
        sup, ref = ([e for e, v in verdicts.items() if v == k] for k in ("supports", "refutes"))
        if sup and ref:
            add("notice", "contradiction", where, f"지지하는 실험({', '.join(sup)})과 반박하는 실험({', '.join(ref)})이 함께 있습니다")
        for n in store.nodes("lesson"):
            if h.id in store.out(n.id, "about") and (new := set(verdicts) - set(store.out(n.id, "evidence"))):
                # 사람은 일부 실험만 보고 의견을 낼 수 있으므로 문제로 세지 않는다.
                add("notice" if n.provenance == "human" else "error", "stale_lesson", where, f"교훈 {n.id}은(는) 이후 실험 {', '.join(sorted(new))}을(를) 반영하지 않았습니다")
        if len({rows[e]["dataset"] for e in verdicts}) == 1:
            add("notice", "gap", where, "한 데이터셋에서만 확인했습니다")
    return sorted(found, key=lambda f: (f["level"], f["kind"], f["where"]))


# 질의 -----------------------------------------------------------------------


def query(root: Path, question: str, provider: Provider, limit: int = 3) -> Bundle:
    """색인을 읽고, 페이지를 고르고, 그 페이지를 통째로 읽는다."""
    index = (root / "index.md").read_text(encoding="utf-8")
    entries = [m.groupdict() for ln in index.splitlines() if (m := _ENTRY.match(ln))]
    known = {e["path"] for e in entries}
    paths = provider.run("select_pages", {"question": question, "entries": entries, "limit": limit})["paths"]
    bundle = Bundle("wiki", question, overhead=len(index), note=f"열어 본 페이지: {', '.join(paths) or '없음'}")
    for path in [p for p in paths if p in known][:limit]:
        for line in read_page(root / path)[1].splitlines():
            if line.strip():
                cites = tuple(dict.fromkeys(c for c, _ in _CITE.findall(line)))
                bundle.items.append(Item(line, cites, path, "색인에서 고른 페이지"))
    return bundle
