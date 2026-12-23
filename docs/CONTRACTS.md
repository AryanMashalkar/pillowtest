# Module contracts

Types live in `pillowtest/domain/models.py`. Modules talk through these functions only.

| Module | Public functions |
| --- | --- |
| audio.wavio | `read_wav(data: bytes, max_seconds: float) -> Signal`, `write_wav(sig: Signal) -> bytes` |
| detection.analyze | `analyze(sig: Signal) -> Analysis` |
| sim.synth | `synth_alarm(pattern: AlarmPattern, freq_hz=3100.0, seconds=12.0, sample_rate=44100, level_dbfs=-12.0, noise_dbfs=None, attenuation_db=0.0, seed=0) -> Signal` |
| calibration.core | `from_reference(measured_dbfs_a, meter_dba) -> Calibration`, `UNCALIBRATED: Calibration` |
| assessment.core | `assess(analysis: Analysis, calibration: Calibration, sleeper: SleeperProfile | None) -> Assessment` |

Rules
- Errors: raise `pillowtest.core.errors` types. No bare `Exception`.
- Small files (< 200 lines), type hints, one responsibility per module, no dead code.
- Every feature has a test, and a line in `docs/features/<area>.md` as `- ID Name: one sentence`.
  Only list what is implemented and tested.
- Never output the word "safe" as a result. Phone microphones are not calibrated meters.
- Raw audio is analysed in memory and never stored.
- ASCII, US English.
