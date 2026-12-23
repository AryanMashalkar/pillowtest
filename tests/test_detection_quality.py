import numpy as np
import pytest

from pillowtest.detection.analyze import analyze
from pillowtest.domain.models import AlarmPattern as P
from pillowtest.domain.models import Signal
from pillowtest.sim.effects import clip, dc_offset, noise_gate
from pillowtest.sim.synth import synth_alarm


def codes(sig):
    return {w.split(":")[0] for w in analyze(sig).warnings}


def base(**kwargs):
    return synth_alarm(P.T3, noise_dbfs=-50, **kwargs)


def test_clean_recording_has_no_warnings():
    assert codes(base()) == set()


@pytest.mark.parametrize(
    "sig,code",
    [
        (clip(base(), 20), "clipping"),
        (base(seconds=5.0), "too_short"),
        (synth_alarm(P.NONE, noise_dbfs=-65), "too_quiet"),
        (dc_offset(base(), 0.1), "dc_offset"),
        (noise_gate(base()), "noise_suppression"),
        (synth_alarm(P.T3, noise_dbfs=-13), "low_snr"),
    ],
)
def test_warning(sig, code):
    assert code in codes(sig)


def test_fading_alarm():
    sig = base()
    ramp = 10 ** (np.linspace(0, -10, len(sig.samples)) / 20)
    assert "level_fading" in codes(Signal(sig.samples * ramp, sig.sample_rate))
