"""Run the detector over cases, optionally in parallel."""

from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass

from pillowtest.detection.analyze import analyze
from pillowtest.domain.models import AlarmPattern
from pillowtest.evaluation.cases import Case, render


@dataclass(frozen=True)
class Result:
    case: Case
    predicted: AlarmPattern
    level_error_db: float | None  # only when an alarm was correctly identified


def run_case(case: Case) -> Result:
    sig, truth = render(case)
    analysis = analyze(sig)
    predicted = analysis.detection.pattern
    error = None
    if truth is not None and predicted == case.pattern:
        error = analysis.levels.alarm_dbfs_a - truth
    return Result(case, predicted, error)


def run_cases(cases: list[Case], jobs: int = 1) -> list[Result]:
    if jobs <= 1:
        return [run_case(c) for c in cases]
    with ProcessPoolExecutor(jobs) as pool:
        return list(pool.map(run_case, cases, chunksize=8))
