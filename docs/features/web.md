# Web app

- W01 Record: records the alarm test in the browser with sound processing switched off.
- W02 Upload: accepts a WAV recording instead of the microphone.
- W03 Result: shows verdict, level, target, margin, reason, advice and warnings.
- W04 Listen: plays the recording as a typical listener of the given age would hear it.
- W05 Synthetic: runs the flow on computer-made sound, labelled as such.
- W06 Calibrate: saves a phone calibration from a recording and a meter reading.
- W07 Rooms: keeps homes and rooms, ranks them and compares door open with closed.
- W08 Report: downloads a home's readings as CSV.
- W09 Schematic: draws saved rooms in 3D, coloured by verdict.
- W10 Example: a simulated two-floor house, labelled as made-up numbers.

Tested by `tests/test_web.py` (serving and links) and by hand in a desktop Chromium with a fake
microphone. Not yet tried on a real phone.
- W11 Door test: compares beep level with the door open and closed, with no calibration.
- W12 Sample: runs the door test on our own recording, filtered to the beep pitch.
- W13 Calls: tap-to-call emergency numbers.
- W14 Alert: drafts a text to a chosen contact, optionally with location; the person sends it.
