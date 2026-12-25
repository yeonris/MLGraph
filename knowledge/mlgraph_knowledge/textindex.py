"""SQLite FTS5 텍스트 검색. 한국어는 형태소 분석기 없이 두 글자씩 잘라 찾는다."""

from __future__ import annotations

import re
import sqlite3
from typing import Iterable

_WORD = re.compile(r"[가-힣]+|[a-z]+|[0-9]+(?:\.[0-9]+)?")
# 어느 질문에나 나오는 말. 내용을 가리키지 않으므로 검색어에서 뺀다.
_STOP = re.compile(
    r"^(무엇|무슨|어떤|어떻|어디|어느|언제|왜|얼마|몇|있|없|했|하나|하는|하면|한$|할$|된|되는|되었|됐|인가|이란|"
    r"그리고|그런|이런|이번|지금|우리|알려|보여|정리|설명|말해|실험|결과|시도|경우|것|수$|때$|중$|및$|더$|가장|효과|이유|근거)")


# 낱말 끝의 조사. 남는 말이 두 글자 이상일 때만 뗀다.
_PARTICLE = re.compile(r"(?<=[가-힣]{2})(에서는|에서|으로는|으로|에게|까지|부터|보다|처럼|이랑|에는|이나|은|는|이|가|을|를|에|의|로|와|과|도|만|랑)$")
# 묻는 말이나 서술어로 끝나는 낱말. 검색에는 쓰지만 질문의 내용을 얼마나 담았는지 셀 때는 뺀다.
_VERB = re.compile(r"[가-힣]{2,}(나|까|요|지|어|야|줘|래|면|던|던데|고|게|다|해)$")


def words(text: str) -> list[list[str]]:
    """낱말마다 검색 토큰 목록. 한글은 두 글자씩, 영문과 숫자는 통째로."""
    out = []
    for w in _WORD.findall(text.lower()):
        if "가" <= w[0] <= "힣":
            w = _PARTICLE.sub("", w)
            out.append([w[i:i + 2] for i in range(len(w) - 1)] or [w])
        else:
            out.append([w])
    return out


def tokens(text: str) -> list[str]:
    return [t for w in words(text) for t in w]


def query_words(question: str) -> tuple[list[str], list[list[str]]]:
    """(검색 토큰, 질문의 내용을 가리키는 낱말들)."""
    raw = [w for w in _WORD.findall(question.lower()) if not _STOP.match(w)]
    terms = list(dict.fromkeys(t for w in raw for t in tokens(w)))
    return terms, [words(w)[0] for w in raw if not _VERB.search(w)]


class TextIndex:
    def __init__(self, db: sqlite3.Connection | None = None, name: str = "docs") -> None:
        self.db, self.name = db or sqlite3.connect(":memory:"), name
        # 토큰은 이미 잘라 두었으므로 FTS에는 공백으로만 나누게 한다.
        self.db.execute(f"CREATE VIRTUAL TABLE IF NOT EXISTS {name} USING fts5(id UNINDEXED, body,"
                        " tokenize=\"unicode61 tokenchars '.'\")")

    def add_all(self, docs: Iterable[tuple[str, str]]) -> None:
        self.db.executemany(f"INSERT INTO {self.name} VALUES (?, ?)", [(i, " ".join(tokens(t))) for i, t in docs])

    def search(self, question: str, limit: int, floor: float = 0.0, coverage: float = 0.34) -> list[tuple[str, float]]:
        """(문서, 0~1 점수). 질문의 낱말을 거의 담지 못한 문서는 버려서, 기록에 없는 질문에는 빈 목록을 준다."""
        terms, content = query_words(question)
        if not terms:
            return []
        rows = self.db.execute(
            f"SELECT id, body, -bm25({self.name}) AS score FROM {self.name} WHERE {self.name} MATCH ?"
            " ORDER BY score DESC, id", (" OR ".join(f'"{t}"' for t in terms),)).fetchall()
        kept = []
        for doc, body, score in rows:
            has = set(body.split())
            covered = sum(2 * sum(t in has for t in w) >= len(w) for w in content)
            # 질문이 길수록 낱말이 늘 뿐이므로, 비율이 아니라 두 낱말이면 충분하다고 본다.
            if covered >= min(2, coverage * len(content)):
                kept.append((doc, score))
        if not kept:
            return []
        top = max(kept[0][1], 1e-9)
        return [(d, max(s / top, 0.0)) for d, s in kept if s >= floor * top][:limit]
