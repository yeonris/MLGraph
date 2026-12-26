"""온톨로지 스키마. 노드 9종, 관계 21종으로 고정한다.

여기에 없는 종류나 관계는 SQLite가 저장을 거부한다(store.py의 트리거).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

SCHEMA_VERSION = 2  # 2부터 발견과 피처가 있다. 1인 파일도 그대로 읽고, 첫 발견이나 피처를 저장할 때 바꾼다

NODE_KINDS = {
    "hypothesis": "가설",
    "assumption": "가정",
    "experiment": "실험",
    "change": "설정 변경",
    "result": "결과",
    "lesson": "교훈",
    "proposal": "다음 제안",
    "finding": "발견",
    "feature": "피처",
}

# 기록된 사실. provenance는 반드시 measured이고, 저장 뒤에는 고칠 수 없다.
FACT_KINDS = ("experiment", "change", "result")
# 근거 실험이 없으면 저장할 수 없는 주장.
CLAIM_KINDS = ("lesson", "proposal")
# 검증 전의 진술. 근거 없이 둘 수 있지만 사실로 취급하지 않는다.
STATEMENT_KINDS = ("hypothesis", "assumption")
# 데이터에서 본 것과 그것으로 만들 피처. 실험 전에 나오므로 근거 실험이 없어도 된다. 효과는 실험이 정한다.
DATA_KINDS = ("finding", "feature")

PROVENANCE = {
    "measured": "측정된 사실",
    "rule": "규칙 기반 해석",
    "llm": "LLM의 해석",
    "human": "사람의 의견",
}

VERDICTS = {
    "supports": "지지함",
    "refutes": "반박함",
    "inconclusive": "판단 불가",
}

# 점수 비교가 아닌 실험 사이의 연결. 앞쪽이 나중 실험이고, 판정에는 쓰지 않는다.
LINKS = {
    "builds_on": "이어받음",        # 코드, 모델, 예측처럼 앞 실험이 만든 것을 썼다
    "motivated_by": "동기",         # 앞 실험의 결과를 보고 시작했다
    "borrows_from": "기법 차용",    # 앞 실험의 방법만 가져왔다
    "audits": "점검",               # 앞 실험이 맞는지 다시 확인했다
    "refers_to": "참고",            # 위의 어느 것도 아니다
}

# 관계 이름 -> (한국어 이름, 허용되는 (출발 종류, 도착 종류))
RELATIONS: dict[str, tuple[str, tuple[tuple[str, str], ...]]] = {
    "tests": ("검증함", (("experiment", "hypothesis"),)),
    "assumes": ("전제함", (("hypothesis", "assumption"),)),
    "applies": ("적용함", (("experiment", "change"),)),
    "compared_to": ("비교 대상", (("experiment", "experiment"),)),
    "produced": ("결과를 냄", (("experiment", "result"),)),
    "supports": ("지지함", (("result", "hypothesis"),)),
    "refutes": ("반박함", (("result", "hypothesis"),)),
    "inconclusive": ("판단 불가", (("result", "hypothesis"),)),
    "evidence": ("근거", (("lesson", "experiment"), ("proposal", "experiment"))),
    "about": ("대상", (("lesson", "hypothesis"),)),
    "leads_to": ("다음으로 이어짐", (("lesson", "proposal"), ("proposal", "experiment"))),
    "supersedes": ("대체함", (("lesson", "lesson"), ("finding", "finding"))),
    "observed_in": ("나온 실험", (("finding", "experiment"),)),
    "derived_from": ("이유가 된 발견", (("feature", "finding"),)),
    "adds": ("피처를 넣음", (("experiment", "feature"),)),
    "removes": ("피처를 뺌", (("experiment", "feature"),)),
    **{rel: (name, (("experiment", "experiment"),)) for rel, name in LINKS.items()},
}

OUTCOMES = {
    "baseline": "기준 실험",
    "improved": "개선",
    "worsened": "악화",
    "equivalent": "차이 없음",
    "unclear": "차이 불분명",
    "failed": "실행 실패",
    "unscored": "점수 없음",
}


@dataclass(frozen=True)
class Node:
    id: str
    kind: str
    title: str
    body: str = ""
    provenance: str = "measured"
    generator: str = ""
    data: dict[str, Any] = field(default_factory=dict)
    batch: str = ""
    created_at: str = ""


@dataclass(frozen=True)
class Edge:
    src: str
    rel: str
    dst: str
    provenance: str = "measured"
    generator: str = ""
    data: dict[str, Any] = field(default_factory=dict)
