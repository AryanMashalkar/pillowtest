"""The only place the API touches the audio, detection and simulator modules."""

from pillowtest.domain.models import AlarmPattern, Analysis, Signal


def decode(data: bytes, max_seconds: float) -> Signal:
    from pillowtest.audio.wavio import read_wav

    return read_wav(data, max_seconds)


def encode(sig: Signal) -> bytes:
    from pillowtest.audio.wavio import write_wav

    return write_wav(sig)


def analyse(sig: Signal) -> Analysis:
    from pillowtest.detection.analyze import analyze

    return analyze(sig)


def synthesize(pattern: AlarmPattern, attenuation_db: float) -> Signal:
    from pillowtest.sim.synth import synth_alarm

    return synth_alarm(pattern, noise_dbfs=-60.0, attenuation_db=attenuation_db)
