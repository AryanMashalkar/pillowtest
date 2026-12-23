// Tab switching and start-up.
import { $, showError } from "./core.js";
import { refreshCalibrations, setupCalibrate } from "./calibrate.js";
import { setupDoor } from "./door.js";
import { setupHelp } from "./help.js";
import { refreshHouse } from "./house.js";
import { refreshRooms, setupRooms } from "./rooms.js";
import { refreshChoices, setupTest } from "./test.js";

const REFRESH = { door: () => {}, help: () => {}, test: refreshChoices, calibrate: refreshCalibrations,
  rooms: refreshRooms, house: refreshHouse };

async function open(tab) {
  for (const section of document.querySelectorAll("main > section")) {
    section.hidden = section.id !== tab;
  }
  for (const item of document.querySelectorAll("nav button")) {
    item.classList.toggle("on", item.dataset.tab === tab);
  }
  try {
    await REFRESH[tab]();
  } catch (error) {
    showError($("#result"), error);
  }
}

setupDoor();
setupHelp();
setupTest();
setupCalibrate();
setupRooms();
document.querySelectorAll("nav button").forEach((b) => { b.onclick = () => open(b.dataset.tab); });
open("door");
