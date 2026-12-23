"""The seeded synthetic test matrix."""

from dataclasses import dataclass
from itertools import product

import numpy as np

from pillowtest.audio.levels import rms_dbfs
from pillowtest.audio.weighting import apply_weighting
from pillowtest.domain.models import AlarmPattern, Signal
from pillowtest.sim.effects import reverberate
from pillowtest.sim.noise import make_noise
from pillowtest.sim.schedule import burst_schedule
from pillowtest.sim.synth import synth_alarm

ALARMS = (
    (AlarmPattern.T3, 3100.0),
    (AlarmPattern.T3, 520.0),
    (AlarmPattern.T4, 3100.0),
    (AlarmPattern.CONTINUOUS, 3100.0),
    (AlarmPattern.CHIRP, 3100.0),
)
SNRS_DB = (-10, -5, 0, 5, 10, 20, 30)
NOISE_KINDS = ("white", "pink", "speech", "tv", "fan")
NEGATIVE_KINDS = (*NOISE_KINDS, "beeps")
NEGATIVE_LEVELS = (-45.0, -30.0, -15.0)
ROOMS = ("flat", "muffled", "reverb")
_MUFFLED = {500.0: 10.0, 1500.0: 18.0, 3100.0: 28.0, 8000.0: 35.0}
SECONDS = 12.0
RATE = 44100
SOURCE_DBFS = -12.0


@dataclass(frozen=True)
class Case:
    pattern: AlarmPattern
    freq_hz: float
    noise: str
    snr_db: float  # tone RMS at the phone over noise RMS; for negatives, the noise dBFS
    room: str
    seed: int


def build_cases(seeds: range, snrs=SNRS_DB, noises=NOISE_KINDS, negatives_per_seed=3) -> list[Case]:
    cases = []
    for seed in seeds:
        for i, ((pattern, freq), snr, noise) in enumerate(product(ALARMS, snrs, noises)):
            cases.append(Case(pattern, freq, noise, snr, ROOMS[(i + seed) % len(ROOMS)], seed))
        for kind, level, repeat in product(
            NEGATIVE_KINDS, NEGATIVE_LEVELS, range(negatives_per_seed)
        ):
            sub_seed = seed * 100 + repeat
            cases.append(Case(AlarmPattern.NONE, 0.0, kind, level, "flat", sub_seed))
    return cases


def render(case: Case) -> tuple[Signal, float | None]:
    """Return the recording and the true A-weighted alarm level (None for negatives)."""
    rng = np.random.default_rng([case.seed, int(case.freq_hz), int(case.snr_db) + 200])
    count = int(SECONDS * RATE)
    if case.pattern == AlarmPattern.NONE:
        noise = make_noise(case.noise, count, RATE, case.snr_db, rng)
        return Signal(np.clip(noise, -1, 1), RATE), None
    start = float(rng.uniform(0.2, 1.5))
    clean = synth_alarm(
        case.pattern,
        case.freq_hz,
        SECONDS,
        RATE,
        SOURCE_DBFS,
        attenuation_db=_MUFFLED if case.room == "muffled" else 20.0,
        seed=case.seed,
        start=start,
    )
    on = np.zeros(count, dtype=bool)
    for burst in burst_schedule(case.pattern, SECONDS, start):
        on[int((burst.start + 0.005) * RATE) : int((burst.end - 0.005) * RATE)] = True
    truth = rms_dbfs(apply_weighting(clean.samples, RATE, "A")[on])
    tone_dbfs = rms_dbfs(clean.samples[on])
    if case.room == "reverb":
        clean = reverberate(clean, rt60=0.5, seed=case.seed)
    noise = make_noise(case.noise, count, RATE, tone_dbfs - case.snr_db, rng)
    return Signal(np.clip(clean.samples + noise, -1, 1), RATE), truth
