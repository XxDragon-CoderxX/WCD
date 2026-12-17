// The desk: tabs on a phone, the undo countdown, and live updates.

import { listen } from "./live.js";

const page = document.querySelector("main");

// On a phone only one column shows at a time. Without this script all three are stacked.
function setUpTabs(chosen = window.location.hash || "#waiting") {
  const tabs = [...page.querySelectorAll(".desk__tab")];
  const target = tabs.some((tab) => tab.hash === chosen) ? chosen : "#waiting";
  for (const tab of tabs) {
    if (tab.hash === target) tab.setAttribute("aria-current", "true");
    else tab.removeAttribute("aria-current");
  }
  for (const part of page.querySelectorAll("[data-desk-part]")) {
    part.classList.toggle("desk__column--off", `#${part.id}` !== target);
  }
}

page.addEventListener("click", (event) => {
  const tab = event.target.closest(".desk__tab");
  if (!tab) return;
  event.preventDefault();
  window.history.replaceState(null, "", tab.hash);
  setUpTabs(tab.hash);
});

// A link or a typed address such as /desk#coming-back, followed while the desk is already open.
window.addEventListener("hashchange", () => setUpTabs());

// After a button is pressed the page reloads, so remember which tab it was on.
page.addEventListener("submit", (event) => {
  const part = event.target.closest("[data-desk-part]");
  if (part) window.sessionStorage.setItem("desk-tab", `#${part.id}`);
  // The card travels to its next column while the page reloads. See transitions.js.
  const card = event.target.closest(".ticket[id]");
  if (card) window.sessionStorage.setItem("moving-card", card.id);
});

function setUpUndo() {
  const undo = page.querySelector("[data-undo]");
  if (undo) window.setTimeout(() => undo.remove(), Number(undo.dataset.undo) * 1000);
}

// Redraw the desk after someone else's change, unless the steward is in the middle of typing.
async function refresh() {
  const desk = page.querySelector("[data-desk]");
  const isBusy = desk.contains(document.activeElement) || page.querySelector("[data-undo]") || page.querySelector(".more[open]");
  if (isBusy) {
    page.querySelector("[data-desk-changed]").hidden = false;
    return;
  }
  const response = await fetch("/desk").catch(() => null);
  if (!response?.ok) return;
  const fresh = new DOMParser().parseFromString(await response.text(), "text/html");
  const current = page.querySelector(".desk__tab[aria-current]").hash;
  desk.replaceWith(fresh.querySelector("[data-desk]"));
  setUpTabs(current);
}

setUpTabs(window.location.hash || window.sessionStorage.getItem("desk-tab") || "#waiting");
window.sessionStorage.removeItem("desk-tab");
setUpUndo();
listen(refresh);
