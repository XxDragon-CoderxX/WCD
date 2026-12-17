// The planner: every touch of the dial, a switch or a field asks the server for a new list,
// so the rules live in one place. This file moves the rows from the old list to the new one.

import { announce } from "./announce.js";
import { Dial } from "./dial.js";
import { askToSignIn } from "./gate.js";
import { makeAsker } from "./fresh.js";
import { setUpPrint } from "./main.js";
import { countTo, flyToTray, glideFrom, motionIsOff, slideIn, slideOut } from "./motion.js";

const REST_MS = 600;
const form = document.querySelector("[data-plan-form]");
const pull = document.querySelector("[data-pull]");
const errors = document.querySelector("[data-plan-errors]");
const ask = makeAsker(showAnswer, () => announce("The shed did not answer. Try again.", { visible: true }));
let restTimer;

function address() {
  const values = new FormData(form);
  // A switch that is on sends two answers. The first one counts.
  return `/plan?${new URLSearchParams(["kind", "from", "to", "people", "place", "food"].map((name) => [name, values.get(name)]))}`;
}

function update() {
  const { from, to } = form.elements;
  if (from.value && to.value && to.value < from.value) to.value = from.value;
  ask(address());
}

function showAnswer(page, url) {
  window.history.replaceState(null, "", url);
  errors.replaceChildren(...page.querySelector("[data-plan-errors]").childNodes);
  const [now, next] = [pull.querySelector("[data-pull-list]"), page.querySelector("[data-pull-list]")];
  if (now && next) changeList(now, next);
  else pull.replaceChildren(...page.querySelector("[data-pull]").childNodes);
  if (!now) setUpPrint(pull);
  countItems();
  // Say it only once the dial has stopped moving.
  window.clearTimeout(restTimer);
  restTimer = window.setTimeout(sayList, REST_MS);
}

function changeList(now, next) {
  for (const part of ["[data-pull-hidden]", "[data-pull-lead]", "[data-pull-button]"]) {
    now.querySelector(part)?.replaceChildren(...next.querySelector(part).childNodes);
  }
  const list = now.querySelector("[data-lines]");
  const rows = new Map([...list.querySelectorAll("[data-line]")].map((row) => [row.dataset.line, row]));
  const tops = new Map([...rows.values()].map((row) => [row, row.getBoundingClientRect().top]));
  const wanted = [...next.querySelectorAll("[data-line]")].map((fresh) => {
    const row = rows.get(fresh.dataset.line);
    if (row) changeRow(row, fresh);
    rows.delete(fresh.dataset.line);
    return row ?? document.adoptNode(fresh);
  });
  for (const gone of rows.values()) {
    delete gone.dataset.line;
    // A row on its way out is still in the form, so its amount must not be sent.
    gone.querySelector("[data-pull-quantity]").disabled = true;
    slideOut(gone);
  }
  wanted.forEach((row) => list.append(row));
  for (const row of wanted) {
    if (tops.has(row)) glideFrom(row, tops.get(row));
    else slideIn(row);
  }
}

function changeRow(row, fresh) {
  row.querySelector("[data-what]").replaceChildren(...fresh.querySelector("[data-what]").childNodes);
  countTo(row.querySelector("[data-amount]"), Number(fresh.querySelector("[data-amount]").textContent));
  const [ring, newRing] = [row.querySelector("[data-ring]"), fresh.querySelector("[data-ring]")];
  ring.setAttribute("stroke-dasharray", newRing.getAttribute("stroke-dasharray"));
  ring.setAttribute("class", newRing.getAttribute("class"));
  const [input, newInput] = [row.querySelector("[data-pull-quantity]"), fresh.querySelector("[data-pull-quantity]")];
  input.value = newInput.value;
  if (newInput.hasAttribute("aria-describedby")) input.setAttribute("aria-describedby", newInput.getAttribute("aria-describedby"));
  else input.removeAttribute("aria-describedby");
}

// The button always says how many items it will reserve.
function chosenInputs() {
  return [...pull.querySelectorAll("[data-line] [data-pull-quantity]")].filter((input) => Number(input.value) > 0);
}

function countItems() {
  const count = chosenInputs().length;
  const text = pull.querySelector("[data-pull-count]");
  if (text) text.textContent = `${count} ${count === 1 ? "item" : "items"}`;
}

function sayList() {
  const lead = pull.querySelector("[data-pull-lead]")?.textContent ?? "";
  const short = pull.querySelectorAll("[data-line] .field__error").length;
  if (lead) announce(`${lead} ${pull.querySelectorAll("[data-line]").length} items, ${short} short.`);
}

// Every chosen item flies to the tray, the button confirms, then the form is sent.
pull.addEventListener("submit", async (event) => {
  const list = event.target;
  if (list.getAttribute("action") === "/want") {
    event.preventDefault();
    const problem = await askToSignIn(list);
    if (problem) announce(problem, { visible: true });
    return;
  }
  if (motionIsOff() || list.dataset.sent) return;
  event.preventDefault();
  const count = chosenInputs().length;
  const button = list.querySelector("[data-pull-button]");
  await flyToTray(chosenInputs().map((input) => input.closest("[data-line]").querySelector(".art")));
  button.classList.add("button--done");
  button.textContent = `${count} in the tray`;
  countTo(document.querySelector("[data-tray-count]"), count);
  list.submit();
});

pull.addEventListener("input", countItems);
form.querySelector("[data-plan-button]").hidden = true;
form.addEventListener("submit", (event) => { event.preventDefault(); update(); });
form.addEventListener("change", (event) => { if (!event.target.matches("[name=people]")) update(); });
new Dial(form.querySelector("[data-dial]"), update);

// A bare /plan has no list yet. A number may also have been changed before this script arrived.
if (pull.querySelector("[data-pull-list]")) countItems();
else if (!errors.childElementCount) update();
