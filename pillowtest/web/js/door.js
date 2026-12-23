// Door open against door closed: a difference needs no calibration.
import { $, el, request } from "./core.js";
import { captureWidget } from "./capture.js";

const state = { open: null, closed: null };

function problem(reading) {
  if (reading.pattern === "none" || reading.pattern === "chirp") {
    return "No alarm beeps recognised. Record at least 10 seconds of the alarm pattern.";
  }
  if (reading.clipped) return "Too loud for the microphone. Move the source further away.";
  return "";
}

function show() {
  const { open, closed } = state;
  if (!open || !closed) return $("#door-result").replaceChildren();
  if (Math.abs(open.frequency_hz - closed.frequency_hz) > 100) {
    return $("#door-result").replaceChildren(el("p", { className: "card error",
      textContent: "The two recordings have different pitches. Use the same sound source." }));
  }
  const loss = Math.round(open.relative_db - closed.relative_db);
  const words = loss >= 3 ? `Closing the door took about ${loss} dB away from the beeps.`
    : "The door made little measurable difference.";
  $("#door-result").replaceChildren(el("div", { className: "card" },
    el("div", { className: "drop", textContent: loss > 0 ? `-${loss} dB` : `${-loss} dB` }),
    el("p", { textContent: words }),
    loss >= 10 && el("p", { textContent: "That is a large drop. An alarm inside the bedroom, "
      + "linked to the one outside, is worth considering." }),
    (open.processed || closed.processed) && el("p", { className: "error",
      textContent: "The phone seems to have altered the sound, so treat this figure with care." }),
    el("p", { className: "hint", textContent: "A comparison, not a loudness reading. It does not "
      + "show whether the alarm is loud enough to wake anyone." })));
  $("#door-result").scrollIntoView({ behavior: "smooth" });
}

async function take(which, audio) {
  state[which] = null;
  show();
  const reading = await request("/level", { method: "POST", wav: audio });
  const bad = problem(reading);
  const player = el("audio", { controls: true, src: URL.createObjectURL(audio) });
  $(`#door-${which}-note`).replaceChildren(
    el("span", { className: bad ? "error" : "",
      textContent: bad || `Heard the beeps at ${Math.round(reading.frequency_hz)} Hz.` }), player);
  state[which] = bad ? null : reading;
  show();
}

async function sample(button) {
  button.disabled = true;
  try {
    for (const which of ["open", "closed"]) {
      const response = await fetch(`samples/door-${which}.wav`);
      if (!response.ok) throw new Error("Sample recording is missing.");
      await take(which, await response.blob());
    }
    $("#door-result").prepend(el("p", { className: "hint", textContent: "Our test: a laptop "
      + "playing the smoke alarm pattern (not a real alarm), filtered to the beep pitch." }));
  } catch (error) {
    $("#door-result").replaceChildren(el("p", { className: "card error",
      textContent: error.message }));
  } finally {
    button.disabled = false;
  }
}

export function setupDoor() {
  for (const which of ["open", "closed"]) {
    $(`#door-${which}`).append(captureWidget(`Record with door ${which}`,
      (audio) => take(which, audio)));
  }
  $("#door-sample").onclick = (event) => sample(event.currentTarget);
}
