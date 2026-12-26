"""학습 코드에서 부르는 함수."""

from __future__ import annotations

import json
import subprocess
import sys
import time
import warnings
from pathlib import Path
from typing import Any, Mapping, Sequence

from . import data, query, record
from .layers import describe_model
from .project import FOLDER, find_project, open_store


def _code_info(project: Path) -> dict[str, Any]:
    """어떤 코드로 돌렸는지. git이 없으면 있는 것만 적는다."""
    info: dict[str, Any] = {"python": sys.version.split()[0]}
    script = getattr(sys.modules.get("__main__"), "__file__", None)
    if script:
        path = Path(script).resolve()  # 프로젝트 밖의 경로는 이름만 남긴다
        info["script"] = path.relative_to(project).as_posix() if path.is_relative_to(project) else path.name
    try:
        def git(*args: str) -> str:
            return subprocess.run(["git", "-C", str(project), *args], capture_output=True, text=True, timeout=5, check=True).stdout.strip()

        info |= {"commit": git("rev-parse", "HEAD"), "uncommitted": bool(git("status", "--porcelain", "--untracked-files=no"))}
    except (OSError, subprocess.SubprocessError):
        pass
    return info


def log(*, model: Any = None, sample: Any = None, project: str | Path | None = None, quiet: bool = False, **fields: Any) -> str:
    """실험 하나를 남기고 id를 돌려준다. 받는 값은 record_experiment와 같다.

    model을 주면 층 구조를 읽는다. 구조를 읽지 못해도 점수는 저장한다.
    저장이 거부되면 점수를 잃지 않도록 .mlgraph/unsaved에 남기고 오류를 낸다.
    """
    root = find_project(project)
    if model is not None and fields.get("structure") is None:
        try:
            fields["structure"] = describe_model(model, sample)
        except Exception as exc:  # 구조를 못 읽었다고 몇 시간 돌린 점수를 버리지 않는다
            warnings.warn(f"MLGraph: 모델 구조를 읽지 못해 점수만 저장합니다. {type(exc).__name__}: {exc}", stacklevel=2)
    try:
        with open_store(root, create=True) as store:
            done = record.record_experiment(store, code=_code_info(root), source="code", recorder="mlgraph.log", **fields)
    except Exception as exc:
        folder = root / FOLDER / "unsaved"
        folder.mkdir(parents=True, exist_ok=True)
        path = folder / f"{time.time_ns()}.json"
        path.write_text(json.dumps(fields, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
        exc.add_note(f"MLGraph에 저장하지 못한 내용은 여기 남겼습니다: {path}")
        raise
    if not quiet:
        print(f"MLGraph {done['id']}: {done['text']}")
        for w in done["warnings"]:
            print(f"  참고: {w}")
        try:
            with open_store(root) as store:
                held = query.stuck(store, done["id"])
        except Exception as exc:  # 이미 저장했으므로 알림 때문에 학습을 멈추지 않는다
            held = [f"한곳에 머물렀는지 계산하지 못했습니다. {type(exc).__name__}: {exc}"]
        for line in held:
            print(f"  참고: {line.strip()}")
    return done["id"]


class run:
    """실험 하나를 감싼다. 안에서 오류가 나면 실패한 실험으로 남기고 오류는 그대로 올린다."""

    def __init__(self, *, dataset: str, config: Mapping[str, Any], **fields: Any) -> None:
        self.id: str | None = None
        self._fields = {"dataset": dataset, "config": config, **fields}
        self._scores: dict[int, tuple[float, float | None]] = {}
        self._finding: str | None = None

    def score(self, seed: int, test: float, train: float | None = None) -> None:
        if self._finding is not None:
            raise ValueError("run.finding을 쓴 실험에는 점수를 넣을 수 없습니다")
        if seed in self._scores:
            raise ValueError(f"시드 {seed}의 점수를 이미 넣었습니다")
        self._scores[int(seed)] = (float(test), None if train is None else float(train))

    def finding(self, text: str) -> None:
        """데이터 분석이나 점검처럼 점수를 내지 않는 실험에서 알게 된 것을 적는다."""
        if self._scores:
            raise ValueError("점수를 넣은 실험에는 run.finding을 쓸 수 없습니다. 덧붙일 말은 note에 적으세요")
        self._finding = str(text)

    def model(self, model: Any, sample: Any = None) -> None:
        self._fields |= {"model": model, "sample": sample}

    def __enter__(self) -> "run":
        return self

    def __exit__(self, kind: Any, exc: BaseException | None, tb: Any) -> None:
        if exc is not None:
            if isinstance(exc, Exception):  # Ctrl+C로 멈춘 것은 실험의 실패가 아니다
                why = f"{type(exc).__name__}: {(str(exc).splitlines() or [''])[0]}"
                if self._scores:
                    why += f" (점수 {len(self._scores)}개를 얻은 뒤 멈춤)"
                if self._finding:
                    why += f" (멈추기 전에 적은 것: {self._finding})"
                try:
                    self.id = log(error=why, **self._fields)
                except Exception as failed:
                    exc.add_note(f"MLGraph: 실패 기록도 저장하지 못했습니다. {failed}")
            return
        if self._finding is not None:
            self.id = log(finding=self._finding, **self._fields)
            return
        if not self._scores:
            raise ValueError("run.score로 넣은 점수가 없어 저장하지 않았습니다. 점수를 내지 않는 실험이면 run.finding에 알게 된 것을 적으세요")
        train = [t for _, t in self._scores.values() if t is not None]
        self.id = log(scores=[s for s, _ in self._scores.values()], seeds=list(self._scores), train_scores=train or None, **self._fields)


def hypothesis(title: str, expect: str, why: str = "", assumptions: Sequence[str] = (), project: str | Path | None = None) -> str:
    """확인할 가설을 남기고 id를 돌려준다. expect는 improve(좋아진다), hurt(나빠진다), same(그대로다)."""
    with open_store(find_project(project), create=True) as store:
        return record.add_hypothesis(store, title, expect, why, assumptions)[0]


def finding(title: str, detail: str, *, dataset: str, columns: Sequence[str], rows: str, n_rows: int | None = None, chart: Mapping[str, Any] | None = None,
            experiment: str | None = None, replaces: str | None = None, project: str | Path | None = None) -> str:
    """데이터를 분석해 알게 된 것을 남기고 id를 돌려준다. rows는 학습용 행만 봤으면 train, 시험용까지 봤으면 all이다. chart의 모양은 charts.py에 있다."""
    with open_store(find_project(project), create=True) as store:
        return data.add_finding(store, dataset, title, detail, columns, rows, n_rows, chart, experiment, replaces, "code", "human", "mlgraph.finding")[0]


def feature(title: str, how: str, *, dataset: str, findings: Sequence[str] = (), why: str = "", columns: str = "", project: str | Path | None = None) -> str:
    """만들 피처를 남기고 id를 돌려준다. 실험에서는 mlgraph.run(adds=[id])로 잇는다."""
    with open_store(find_project(project), create=True) as store:
        return data.add_feature(store, dataset, title, how, why, findings, columns, "human", "mlgraph.feature")[0]
