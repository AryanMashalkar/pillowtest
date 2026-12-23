// Emergency calls are plain tel: links. The alert is only drafted; the person sends it.
import { $ } from "./core.js";

const MESSAGE = "EMERGENCY: I need help. My smoke alarm may be going off. Please call me, "
  + "and call 112 if I do not answer.";

function location() {
  return new Promise((resolve) => {
    if (!navigator.geolocation) return resolve("");
    navigator.geolocation.getCurrentPosition(
      (p) => resolve(` I am at https://maps.google.com/?q=${p.coords.latitude},${p.coords.longitude}`),
      () => resolve(""), { timeout: 5000 });
  });
}

export function setupHelp() {
  const number = $("#kin");
  number.value = localStorage.getItem("pillowtest-kin") || "";
  number.onchange = () => localStorage.setItem("pillowtest-kin", number.value.trim());
  $("#kin-send").onclick = async () => {
    const to = number.value.replace(/[^+\d]/g, "");
    if (!to) {
      $("#kin-note").textContent = "Type their phone number first.";
      return;
    }
    const where = $("#kin-place").checked ? await location() : "";
    window.location.href = `sms:${to}?body=${encodeURIComponent(MESSAGE + where)}`;
  };
}
