"""Minimal RIFF/WAVE chunk parsing."""

import struct
from dataclasses import dataclass

from pillowtest.core.errors import InvalidAudio

PCM = 1
FLOAT = 3
EXTENSIBLE = 0xFFFE


@dataclass(frozen=True)
class WavFormat:
    tag: int  # PCM or FLOAT
    channels: int
    sample_rate: int
    bits: int


def parse(data: bytes) -> tuple[WavFormat, memoryview]:
    """Return the format and the raw bytes of the data chunk."""
    if len(data) < 12 or data[:4] != b"RIFF" or data[8:12] != b"WAVE":
        raise InvalidAudio("Not a WAV file (missing RIFF/WAVE header).")
    view = memoryview(data)
    fmt = None
    pos = 12
    while pos + 8 <= len(data):
        name = data[pos : pos + 4]
        size = struct.unpack_from("<I", data, pos + 4)[0]
        body = view[pos + 8 : pos + 8 + size]
        if len(body) < size:
            raise InvalidAudio("WAV file is truncated.")
        if name == b"fmt ":
            fmt = _parse_fmt(body)
        elif name == b"data":
            if fmt is None:
                raise InvalidAudio("WAV data chunk comes before the format chunk.")
            return fmt, body
        pos += 8 + size + (size & 1)
    raise InvalidAudio("WAV file has no audio data chunk.")


def _parse_fmt(body: memoryview) -> WavFormat:
    if len(body) < 16:
        raise InvalidAudio("WAV format chunk is too short.")
    tag, channels, rate, _, _, bits = struct.unpack_from("<HHIIHH", body, 0)
    if tag == EXTENSIBLE:
        if len(body) < 40:
            raise InvalidAudio("Extensible WAV format chunk is too short.")
        tag = struct.unpack_from("<H", body, 24)[0]
    return WavFormat(tag, channels, rate, bits)
