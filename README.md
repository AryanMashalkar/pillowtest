<div align="center">

# PillowTest

**Your smoke alarm works in the hallway. Is it loud enough on your pillow?**

[![Live demo](https://img.shields.io/badge/Live_demo-Try_it_now-ff5d73?style=for-the-badge)](https://pillowtest.deployxa.online)
[![Video](https://img.shields.io/badge/YouTube-Watch_the_video-FF0000?style=for-the-badge&logo=youtube&logoColor=white)](https://youtu.be/QvZBkkrq3uA)

![Python](https://img.shields.io/badge/python-3.11%2B-blue) ![FastAPI](https://img.shields.io/badge/API-FastAPI-009688) ![Three.js](https://img.shields.io/badge/3D-Three.js-black) ![Tests](https://img.shields.io/badge/tests-202_passing-brightgreen)

[![Watch the PillowTest video](docs/img/video-thumbnail.jpg)](https://youtu.be/QvZBkkrq3uA)

[Door Test](#the-door-test) · [Features](#what-it-does) · [How it works](#how-it-works) · [Run it](#run-it) · [Testing](#how-well-it-has-been-tested) · [Limits](#limits) · [Sources](#data-sources)

</div>

Put your phone on the pillow, hold the alarm's test button, and PillowTest compares what reaches
you with a published sleeping-area target of 75 dBA or more. Built for GenHacks 2026.

![A simulated two-floor house with sound waves spreading from the alarm](docs/img/example-house.png)

<sub>The "Example house" is a simulation with made-up numbers. On the live demo, tap **Try our recording**.</sub>

## The Door Test

Record the alarm with your bedroom door open, then closed. PillowTest tells you how much the door
takes away. It needs no sound meter and no calibration. In our own test, with a laptop playing the
smoke alarm pattern (not a real alarm), closing the door took **about 23 dB** off the beeps. Press
**Try our recording** in the app to see it.

## Why it matters

Published research, about smoke alarms in general. None of it is a test of PillowTest.

| Finding | Source |
| --- | --- |
| In one bedroom measurement, an alarm read **95 dBA with the door open and 78 dBA closed**. | [UL Fire Safety Research Institute](https://fsri.org/program-update/close-you-doze-series-decibel-readings) |
| A lightweight door takes roughly **10 to 20 dBA** off an alarm, and closed bedrooms in test homes often fell short of waking levels. | [U.S. CPSC, The Audibility of Smoke Alarms in Residential Homes](https://www.cpsc.gov/s3fs-public/audibility%20(1).pdf) |
| Among hard of hearing adults, the usual high-pitched tone **failed to wake 43%**, while a 520 Hz square wave woke 92% at 75 dBA. | [Bruck and Thomas, summarized by The Hearing Review](https://hearingreview.com/inside-hearing/research/current-smoke-alarms-unable-to-wake-millions-of-hard-of-hearing) |

## What it does

- Records the alarm test in the browser, or takes a WAV file.
- Recognises the alarm's beep pattern and measures its level after a one-time phone calibration.
- Says **meets target**, **borderline**, **below target** or **no verdict**, with the reason.
- Plays the recording roughly as an older ear would hear it.
- Compares door open with door closed, keeps rooms and homes, and exports a report.
- Shows your saved rooms in 3D.
- Has tap-to-call emergency numbers and drafts a text to someone you trust. You press send; it
  cannot detect a fall or send messages by itself.

| A result | Your rooms in 3D |
| --- | --- |
| ![Below target result with advice](docs/img/result.png) | ![Two rooms coloured by verdict](docs/img/rooms-3d.png) |

<sub>Screenshots use computer-made audio and an example calibration.</sub>

## How it works

```mermaid
flowchart LR
  A[Phone on pillow] --> B[WAV recording]
  B --> C[Detect beep pattern]
  C --> D[A-weighted level + calibration]
  D --> E[Compare with target]
  E --> F[Verdict, advice, 3D view]
```

## Run it

```
python3 -m venv .venv
.venv/bin/pip install -e '.[dev]'
.venv/bin/uvicorn --factory pillowtest.api.app:create_app
```

Open http://127.0.0.1:8000 . On Windows use `.venv\Scripts\` instead of `.venv/bin/`. Browsers
allow the microphone only on localhost or HTTPS. The 3D views load Three.js from jsdelivr.
More in [docs/USAGE.md](docs/USAGE.md). Tests: `.venv/bin/pytest`.

## Host it

The `Dockerfile` serves the app on `$PORT` (default 8000). Point a container host at this
repository. Hosted with HTTPS, a phone can record in the browser. There is no login, so treat a
public copy as a demo and do not keep personal data in it.

## How well it has been tested

Accuracy is measured **only on computer-made audio**. On 875 held-out synthetic cases the beep pattern was named
correctly 84.9% of the time, and about 70% for 520 Hz alarms or with speech or TV noise.

Phone recordings of a test tone exposed two bugs (beeps missed when their level changed, or when
room echo stretched them), since fixed. It has not yet been tried with a real smoke alarm.

## Limits

- Phone microphones are not calibrated meters. Automatic gain control, noise suppression, cases
  and orientation change readings. Turn processing off if the recorder allows it.
- Without a reference meter reading there is no verdict.
- Calibration is done at one level and frequency and may not hold elsewhere.
- The uncertainty values (meter class, 1.5 dB placement and repeatability, 180 day staleness)
  are engineering assumptions, not certified figures.
- Background measured between beeps can include echo, and the maximum background is only used
  if you supply it.
- NFPA 72 is written for installed fire alarm systems. Using it for a home smoke alarm is a
  yardstick, not a compliance check. It was read through a trade magazine summary.
- Hearing figures are population medians for otologically normal adults aged 18 to 80, for an
  awake listener in quiet. They ignore background masking and do not predict waking.
- The listening simulation only lowers frequencies. It does not model recruitment or distortion.
- The `X-PillowTest-Key` header separates data but is not a login system. Without it everyone
  shares one data set. Do not expose the server to the internet without real authentication.

## Data sources

- ISO 7029:2017, formula and coefficient table, from the public sample:
  https://cdn.standards.iteh.ai/samples/42916/a2207a1a6c474475a6db216c9a44983c/ISO-7029-2017.pdf
- ISO 389-7:2019, diffuse-field reference thresholds, from the public sample:
  https://cdn.standards.iteh.ai/samples/77365/c2b7feafcdc443bb98309af68ba436af/ISO-389-7-2019.pdf
- NFPA 72 sleeping-area rule and 520 Hz signal:
  https://www.ecmag.com/magazine/articles/article-detail/systems-can-you-hear-it-now
- U.S. Fire Administration smoke alarm advice:
  https://www.usfa.fema.gov/prevention/home-fires/prepare-for-fire/smoke-alarms/
- Bruck and Thomas 2007, waking people with hearing loss, as summarized by The Hearing Review:
  https://hearingreview.com/inside-hearing/research/current-smoke-alarms-unable-to-wake-millions-of-hard-of-hearing

## Built with AI assistance

This project was built with AI assistance (Claude Code).
