// Draw one assessment.
import { el, request } from "./core.js";

export const VERDICTS = {
  meets_target: "Meets target", borderline: "Borderline",
  below_target: "Below target", inconclusive: "No verdict", untested: "Not tested",
};
const PATTERNS = {
  t3: "Smoke alarm (T3)", t4: "Carbon monoxide (T4)", continuous: "Steady tone",
  chirp: "Low battery chirp", none: "No alarm heard",
};

function facts(result) {
  const rows = [
    ["Heard", PATTERNS[result.pattern] + (result.frequency_hz
      ? `, ${Math.round(result.frequency_hz)} Hz` : "")],
    ["Target", result.target_dba !== null && `${result.target_dba} dBA (${result.target_basis})`],
    ["Margin", result.margin_db !== null && `${result.margin_db} dB, give or take ${result.uncertainty_db}`],
    ["Background", result.ambient_dba !== null && `${result.ambient_dba} dBA`],
    ["Over hearing threshold", result.audibility_margin_db !== null &&
      `${Math.round(result.audibility_margin_db)} dB${result.threshold_approximate ? " (approximate)" : ""}`],
  ];
  return el("dl", { className: "facts" }, ...rows.filter(([, v]) => v).flatMap(
    ([name, value]) => [el("dt", { textContent: name }), el("dd", { textContent: value })]));
}

function listen(audio, age) {
  const holder = el("div");
  const button = el("button", { textContent: `Hear it as a typical ${age}-year-old` });
  button.onclick = async () => {
    button.disabled = true;
    try {
      const blob = await request("/hearing/simulate", { method: "POST", query: { age }, wav: audio });
      const url = URL.createObjectURL(blob);
      holder.replaceChildren(el("audio", { controls: true, src: url }),
        el("p", { className: "hint", textContent: "An illustration. It does not predict waking." }));
    } catch (error) {
      holder.replaceChildren(el("p", { className: "error", textContent: error.message }));
      button.disabled = false;
    }
  };
  holder.append(button);
  return holder;
}

export function resultCard(result, { notice, audio, age, saved } = {}) {
  const list = (title, items) => items.length
    ? el("div", {}, el("h2", { textContent: title }),
      el("ul", {}, ...items.map((t) => el("li", { textContent: t }))))
    : null;
  return el("div", { className: "card" },
    notice && el("p", { className: "error", textContent: notice }),
    el("span", { className: `badge ${result.verdict}`, textContent: VERDICTS[result.verdict] }),
    result.level_dba !== null &&
      el("div", { className: "level", textContent: `${result.level_dba} dBA` }),
    el("p", { textContent: result.reason }),
    facts(result),
    list("What to do", result.recommendations.map((r) => r.text)),
    list("Keep in mind", result.warnings.map((w) => w.replace(/^[a-z_0-9]+: /, ""))),
    saved && el("p", { className: "hint", textContent: "Saved to the room." }),
    audio && age ? listen(audio, age) : null,
    result.pattern !== "none" && el("p", { className: "hint",
      textContent: "Real fire? Get out, then call 112 (or your local emergency number)." }));
}
