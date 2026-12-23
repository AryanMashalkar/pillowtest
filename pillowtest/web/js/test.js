// The main screen: record, judge, show.
import { $, el, request, showError } from "./core.js";
import { captureWidget } from "./capture.js";
import { resultCard } from "./result.js";

const sleeper = () => ($("#age").value ? {
  age: $("#age").value,
  known_hearing_loss: $("#loss").checked,
  removes_hearing_aids: $("#aids").checked,
  sleeps_door_closed: $("#shut").checked,
} : {});

function show(card) {
  $("#result").replaceChildren(card);
  $("#result").scrollIntoView({ behavior: "smooth" });
}

async function analyse(audio) {
  const age = $("#age").value;
  const query = {
    ...sleeper(),
    device_id: $("#device").value,
    room_id: $("#room").value,
    door_closed: document.querySelector("[name=door]:checked").value,
    quiet_ambient_dba: $("#quiet").value,
  };
  $("#result").replaceChildren();
  const data = await request("/analyze", { method: "POST", query, wav: audio });
  show(resultCard(data.assessment, { audio, age, saved: data.measurement_id !== null }));
}

export async function refreshChoices() {
  const fill = (select, blank, options) => {
    const chosen = select.value;
    select.replaceChildren(el("option", { value: "", textContent: blank }),
      ...options.map(([value, textContent]) => el("option", { value, textContent })));
    if (options.some(([value]) => String(value) === chosen)) select.value = chosen;
    else if (options.length && select.id === "device") select.value = options.at(-1)[0];
  };
  const devices = await request("/devices");
  fill($("#device"), "None (pattern only, no loudness)",
    devices.map((d) => [d.id, d.stale ? `${d.name} (old, recalibrate)` : d.name]));
  const homes = await request("/homes");
  const rooms = await Promise.all(homes.map(async (home) =>
    (await request(`/homes/${home.id}/rooms`)).map((r) => [r.id, `${home.name}: ${r.name}`])));
  fill($("#room"), "Do not save", rooms.flat());
}

export function setupTest() {
  $("#test-capture").append(captureWidget("Start recording", analyse));
  $("#att").oninput = () => { $("#att-value").textContent = $("#att").value; };
  $("#synthetic").onclick = async () => {
    try {
      const data = await request("/demo", {
        query: { ...sleeper(), attenuation_db: $("#att").value } });
      show(resultCard(data.assessment, { notice: data.notice }));
    } catch (error) {
      showError($("#result"), error);
    }
  };
}
