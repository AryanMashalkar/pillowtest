import struct

import numpy as np
import pytest

from pillowtest.audio.wavio import read_wav, write_wav
from pillowtest.core.errors import InvalidAudio
from pillowtest.domain.models import Signal


def wav(payload: bytes, tag=1, channels=1, rate=8000, bits=16, extensible=False) -> bytes:
    block = channels * bits // 8
    real_tag = 0xFFFE if extensible else tag
    fmt = struct.pack("<HHIIHH", real_tag, channels, rate, rate * block, block, bits)
    if extensible:
        fmt += struct.pack("<HHIH", 22, bits, 0, tag) + bytes(14)
    body = b"WAVE" + b"fmt " + struct.pack("<I", len(fmt)) + fmt
    body += b"data" + struct.pack("<I", len(payload)) + payload
    return b"RIFF" + struct.pack("<I", len(body)) + body


@pytest.mark.parametrize(
    "tag,bits,payload",
    [
        (1, 8, bytes([192, 64])),
        (1, 16, struct.pack("<2h", 16384, -16384)),
        (1, 24, b"\x00\x00\x40\x00\x00\xc0"),
        (1, 32, struct.pack("<2i", 2**30, -(2**30))),
        (3, 32, struct.pack("<2f", 0.5, -0.5)),
        (3, 64, struct.pack("<2d", 0.5, -0.5)),
    ],
)
def test_encodings(tag, bits, payload):
    sig = read_wav(wav(payload, tag=tag, bits=bits), 10)
    np.testing.assert_allclose(sig.samples, [0.5, -0.5])


def test_extensible_and_downmix():
    payload = struct.pack("<4h", 16384, 0, -16384, -16384)
    sig = read_wav(wav(payload, channels=2, extensible=True), 10)
    np.testing.assert_allclose(sig.samples, [0.25, -0.5])


def test_round_trip():
    sig = Signal(np.linspace(-0.9, 0.9, 1000), 44100)
    back = read_wav(write_wav(sig), 1)
    assert back.sample_rate == 44100
    np.testing.assert_allclose(back.samples, sig.samples, atol=1 / 32768)


@pytest.mark.parametrize(
    "data",
    [
        b"",
        b"not a wav file at all",
        wav(b"\x00\x00")[:-1],
        wav(b""),
        wav(b"\x00\x00", rate=4000),
        wav(b"\x00\x00", rate=384000),
        wav(bytes(18), channels=9),
        wav(b"\x00\x00", bits=12),
        wav(struct.pack("<f", float("nan")), tag=3, bits=32),
        wav(bytes(16002 * 2)),
    ],
)
def test_rejects_bad_input(data):
    with pytest.raises(InvalidAudio):
        read_wav(data, 2)
