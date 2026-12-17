// The item page: choosing days on the bars, in the date fields or on the calendar shows them in place
// everywhere, and Add to tray sends the item flying into the dock.

import { announce } from "./announce.js";
import { Calendar } from "./calendar.js";
import { askToSignIn } from "./gate.js";
import { makeAsker } from "./fresh.js";
import { setUpSteppers } from "./main.js";
import { bump, countTo, flyToTray, growBars, riseUp } from "./motion.js";

const PARTS = ["stage", "pick", "strip", "bar"];
const ask = makeAsker(showPage, () => announce("The shed did not answer. Try again.", { visible: true }));
let focusAfter = null;

const page = document.querySelector("main");
const bar = () => document.querySelector("[data-reserve]");

const part = (name, page = document) => page.querySelector(`[data-swap="${name}"]`);

function showPage(page, address) {
  const [free, ring] = [part("pick").querySelector("[data-count]").textContent, part("pick").querySelector("[data-ring]").getAttribute("stroke-dasharray")];
  const hadBar = Boolean(bar());
  for (const name of PARTS) part(name).replaceChildren(...part(name, page).childNodes);
  window.history.replaceState(window.history.state, "", address);
  document.querySelector(".back > .link").href = page.querySelector(".back > .link").getAttribute("href");
  setUpPick();
  calendar.refresh();
  moveNumbers(free, ring);
  if (bar() && !hadBar) riseUp(bar());
  if (typeof focusAfter === "string") document.querySelector(focusAfter)?.focus();
  else if (focusAfter) calendar.focus(focusAfter.day);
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
  setUpSteppers(part("bar"));
  pick.querySelector("[data-dates-button]").hidden = true;
}

// Once the bar at the bottom is open, every way of choosing days keeps it open and up to date.
function show(address, focus, isChosen = Boolean(bar())) {
  const url = new URL(address, window.location);
  url.hash = "";
  if (isChosen) url.searchParams.set("chosen", "yes");
  focusAfter = focus;
  ask(`${url.pathname}${url.search}`);
}

const calendar = new Calendar(part("strip"), (from, to) => {
  show(`${window.location.pathname}?${new URLSearchParams({ day: from, from, to })}`, { day: to }, true);
});

part("bar").addEventListener("click", (event) => {
  const link = event.target.closest("[data-open-days], [data-clear-days]");
  if (!link || event.metaKey || event.ctrlKey || event.shiftKey) return;
  event.preventDefault();
  calendar.forget();
  const { href, dataset } = link;
  const from = new URL(href).searchParams.get("from") ?? document.querySelector("[data-days] [aria-current]")?.dataset.day;
  show(href, { day: from }, "openDays" in dataset);
});

part("pick").addEventListener("click", (event) => {
  const bar = event.target.closest(".bars__day");
  if (!bar || event.metaKey || event.ctrlKey || event.shiftKey) return;
  event.preventDefault();
  calendar.forget();
  show(bar.href, `.bars__day[href="${bar.getAttribute("href")}"]`);
});

part("pick").addEventListener("change", (event) => {
  const dates = event.target.closest("[data-dates]");
  if (!dates) return;
  const { from, to } = dates.elements;
  if (!from.value || !to.value) return;
  if (to.value < from.value) (event.target === from ? to : from).value = event.target.value;
  calendar.forget();
  show(`${dates.getAttribute("action")}?${new URLSearchParams({ from: from.value, to: to.value })}`, `#${event.target.id}`);
});

// Changing the number after adding means the tray is out of step again.
// The panel and the bar each hold the number, so one follows the other.
page.addEventListener("input", (event) => {
  if (event.target.name !== "quantity" || !event.target.closest("[data-tray-add], [data-want]")) return;
  for (const number of page.querySelectorAll("[data-tray-add] [name=quantity], [data-want] [name=quantity]")) number.value = event.target.value;
  for (const button of page.querySelectorAll("[data-tray-button].button--done")) {
    button.classList.remove("button--done");
    button.textContent = "Change tray";
  }
});

// A visitor has no tray yet, so the same button opens the small window instead.
page.addEventListener("submit", async (event) => {
  if (!event.target.matches("[data-want]")) return;
  event.preventDefault();
  const problem = event.target.querySelector("[data-tray-error]");
  problem.textContent = await askToSignIn(event.target);
  problem.hidden = !problem.textContent;
  if (problem.textContent) announce(problem.textContent);
});

page.addEventListener("submit", async (event) => {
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
  for (const button of page.querySelectorAll("[data-tray-button]")) {
    button.textContent = `${form.elements.quantity.value} added to tray`;
    button.classList.add("button--done");
  }
  page.querySelector("[data-tray-dates]")?.remove();
  page.querySelector("[data-tray-next]").hidden = false;
  announce(answer.message);
  await flyToTray([document.querySelector("[data-hero] .peg__item")]);
  document.querySelector("[data-tray-slot]").innerHTML = answer.tray;
  bump(document.querySelector("[data-tray-count]"));
}

setUpPick();
growBars([...document.querySelectorAll(".bars__bar")]);
