# Audio features

- AUD01 PCM 8-bit: unsigned 8-bit WAV is decoded to [-1, 1].
- AUD02 PCM 16-bit: signed 16-bit WAV is decoded.
- AUD03 PCM 24-bit: packed 24-bit WAV is decoded.
- AUD04 PCM 32-bit: signed 32-bit WAV is decoded.
- AUD05 Float WAV: 32-bit and 64-bit float WAV is decoded.
- AUD06 Extensible WAV: WAVE_FORMAT_EXTENSIBLE headers are understood.
- AUD07 Downmix: up to 8 channels are averaged to mono.
- AUD08 Input limits: size, duration, sample rate (8 to 192 kHz) and channel count are enforced.
- AUD09 Clear errors: non-WAV, truncated, empty, unsupported or non-finite input raises InvalidAudio.
- AUD10 WAV writing: a Signal is encoded as 16-bit mono PCM.
- AUD11 A-weighting: IEC 61672 A curve, checked against table values.
- AUD12 C-weighting: IEC 61672 C curve, checked against table values.
- AUD13 RMS and peak: levels in dBFS with a -120 dB floor.
- AUD14 Percentile levels: L10, L50, L90 style statistics over short windows.
- AUD15 Octave bands: base-10 octave band levels below Nyquist.
- AUD16 Third-octave bands: base-10 third-octave band levels.
