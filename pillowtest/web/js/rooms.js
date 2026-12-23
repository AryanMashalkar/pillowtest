// Homes, rooms, ranking, door comparison and reports.
import { $, el, request, showError } from "./core.js";
import { VERDICTS } from "./result.js";

const button = (textContent, onclick, className = "") =>
  el("button", { type: "button", textContent, className, onclick: async (event) => {
    try { await onclick(event); } catch (error) { alert(error.message); }
  } });

async function compare(room, output) {
  const data = await request(`/rooms/${room.id}/door-comparison`);
  output.textContent = data.available
    ? `Open ${data.open_dba} dBA, closed ${data.closed_dba} dBA: the door takes ` +
      `${data.door_loss_db} dB, give or take ${data.uncertainty_db}.`
    : data.reason;
}

async function report(home) {
  const blob = await request(`/homes/${home.id}/report`, { query: { format: "csv" } });
  const link = el("a", { href: URL.createObjectURL(blob), download: "pillowtest.csv" });
  link.click();
  URL.revokeObjectURL(link.href);
}

async function homeCard(home) {
  const rooms = await request(`/homes/${home.id}/ranking`);
  const rows = rooms.map((room) => {
    const output = el("p", { className: "hint" });
    return el("div", {}, el("div", { className: "row" },
      el("span", { textContent: room.name + (room.is_bedroom ? "" : " (not a bedroom)") }),
      el("span", { className: `badge ${room.verdict}`, textContent: VERDICTS[room.verdict] }),
      button("Door effect", () => compare(room, output)),
      button("Delete", async () => {
        if (!confirm(`Delete ${room.name} and its readings?`)) return;
        await request(`/rooms/${room.id}`, { method: "DELETE" });
        await refreshRooms();
      })), output);
  });
  const name = el("input", { required: true, maxLength: 80 });
  const bedroom = el("input", { type: "checkbox", checked: true });
  const form = el("form", {},
    el("label", {}, "New room", name),
    el("label", { className: "inline" }, bedroom, " Bedroom"),
    el("button", { textContent: "Add room" }));
  form.onsubmit = async (event) => {
    event.preventDefault();
    try {
      await request(`/homes/${home.id}/rooms`, { method: "POST",
        json: { name: name.value, is_bedroom: bedroom.checked } });
      await refreshRooms();
    } catch (error) { alert(error.message); }
  };
  return el("div", { className: "card" }, el("h2", { textContent: home.name }), ...rows, form,
    el("div", { className: "row" },
      button("Download report", () => report(home)),
      button("Delete home", async () => {
        if (!confirm(`Delete ${home.name}, its rooms and readings?`)) return;
        await request(`/homes/${home.id}`, { method: "DELETE" });
        await refreshRooms();
      }, "danger")));
}

export async function refreshRooms() {
  try {
    const homes = await request("/homes");
    $("#homes").replaceChildren(...await Promise.all(homes.map(homeCard)));
  } catch (error) {
    showError($("#homes"), error);
  }
}

export function setupRooms() {
  $("#home-form").onsubmit = async (event) => {
    event.preventDefault();
    try {
      await request("/homes", { method: "POST", json: { name: $("#home-name").value } });
      event.target.reset();
      await refreshRooms();
    } catch (error) { alert(error.message); }
  };
  $("#erase").onclick = async () => {
    if (!confirm("Delete every home, reading and calibration saved from this browser?")) return;
    try {
      await request("/my-data", { method: "DELETE" });
      await refreshRooms();
    } catch (error) { alert(error.message); }
  };
}
