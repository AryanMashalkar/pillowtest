"""Classify burst timing as T3, T4, continuous, chirp or none."""

import itertools
from dataclasses import dataclass

import numpy as np

from pillowtest.domain.models import AlarmPattern, Burst


@dataclass(frozen=True)
class _Group:
    on: tuple[float, float]
    gap: tuple[float, float]
    pause: tuple[float, float]
    size: int


_GROUPS = {
    # Nominal 0.5 s on and off; room echo behind a door stretches beeps and shortens gaps.
    AlarmPattern.T3: _Group((0.36, 0.80), (0.22, 0.66), (1.1, 1.9), 3),
    AlarmPattern.T4: _Group((0.05, 0.19), (0.04, 0.17), (3.8, 6.2), 4),
}
_EDGE_S = 0.05
_MIN_SCORE = 0.75


def classify(bursts: tuple[Burst, ...], duration: float) -> tuple[AlarmPattern, float]:
    """Return the pattern and a timing score in 0..1."""
    if not bursts:
        return AlarmPattern.NONE, 0.0
    on_time = sum(b.end - b.start for b in bursts)
    if on_time / duration >= 0.85 and max(b.end - b.start for b in bursts) >= min(3, duration / 2):
        return AlarmPattern.CONTINUOUS, min(1.0, on_time / duration)
    scores = {p: _group_score(bursts, duration, g) for p, g in _GROUPS.items()}
    best = max(scores, key=scores.get)
    if scores[best] >= _MIN_SCORE:
        return best, scores[best]
    chirp = _chirp_score(bursts)
    if chirp:
        return AlarmPattern.CHIRP, chirp
    return AlarmPattern.NONE, 0.0


def _group_score(bursts: tuple[Burst, ...], duration: float, group: _Group) -> float:
    # Bursts cut off by the file edges are not judged on length.
    whole = [b for b in bursts if b.start > _EDGE_S and b.end < duration - _EDGE_S]
    if len(whole) < group.size:
        return 0.0
    on_ok = np.mean([group.on[0] <= b.end - b.start <= group.on[1] for b in whole])
    runs, gap_ok = [1], []
    for prev, cur in itertools.pairwise(bursts):
        gap = cur.start - prev.end
        is_short = group.gap[0] <= gap <= group.gap[1]
        is_pause = group.pause[0] <= gap <= group.pause[1]
        gap_ok.append(is_short or is_pause)
        if is_short:
            runs[-1] += 1
        else:
            runs.append(1)
    inner = runs[1:-1]
    run_ok = [r == group.size for r in inner] + [r <= group.size for r in (runs[0], runs[-1])]
    if group.size not in runs:
        return 0.0
    score = on_ok * np.mean(gap_ok) * np.mean(run_ok)
    seen_pause = len(runs) > 1
    return float(score * (1.0 if seen_pause else 0.8))


def _chirp_score(bursts: tuple[Burst, ...]) -> float:
    if len(bursts) > 4 or any(b.end - b.start > 0.12 for b in bursts):
        return 0.0
    if any(b.start - a.end < 2.5 for a, b in itertools.pairwise(bursts)):
        return 0.0
    return 0.8 if len(bursts) > 1 else 0.55
