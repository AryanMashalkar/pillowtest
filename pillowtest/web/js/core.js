// Shared helpers: DOM building and API calls. Text is only ever set with textContent.
export const $ = (selector) => document.querySelector(selector);

export function el(tag, props = {}, ...children) {
  const node = Object.assign(document.createElement(tag), props);
  node.append(...children.filter((c) => c !== null && c !== undefined && c !== false));
  return node;
}

function key() {
  // Keeps one browser's data apart from another's. This is not a login.
  let value = localStorage.getItem("pillowtest-key");
  if (!value) {
    const bytes = crypto.getRandomValues(new Uint8Array(24));
    value = Array.from(bytes, (b) => b.toString(16).padStart(2, "0")).join("");
    localStorage.setItem("pillowtest-key", value);
  }
  return value;
}

export async function request(path, { method = "GET", query = {}, json, wav } = {}) {
  const url = new URL("api/v1" + path, document.baseURI);
  for (const [name, value] of Object.entries(query)) {
    if (value !== "" && value !== null && value !== undefined && value !== false) {
      url.searchParams.set(name, value);
    }
  }
  const headers = { "X-PillowTest-Key": key() };
  let body;
  if (json) { headers["Content-Type"] = "application/json"; body = JSON.stringify(json); }
  if (wav) { headers["Content-Type"] = "audio/wav"; body = wav; }
  let response;
  try {
    response = await fetch(url, { method, headers, body });
  } catch {
    throw new Error("Cannot reach the PillowTest server.");
  }
  if (!response.ok) {
    const data = await response.json().catch(() => null);
    throw new Error(data?.error?.message || `Request failed (${response.status}).`);
  }
  if (response.status === 204) return null;
  const type = response.headers.get("content-type") || "";
  return type.includes("json") ? response.json() : response.blob();
}

export function showError(target, error) {
  target.replaceChildren(el("p", { className: "card error", textContent: error.message }));
}
