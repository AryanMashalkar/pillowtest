// A schematic 3D view: the alarm in the middle, one block per saved room.
import { $, el, request } from "./core.js";
import { roomStates } from "./house-data.js";

const COLORS = { meets_target: 0x3affc3, borderline: 0xffd166, below_target: 0xff4d6d,
  inconclusive: 0x8d86b8, untested: 0x8d86b8 };
let view = null;

async function createView() {
  const THREE = await import("three");
  const { OrbitControls } = await import("three/addons/controls/OrbitControls.js");
  const stage = $("#stage");
  const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
  renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(45, 1, 0.1, 200);
  const controls = new OrbitControls(camera, renderer.domElement);
  controls.enableDamping = true;
  scene.add(new THREE.HemisphereLight(0xffffff, 0x3a2350, 2));
  const rooms = new THREE.Group();
  const solid = (geometry, color, extra = {}) => new THREE.Mesh(geometry,
    new THREE.MeshStandardMaterial({ color, ...extra }));
  const alarm = solid(new THREE.CylinderGeometry(0.5, 0.6, 0.35, 32), 0xfff6ea);
  alarm.position.y = 1.8;
  const rings = [0, 1, 2].map(() => {
    const ring = new THREE.Mesh(new THREE.TorusGeometry(1, 0.03, 8, 96),
      new THREE.MeshBasicMaterial({ color: 0xffb04a, transparent: true }));
    ring.rotation.x = Math.PI / 2;
    return ring;
  });
  scene.add(rooms, alarm, ...rings);
  stage.replaceChildren(renderer.domElement);
  let tags = [];
  const still = matchMedia("(prefers-reduced-motion: reduce)").matches;

  function show(states) {
    rooms.clear();
    tags.forEach((t) => t.node.remove());
    const radius = Math.max(4.5, states.length * 0.75);
    tags = states.map((state, i) => {
      const angle = (i / states.length) * Math.PI * 2 + Math.PI; // two rooms sit side by side
      const room = new THREE.Group();
      room.position.set(Math.cos(angle) * radius, 0, Math.sin(angle) * radius);
      room.lookAt(0, 0, 0); // the door side faces the alarm
      const color = COLORS[state.verdict];
      const floor = solid(new THREE.BoxGeometry(3, 0.2, 3), color,
        { emissive: color, emissiveIntensity: 0.35 });
      const walls = solid(new THREE.BoxGeometry(3, 1.6, 3), 0x8f7bff,
        { transparent: true, opacity: 0.16, depthWrite: false });
      walls.position.y = 0.9;
      const hinge = new THREE.Group();
      hinge.position.set(-0.5, 0.1, 1.52);
      const door = solid(new THREE.BoxGeometry(1, 1.4, 0.1), 0xd98a4e);
      door.position.set(0.5, 0.7, 0);
      hinge.add(door);
      hinge.rotation.y = state.doorClosed ? 0 : -1.7;
      room.add(floor, walls, hinge);
      rooms.add(room);
      const node = el("div", { className: "tag", textContent: state.label });
      stage.append(node);
      return { node, at: room.position.clone().setY(2) };
    });
    // Step back on narrow screens so side rooms stay in view.
    const back = Math.max(1, 1.35 / (stage.clientWidth / stage.clientHeight || 1.35));
    camera.position.set(0, radius * 1.6 * back, radius * 2 * back);
    controls.target.set(0, 0, 0);
  }

  function frame(now) {
    requestAnimationFrame(frame);
    const width = stage.clientWidth;
    const height = stage.clientHeight;
    if (!width) return; // tab hidden
    if (renderer.domElement.clientWidth !== width) {
      renderer.setSize(width, height);
      camera.aspect = width / height;
      camera.updateProjectionMatrix();
    }
    rings.forEach((ring, i) => {
      const phase = still ? (i + 1) / 4 : (now / 2400 + i / 3) % 1;
      ring.position.y = 1.8 - phase * 1.5;
      ring.scale.setScalar(0.6 + phase * 4);
      ring.material.opacity = 1 - phase;
    });
    controls.update();
    renderer.render(scene, camera);
    for (const { node, at } of tags) {
      const point = at.clone().project(camera);
      const half = node.offsetWidth / 2;
      const x = ((point.x + 1) / 2) * width;
      node.style.left = `${Math.min(width - half, Math.max(half, x))}px`;
      node.style.top = `${((1 - point.y) / 2) * height}px`;
    }
  }
  requestAnimationFrame(frame);
  return { show };
}

async function draw() {
  const id = $("#house-home").value;
  const states = id ? await roomStates(id) : [];
  view ??= createView();
  (await view).show(states);
}

export async function refreshHouse() {
  try {
    const homes = await request("/homes");
    const select = $("#house-home");
    const chosen = select.value;
    select.replaceChildren(...homes.map((h) => el("option", { value: h.id, textContent: h.name })));
    if (homes.some((h) => String(h.id) === chosen)) select.value = chosen;
    select.onchange = () => draw().catch((error) => {
      $("#house-message").textContent = error.message;
    });
    $("#stage").hidden = !homes.length;
    $("#house-message").textContent = homes.length ? "" : "Add a home under Rooms first.";
    if (homes.length) await draw();
  } catch (error) {
    view = null;
    $("#house-message").textContent = `The 3D view could not load. ${error.message}`;
  }
}
