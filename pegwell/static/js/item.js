// The item page: tapping a bar or changing a date shows those days in place, and Add to tray
// sends the item flying into the dock.

import { announce } from "./announce.js";
import { askToSignIn } from "./gate.js";
import { makeAsker } from "./fresh.js";
import { setUpSteppers } from "./main.js";
import { bump, countTo, flyToTray, growBars } from "./motion.js";

const PARTS = ["stage", "pick", "strip"];
const ask = makeAsker(showPage, () => announce("The shed did not answer. Try again.", { visible: true }));
let focusAfter = null;

const part = (name, page = document) => page.querySelector(`[data-swap="${name}"]`);

function showPage(page, address) {
  const [free, ring] = [part("pick").querySelector("[data-count]").textContent, part("pick").querySelector("[data-ring]").getAttribute("stroke-dasharray")];
  for (const name of PARTS) part(name).replaceChildren(...part(name, page).childNodes);
  window.history.replaceState(window.history.state, "", address);
  document.querySelector(".back > .link").href = page.querySelector(".back > .link").getAttribute("href");
  setUpPick();
  moveNumbers(free, ring);
  if (focusAfter) document.querySelector(focusAfter)?.focus();
  announce(`${part("pick").querySelector("[data-count]").textContent} ${part("pick").querySelector("[data-free-text]").textContent}`);
}

// Start the new number and ring from the old ones, so they move instead of jumping.
function moveNumbers(free, ring) {
  const [number, circle] = [part("pick").querySelector("[data-count]"), part("pick").querySelector("[data-ring]")];
  const [newFree, newRing] = [Number(number.textContent), circle.getAttribute("stroke-dasharray")];
  number.textContent = free;
  countTo(number, newFree);
  circle.setAttribute("stroke-dasharray", ring);
  circle.getBoundingClientRect();
  circle.setAttribute("stroke-dasharray", newRing);
}

function setUpPick() {
  const pick = part("pick");
  setUpSteppers(pick);
  pick.querySelector("[data-dates-button]").hidden = true;
}

part("pick").addEventListener("click", (event) => {
  const bar = event.target.closest(".bars__day");
  if (!bar || event.metaKey || event.ctrlKey || event.shiftKey) return;
  event.preventDefault();
  focusAfter = `.bars__day[href="${bar.getAttribute("href")}"]`;
  ask(bar.href);
});

part("pick").addEventListener("change", (event) => {
  const dates = event.target.closest("[data-dates]");
  if (!dates) return;
  const { from, to } = dates.elements;
  if (!from.value || !to.value) return;
  if (to.value < from.value) (event.target === from ? to : from).value = event.target.value;
  focusAfter = `#${event.target.id}`;
  ask(`${dates.getAttribute("action")}?${new URLSearchParams({ from: from.value, to: to.value })}`);
});

// Changing the number after adding means the tray is out of step again.
part("pick").addEventListener("input", (event) => {
  const button = event.target.closest("[data-tray-add]")?.querySelector("[data-tray-button]");
  if (!button?.classList.contains("button--done")) return;
  button.classList.remove("button--done");
  button.textContent = "Change tray";
});

// A visitor has no tray yet, so the same button opens the small window instead.
part("pick").addEventListener("submit", async (event) => {
  if (!event.target.matches("[data-want]")) return;
  event.preventDefault();
  const problem = event.target.querySelector("[data-tray-error]");
  problem.textContent = await askToSignIn(event.target);
  problem.hidden = !problem.textContent;
  if (problem.textContent) announce(problem.textContent);
});

part("pick").addEventListener("submit", async (event) => {
  const form = event.target.closest("[data-tray-add]");
  if (!form) return;
  event.preventDefault();
  if (form.dataset.busy) return;
  form.dataset.busy = "yes";
  const problem = form.querySelector("[data-tray-error]");
  problem.hidden = true;
  try {
    const response = await fetch(form.action, { method: "POST", body: new FormData(form), headers: { Accept: "application/json" } });
    const answer = await response.json();
    if (answer.error) throw new Error(answer.error);
    showAdded(form, answer);
  } catch (error) {
    problem.textContent = error instanceof TypeError || error instanceof SyntaxError
      ? "The shed did not answer. Check your connection and try again." : error.message;
    problem.hidden = false;
    announce(problem.textContent);
  }
  delete form.dataset.busy;
});

async function showAdded(form, answer) {
  const button = form.querySelector("[data-tray-button]");
  button.textContent = `${form.elements.quantity.value} added to tray`;
  button.classList.add("button--done");
  form.querySelector("[data-tray-dates]")?.remove();
  form.querySelector("[data-tray-next]").hidden = false;
  announce(answer.message);
  await flyToTray([document.querySelector("[data-hero] .peg__item")]);
  document.querySelector("[data-tray-slot]").innerHTML = answer.tray;
  bump(document.querySelector("[data-tray-count]"));
}

setUpPick();
growBars([...document.querySelectorAll(".bars__bar")]);
