// The small window for visitors: "Sign in to use your tray." The server remembers what they chose.

import { announce } from "./announce.js";

const gate = document.querySelector("[data-gate]");
let openedFrom = null;

const post = (form) => fetch(form.action, { method: "POST", body: new FormData(form), headers: { Accept: "application/json" } });

// Save the choice first, so it is waiting by the time Sign in is pressed. Returns any problem.
export async function askToSignIn(form) {
  try {
    const { error } = await (await post(form)).json();
    if (error) return error;
  } catch {
    return "The shed did not answer. Check your connection and try again.";
  }
  openedFrom = document.activeElement;
  gate.showModal();
  return "";
}

function keepLooking() {
  gate.close();
  openedFrom?.focus();
  post(gate.querySelector("[data-gate-forget]")).catch(() => announce("The shed did not answer."));
}

if (gate) {
  gate.addEventListener("cancel", (event) => { event.preventDefault(); keepLooking(); });
  gate.addEventListener("submit", (event) => { event.preventDefault(); keepLooking(); });
  // A press on the dark area around the window.
  gate.addEventListener("click", (event) => { if (event.target === gate) keepLooking(); });
  gate.addEventListener("keydown", (event) => {
    // Escape may close the window without a cancel event, so it is handled here as well.
    if (event.key === "Escape") { event.preventDefault(); keepLooking(); }
    if (event.key !== "Tab") return;
    const stops = [...gate.querySelectorAll("a, button")];
    const [first, last] = [stops[0], stops.at(-1)];
    if (document.activeElement !== (event.shiftKey ? first : last)) return;
    event.preventDefault();
    (event.shiftKey ? last : first).focus();
  });
}
