"""세 방식이 같은 모양으로 돌려주는 근거 묶음."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Item:
    text: str
    cites: tuple[str, ...]  # 이 항목이 가리키는 실험 id
    source: str             # 노드 id 또는 위키 페이지 경로
    trace: str = ""         # 왜 뽑혔는지


@dataclass
class Bundle:
    method: str
    question: str
    items: list[Item] = field(default_factory=list)
    overhead: int = 0       # 근거를 찾느라 함께 읽은 글자 수(위키 색인 등)
    note: str = ""

    @property
    def evidence(self) -> list[str]:
        return list(dict.fromkeys(c for i in self.items for c in i.cites))

    @property
    def size(self) -> int:
        """LLM이 읽게 되는 글자 수."""
        return self.overhead + sum(len(i.text) + 1 for i in self.items)

    def cap(self, limit: int) -> "Bundle":
        """앞에서부터 limit 글자까지만 남긴다. 항목 중간은 자르지 않는다."""
        kept, used = [], self.overhead
        for item in self.items:
            used += len(item.text) + 1
            if used > limit:
                break
            kept.append(item)
        return Bundle(self.method, self.question, kept, self.overhead, self.note)
