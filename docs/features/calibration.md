# Calibration

- CAL-01 Meter reference: one phone recording plus a meter reading gives the dBFS to dBA offset.
- CAL-02 Multiple readings: up to 20 reading pairs are averaged, and disagreement widens the band.
- CAL-03 Meter classes: class 1, class 2 and phone app references carry different assumed error.
- CAL-04 Input checks: impossible recorded levels and meter readings are rejected.
- CAL-05 Recording checks: clipped or noisy recordings cannot be used to calibrate.
- CAL-06 Device profiles: named calibrations are saved per owner and can be redone or deleted.
- CAL-07 Stale calibration: profiles older than 180 days are flagged and get a wider band.
- CAL-08 Uncalibrated state: without a reference no sound pressure level is reported.
- CAL-09 Alarm required: a calibration recording must hold a clearly detected, unprocessed alarm.
- CAL-10 Offset sanity: meter and recording pairs implying an implausible offset are rejected.
