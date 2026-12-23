"""Summarize results into detection, false alarm and level error numbers."""

from collections.abc import Callable

import numpy as np

from pillowtest.domain.models import AlarmPattern
from pillowtest.evaluation.runner import Result


def _rate(flags: list[bool]) -> dict:
    return {"n": len(flags), "rate": round(float(np.mean(flags)), 3) if flags else None}


def _grouped(results: list[Result], key: Callable, hit: Callable) -> dict:
    groups: dict = {}
    for r in results:
        groups.setdefault(key(r), []).append(hit(r))
    return {name: _rate(flags) for name, flags in groups.items()}


def _level_error(results: list[Result]) -> dict:
    errors = np.abs([r.level_error_db for r in results if r.level_error_db is not None])
    if len(errors) == 0:
        return {"n": 0}
    return {
        "n": len(errors),
        "median_abs_db": round(float(np.median(errors)), 2),
        "p95_abs_db": round(float(np.percentile(errors, 95)), 2),
    }


def summarize(results: list[Result]) -> dict:
    positives = [r for r in results if r.case.pattern != AlarmPattern.NONE]
    negatives = [r for r in results if r.case.pattern == AlarmPattern.NONE]

    def correct(r: Result) -> bool:
        return r.predicted == r.case.pattern

    def alarmed(r: Result) -> bool:
        return r.predicted != AlarmPattern.NONE

    snrs = sorted({r.case.snr_db for r in positives})
    errors_by_snr = {s: _level_error([r for r in positives if r.case.snr_db == s]) for s in snrs}
    return {
        "detection": _rate([correct(r) for r in positives]),
        "wrong_pattern": _rate([alarmed(r) and not correct(r) for r in positives]),
        "false_alarm": _rate([alarmed(r) for r in negatives]),
        # A chirp is a low-battery notice, so false sirens are counted on their own.
        "false_siren": _rate(
            [alarmed(r) and r.predicted != AlarmPattern.CHIRP for r in negatives]
        ),
        "by_snr": _grouped(positives, lambda r: r.case.snr_db, correct),
        "by_noise": _grouped(positives, lambda r: r.case.noise, correct),
        "by_alarm": _grouped(
            positives, lambda r: f"{r.case.pattern.value}@{r.case.freq_hz:g}", correct
        ),
        "by_room": _grouped(positives, lambda r: r.case.room, correct),
        "false_alarm_by_noise": _grouped(negatives, lambda r: r.case.noise, alarmed),
        "level_error": _level_error(positives),
        "level_error_by_snr": errors_by_snr,
    }
