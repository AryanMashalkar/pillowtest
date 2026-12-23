"""Hand-built float WAV files, which the standard library cannot write."""

import struct

import numpy as np


def float_wav(frames: np.ndarray, rate: int, bits: int = 32) -> bytes:
    channels = frames.shape[1]
    data = np.ascontiguousarray(frames, dtype=f"<f{bits // 8}").tobytes()
    block = channels * bits // 8
    fmt = struct.pack("<HHIIHH", 3, channels, rate, rate * block, block, bits)
    body = b"WAVEfmt " + struct.pack("<I", 16) + fmt + b"data" + struct.pack("<I", len(data)) + data
    return b"RIFF" + struct.pack("<I", len(body)) + body
