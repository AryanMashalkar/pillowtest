// Turn a reference meter reading into a saved calibration.
import { $, el, request, showError } from "./core.js";
import { captureWidget } from "./capture.js";

async function calibrate(audio) {
  const meter = $("#cal-meter").value;
  if (!meter) throw new Error("Type the meter reading first, then record or upload again.");
  $("#cal-message").textContent = "";
  const query = {
    device_name: $("#cal-name").value.trim() || "My phone",
    meter_dba: meter,
    meter_class: $("#cal-class").value,
  };
  const device = await request("/devices/from-recording", { method: "POST", query, wav: audio });
  $("#cal-message").textContent =
    `Saved "${device.name}", give or take ${device.uncertainty_db} dB.`;
  await refreshCalibrations();
}

export async function refreshCalibrations() {
  try {
    const devices = await request("/devices");
    $("#cal-list").replaceChildren(...devices.map((d) => {
      const remove = el("button", { textContent: "Delete" });
      remove.onclick = async () => {
        await request(`/devices/${d.id}`, { method: "DELETE" });
        await refreshCalibrations();
      };
      return el("li", { className: "row" },
        `${d.name}: give or take ${d.uncertainty_db} dB${d.stale ? " (old)" : ""}`, remove);
    }));
    if (!devices.length) $("#cal-list").append(el("li", { textContent: "None yet." }));
  } catch (error) {
    showError($("#cal-list"), error);
  }
}

export function setupCalibrate() {
  $("#cal-capture").append(captureWidget("Record alarm for calibration", calibrate));
}
