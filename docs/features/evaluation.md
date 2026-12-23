# Simulation and evaluation features

All numbers from these tools are synthetic. They are not real-room or real-phone performance.

- SIM01 Alarm synthesis: seeded T3, T4, continuous and chirp recordings, sine or 520 Hz square.
- SIM02 Room attenuation: flat, per-frequency table or function, applied to each harmonic.
- SIM03 Noise types: white, pink, speech-like, TV-like, fan and appliance beeps.
- SIM04 Room and phone effects: reverberation, noise gating, clipping and DC offset.
- EVL01 Test matrix: patterns, SNRs, noise types and rooms, repeatable by seed.
- EVL02 Metrics: detection, wrong pattern, false alarm and false siren rates, broken down by condition.
- EVL03 Level error: absolute error of the alarm level against the synthetic truth.
- EVL04 Command line: `python -m pillowtest.evaluation` reports on held-out seeds (1000 and up).
