"""Full analysis of one recording."""

from pillowtest.core.errors import InvalidAudio
from pillowtest.detection.candidates import detect
from pillowtest.detection.measure import measure
from pillowtest.detection.quality import check_quality
from pillowtest.detection.spectrogram import spectrogram
from pillowtest.domain.models import Analysis, Signal

MIN_ANALYZABLE_S = 0.25


def analyze(sig: Signal) -> Analysis:
    if sig.duration < MIN_ANALYZABLE_S:
        raise InvalidAudio("Recording is too short to analyze.")
    detection = detect(spectrogram(sig), sig.duration)
    levels = measure(sig, detection)
    return Analysis(detection, levels, check_quality(sig, detection, levels))
