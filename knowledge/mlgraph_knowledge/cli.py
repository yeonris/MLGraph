"""명령줄. `python -m mlgraph_knowledge all` 하나로 전체를 다시 돌린다."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import compare, wiki
from .layer import LAYERS, KnowledgeLayer
from .llm import make_provider
from .pipeline import WouldLoseWork, run_pipeline
from .schema import Node
from .store import OntologyError, OntologyStore

DEFAULT_ROOT = Path(__file__).resolve().parent.parent / "output"


def _layers(text: str) -> tuple[str, ...]:
    chosen = tuple(t.strip() for t in text.split(",") if t.strip())
    if not chosen or set(chosen) - set(LAYERS):
        raise argparse.ArgumentTypeError(f"다음 중에서 고르세요: {', '.join(LAYERS)}")
    return chosen


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):  # 윈도우 콘솔의 기본 인코딩에서도 한글이 깨지지 않게 한다
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(prog="mlgraph_knowledge", description=__doc__)
    parser.add_argument("--root", type=Path, default=DEFAULT_ROOT, help="결과 폴더")
    parser.add_argument("--llm", choices=("rule", "claude"), default="rule", help="해석과 글쓰기를 맡을 쪽")
    parser.add_argument("--allow-paid", action="store_true", help="비용이 드는 API 호출을 허용")
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("all", help="실험 실행부터 비교까지")
    p.add_argument("--reuse-records", action="store_true", help="실험을 다시 돌리지 않고 저장된 기록을 쓴다")
    p.add_argument("--force", action="store_true", help="사람이 남긴 내용이 있어도 새로 만든다")
    p.add_argument("--workers", type=int, help="동시에 돌릴 프로세스 수(기본: 코어의 절반)")
    p = sub.add_parser("ask", help="켜 둔 방식마다 따로 근거를 찾는다")
    p.add_argument("question")
    p.add_argument("--layers", type=_layers, default=LAYERS, help="쉼표로 구분. 예: ontology,graphrag")
    p.add_argument("--answer", action="store_true", help="근거로 짧은 답도 쓴다")
    p.add_argument("--json", action="store_true")
    p = sub.add_parser("refresh", help="위키와 GraphRAG 색인을 온톨로지에 맞춘다")
    p.add_argument("--layers", type=_layers, default=LAYERS)
    sub.add_parser("lint", help="위키의 낡은 글, 모순, 끊긴 근거를 찾는다")
    p = sub.add_parser("note", help="사람의 의견을 근거 실험과 함께 남긴다")
    p.add_argument("text")
    p.add_argument("--evidence", nargs="+", required=True, help="근거 실험 id")
    p.add_argument("--about", help="관련 가설 id")
    p.add_argument("--author", default="사용자")
    p = sub.add_parser("history", help="방식별 작업 기록")
    p.add_argument("--layer", choices=LAYERS)
    args = parser.parse_args(argv)

    try:
        provider = make_provider(args.llm, args.allow_paid)
        if args.command == "all":
            data = run_pipeline(args.root, provider, args.reuse_records, args.force, args.workers)
            print("\n".join(compare.table(data["heldout"]["summary"])))
            print(f"\n자세한 결과: {args.root / 'comparison.md'}")
            return 0
        layer = KnowledgeLayer(args.root, getattr(args, "layers", LAYERS), provider)
        if args.command == "history":
            for row in layer.history(args.layer):
                print(json.dumps(row, ensure_ascii=False))
            return 0
        if not layer.ontology_path.exists():
            raise RuntimeError("기록이 없습니다. 먼저 all 명령을 실행하세요.")
        if args.command == "ask":
            out = layer.ask(args.question, args.answer)
            if args.json:
                print(json.dumps(out, ensure_ascii=False, indent=1))
                return 0
            for name, r in out.items():
                print(f"\n[{compare.NAMES[name]}] 근거 {len(r['evidence'])}개, {r['context_chars']:,}자. {r['note']}")
                for s in r.get("answer", []):
                    print(f"  답({r['answer_generator']}): {s['text']}")
                for i in r["items"]:
                    print(f"  - {i['text']}" + (f"  <{i['trace']}>" if i["trace"] else ""))
        elif args.command == "refresh":
            print(layer.refresh())
        elif args.command == "lint":
            with OntologyStore(layer.ontology_path) as store:
                found = wiki.lint(store, layer.wiki_path)
            for f in found:
                print(f"{'문제' if f['level'] == 'error' else '참고'} {f['kind']} {f['where']}: {f['message']}")
            errors = sum(f["level"] == "error" for f in found)
            print(f"문제 {errors}건, 참고 {len(found) - errors}건")
            return int(errors > 0)
        elif args.command == "note":
            with OntologyStore(layer.ontology_path) as store:
                nid = f"l-human-{1 + sum(n.provenance == 'human' for n in store.nodes(current_only=False))}"
                store.add_claim(Node(nid, "lesson", args.text, "", "human", args.author), args.evidence, args.about)
            layer.track("ontology", "note", id=nid, evidence=args.evidence, generator=args.author)
            print(f"{nid} 저장. 위키와 색인에 반영하려면 refresh를 실행하세요.")
    except (RuntimeError, OntologyError, WouldLoseWork) as exc:
        print(f"중단: {exc}", file=sys.stderr)
        return 2
    return 0
