"""Evaluate the two alarm tone families and reject sounds that only resemble them."""

from dataclasses import dataclass

import numpy as np

from pillowtest.detection.patterns import classify
from pillowtest.detection.segmentation import (
    ENTER_DROP,
    active_frames,
    consistent_bursts,
    to_bursts,
)
from pillowtest.detection.spectrogram import Spectrogram
from pillowtest.detection.tracking import Track, dominant_frequency, track_tone
from pillowtest.domain.models import AlarmPattern, Detection


@dataclass(frozen=True)
class Family:
    low_hz: float
    high_hz: float
    needs_third_harmonic: bool


FAMILIES = (
    Family(2750.0, 3550.0, False),  # common piezo sounders
    Family(480.0, 560.0, True),  # 520 Hz square wave
)
_FOLLOW_HZ = 70.0  # how far a sounder may warble around its main frequency
_MIN_CONFIDENCE = 0.15
# (loud percentile, dB below it). 99.7 catches rare, short bursts. The wide drop keeps beeps
# whose level changes, as when the phone moves or echoes cancel part of the tone.
_THRESHOLDS = ((90.0, ENTER_DROP), (99.7, ENTER_DROP), (90.0, 18.0))


def evaluate_family(spec: Spectrogram, family: Family, duration: float) -> Detection | None:
    freq = dominant_frequency(track_tone(spec, family.low_hz, family.high_hz))
    if freq is None or not family.low_hz <= freq <= family.high_hz:
        return None
    track = track_tone(spec, freq - _FOLLOW_HZ, freq + _FOLLOW_HZ)
    third = None
    if family.needs_third_harmonic:
        third = track_tone(spec, 3 * freq - _FOLLOW_HZ, 3 * freq + _FOLLOW_HZ)
    found = [_try_threshold(spec, track, third, freq, duration, t) for t in _THRESHOLDS]
    # On a tie in confidence, prefer the reading that explains more beeps.
    return max((d for d in found if d), key=lambda d: (d.confidence, len(d.bursts)), default=None)


def _try_threshold(
    spec: Spectrogram,
    track: Track,
    third: Track | None,
    freq: float,
    duration: float,
    threshold: tuple[float, float],
) -> Detection | None:
    percentile, drop = threshold
    raw = to_bursts(active_frames(track, percentile, drop), spec.hop_s, duration)
    bursts = consistent_bursts(raw, track, freq, spec.hop_s, drop)
    active = np.zeros(len(track.freq), dtype=bool)
    for burst in bursts:
        active[round(burst.start / spec.hop_s) : round(burst.end / spec.hop_s)] = True
    if not active.any():
        return None
    if third is not None and np.mean(third.prominence_db[active] >= 9.0) < 0.6:
        return None
    pattern, timing = classify(bursts, duration)
    if pattern == AlarmPattern.NONE:
        return None
    if pattern == AlarmPattern.CHIRP:
        # Echoes smear a chirp's tail, so judge its pitch on the strongest frames only.
        active &= track.power_db >= np.max(track.power_db[active]) - 4
    confidence = timing * _tone_quality(track.freq[active], track.prominence_db[active], pattern)
    # A loudest-frames threshold can ignore most of the recording; a chirp must be alone.
    if pattern == AlarmPattern.CHIRP and len(raw) > 2 * len(bursts) + 2:
        confidence *= 0.3
    if confidence < _MIN_CONFIDENCE:
        return None
    return Detection(pattern, round(float(confidence), 3), round(freq, 1), bursts)


def _tone_quality(freqs: np.ndarray, prominence: np.ndarray, pattern: AlarmPattern) -> float:
    """Alarms hold one frequency; speech, TV and fans mostly do not."""
    spread = np.percentile(freqs, 85) - np.percentile(freqs, 15)
    # A lone steady or lone short tone has no timing evidence, so demand more stability.
    limit = {AlarmPattern.CONTINUOUS: 25.0, AlarmPattern.CHIRP: 12.0}.get(pattern, 70.0)
    stability = np.clip((limit - spread) / (limit * 0.6), 0, 1)
    needed = 15.0 if pattern == AlarmPattern.CHIRP else 9.0
    strength = np.clip((np.median(prominence) - needed) / 10, 0, 1)
    return float(stability * strength)


def detect(spec: Spectrogram, duration: float) -> Detection:
    found = [evaluate_family(spec, family, duration) for family in FAMILIES]
    matches = [d for d in found if d is not None]
    if matches:
        return max(matches, key=lambda d: d.confidence)
    return Detection(AlarmPattern.NONE, 0.8, None)
