// A record button with a timer, plus WAV upload. Calls onAudio with the finished file.
import { el } from "./core.js";
import { startRecording } from "./recorder.js";

const SECONDS = 20;

export function captureWidget(label, onAudio) {
  const button = el("button", { type: "button", className: "big", textContent: label });
  const status = el("p", { className: "hint", role: "status" });
  const file = el("input", { type: "file", accept: ".wav,audio/wav" });
  let session = null;
  let timer = null;

  async function send(blob) {
    button.disabled = file.disabled = true;
    status.textContent = "Analysing...";
    try {
      await onAudio(blob);
      status.textContent = "";
    } catch (error) {
      status.textContent = error.message;
    } finally {
      button.disabled = file.disabled = false;
    }
  }

  function finish() {
    clearInterval(timer);
    const blob = session.stop();
    session = null;
    button.textContent = label;
    send(blob);
  }

  button.onclick = async () => {
    if (session) return finish();
    button.disabled = true;
    try {
      session = await startRecording();
    } catch (error) {
      status.textContent = error.message;
      return;
    } finally {
      button.disabled = false;
    }
    const note = session.processed.length
      ? ` Warning: this browser kept ${session.processed.join(", ")} on.` : "";
    let left = SECONDS;
    const tick = () => {
      button.textContent = `Stop recording (${left})`;
      status.textContent = "Recording. Press and hold the alarm's test button now." + note;
    };
    tick();
    timer = setInterval(() => { left -= 1; left > 0 ? tick() : finish(); }, 1000);
  };
  file.onchange = () => {
    const chosen = file.files[0];
    file.value = "";
    if (chosen) send(chosen);
  };
  return el("div", {}, button, status, el("label", {}, "Or upload a WAV recording", file));
}
