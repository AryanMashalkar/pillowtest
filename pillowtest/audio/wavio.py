"""WAV decoding into a mono Signal, and 16-bit encoding."""

import io
import wave

import numpy as np

from pillowtest.audio import riff
from pillowtest.core.errors import InvalidAudio
from pillowtest.domain.models import Signal

MAX_BYTES = 100 * 1024 * 1024
MIN_RATE = 8000
MAX_RATE = 192000
MAX_CHANNELS = 8
CLIP_LEVEL = 0.99


def read_wav(data: bytes, max_seconds: float) -> Signal:
    if len(data) > MAX_BYTES:
        raise InvalidAudio("Audio file is too large.")
    fmt, body = riff.parse(data)
    if not MIN_RATE <= fmt.sample_rate <= MAX_RATE:
        raise InvalidAudio(f"Sample rate must be {MIN_RATE} to {MAX_RATE} Hz.")
    if not 1 <= fmt.channels <= MAX_CHANNELS:
        raise InvalidAudio(f"Channel count must be 1 to {MAX_CHANNELS}.")
    supported = {riff.PCM: (8, 16, 24, 32), riff.FLOAT: (32, 64)}
    if fmt.bits not in supported.get(fmt.tag, ()):
        raise InvalidAudio("Unsupported WAV encoding; use PCM or float.")
    frame_bytes = fmt.channels * fmt.bits // 8
    frames = len(body) // frame_bytes
    if frames == 0:
        raise InvalidAudio("Audio is empty.")
    if frames / fmt.sample_rate > max_seconds:
        raise InvalidAudio(f"Audio is longer than {max_seconds:g} seconds.")
    values = _decode(body[: frames * frame_bytes], fmt)
    if not np.all(np.isfinite(values)):
        raise InvalidAudio("Audio contains invalid (non-finite) samples.")
    # Clip before the downmix: huge float samples would otherwise overflow to NaN.
    channels = np.clip(values, -1.0, 1.0).reshape(frames, fmt.channels)
    # One overloaded channel is hidden by averaging, so count clipping per channel.
    clipped = float(np.max(np.mean(np.abs(channels) >= CLIP_LEVEL, axis=0)))
    return Signal(channels.mean(axis=1), fmt.sample_rate, clipped)


def _decode(body: memoryview, fmt: riff.WavFormat) -> np.ndarray:
    if fmt.tag == riff.FLOAT:
        return np.frombuffer(body, dtype=f"<f{fmt.bits // 8}").astype(np.float64)
    if fmt.bits == 8:  # 8-bit WAV is unsigned
        return (np.frombuffer(body, dtype=np.uint8).astype(np.float64) - 128) / 128
    if fmt.bits == 24:
        raw = np.frombuffer(body, dtype=np.uint8).reshape(-1, 3)
        padded = np.zeros((len(raw), 4), dtype=np.uint8)
        padded[:, 1:] = raw
        return padded.view("<i4").ravel() / 2.0**31
    return np.frombuffer(body, dtype=f"<i{fmt.bits // 8}") / 2.0 ** (fmt.bits - 1)


def write_wav(sig: Signal) -> bytes:
    """Encode as 16-bit mono PCM."""
    pcm = np.clip(np.round(sig.samples * 32768), -32768, 32767).astype("<i2")
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as out:
        out.setnchannels(1)
        out.setsampwidth(2)
        out.setframerate(sig.sample_rate)
        out.writeframes(pcm.tobytes())
    return buffer.getvalue()
