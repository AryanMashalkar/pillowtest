"""How far the alarm tone sits above an estimated hearing threshold (awake listening)."""

from dataclasses import dataclass

import numpy as np

from pillowtest.audio.weighting import a_weighting_db
from pillowtest.hearing import iso7029
from pillowtest.hearing.profile import SleeperProfile

# ISO 389-7:2019 Table 1, diffuse-field reference threshold, dB re 20 uPa.
_REF_FREQS = (125, 250, 500, 750, 1000, 1500, 2000, 3000, 3150, 4000, 6000, 8000)
_REF_DB = (22.1, 11.4, 3.8, 1.2, 0.8, 1.0, -1.5, -4.0, -4.0, -3.8, 1.4, 6.8)


@dataclass(frozen=True)
class Threshold:
    spl_db: float
    source: str  # "audiogram" | "iso7029_median"
    approximate: bool


def reference_threshold_db(freq_hz: float) -> float:
    return float(np.interp(np.log(freq_hz), np.log(_REF_FREQS), _REF_DB))


def threshold_at(sleeper: SleeperProfile, freq_hz: float) -> Threshold:
    reference = reference_threshold_db(freq_hz)
    if sleeper.audiogram:
        freqs, levels = zip(*sorted(sleeper.audiogram), strict=True)
        loss = float(np.interp(np.log(freq_hz), np.log(freqs), levels))
        return Threshold(round(reference + loss, 1), "audiogram", freq_hz not in freqs)
    loss = iso7029.median_deviation_db(sleeper.age, sleeper.sex, freq_hz)
    approximate = iso7029.is_approximate(sleeper.age, sleeper.sex, freq_hz)
    return Threshold(round(reference + loss, 1), "iso7029_median", approximate)


def audibility_margin_db(alarm_dba: float, freq_hz: float, sleeper: SleeperProfile) -> float:
    """Alarm tone level (dB SPL) minus the sleeper's estimated threshold in quiet."""
    spl = alarm_dba - float(a_weighting_db(freq_hz))
    return round(spl - threshold_at(sleeper, freq_hz).spl_db, 1)
