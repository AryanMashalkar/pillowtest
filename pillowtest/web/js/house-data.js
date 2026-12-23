// What the 3D view shows: the latest reading per room and door state.
import { request } from "./core.js";
import { VERDICTS } from "./result.js";

const URGENCY = ["below_target", "borderline", "inconclusive", "untested", "meets_target"];

export async function roomStates(homeId) {
  const rooms = await request(`/homes/${homeId}/ranking`);
  return Promise.all(rooms.map(async (room) => {
    const latest = {};
    for (const record of await request(`/rooms/${room.id}/history`)) {
      latest[record.door_closed] = record;
    }
    const records = Object.values(latest).sort(
      (a, b) => URGENCY.indexOf(a.verdict) - URGENCY.indexOf(b.verdict));
    const worst = records[0];
    const lines = records.map((r) => `Door ${r.door_closed ? "closed" : "open"}: ` +
      (r.level_dba === null ? VERDICTS[r.verdict] : `${r.level_dba} dBA`));
    return {
      verdict: room.verdict,
      doorClosed: Boolean(worst?.door_closed),
      label: [room.name, ...(lines.length ? lines : ["Not tested"])].join("\n"),
    };
  }));
}
