// Both dashboards: the arrival, live updates, the work list with Undo, and the seven bars.

import { announce } from "./announce.js";
import { makeAsker } from "./fresh.js";
import { listen } from "./live.js";
import { countTo, drawArc, drawLine, fillUp, growBars, rowLeaves, springFrom } from "./motion.js";
import { morph } from "./morph.js";

const page = document.querySelector("[data-dashboard]");
const work = page.querySelector("[data-work-list]");
const undo = page.querySelector("[data-undo]");
const week = page.querySelector("[data-week]");
let undoTimer;

// ---------- Arriving: each number and chart moves once, then everything stays still ----------

function arrive() {
  for (const number of page.querySelectorAll("[data-figure]")) {
    for (const part of number.matches("[data-number]") ? [number] : number.querySelectorAll("[data-number]")) {
      const value = Number(part.textContent);
      part.textContent = 0;
      countTo(part, value, 700);
    }
  }
  for (const line of page.querySelectorAll("[data-line]")) drawLine(line);
  page.querySelectorAll("[data-arc], [data-ring]").forEach((arc, n) => drawArc(arc, 120 + n * 110));
  page.querySelectorAll("[data-fill]").forEach(fillUp);
  growBars([...page.querySelectorAll("[data-bar]")]);
}

// ---------- Live updates: fetch this page again and change only what is different ----------

const ask = makeAsker((fresh) => {
  const next = fresh.querySelector("[data-dashboard]");
  if (!next) return;
  // The name and the initials change when a steward confirms someone's group.
  for (const part of [".dock__initials", "[data-part-of=name]", "[data-part-of=membership]", "[data-summary-line]",
    "[data-part-of=conflicts]", ".dash"]) {
    const [now, then] = [document.querySelector(part), fresh.querySelector(part)];
    if (now && then) morph(now, then);
  }
  if (work) showTab(shownTab);
  if (week) showDay(week.querySelector(`[href="${shownDay}"]`) ?? week.querySelector(".week__day"));
}, () => announce("The shed did not answer. Reload the page to see the latest.", { visible: true }));

const refresh = () => ask("/dashboard");

// ---------- The work list: tabs ----------

let shownTab = "waiting";

function showTab(name, isPress = false) {
  const before = work.querySelector(".tabs__tab[aria-current] .dock__pill")?.getBoundingClientRect();
  for (const tab of work.querySelectorAll("[data-tab-for]")) {
    if (tab.dataset.tabFor === name) tab.setAttribute("aria-current", "true");
    else tab.removeAttribute("aria-current");
  }
  for (const part of work.querySelectorAll("[data-part]")) part.hidden = part.id !== name;
  shownTab = name;
  if (isPress && before) springFrom(work.querySelector(".tabs__tab[aria-current] .dock__pill"), before);
}

function setUpTabs() {
  work.dataset.tabbed = "";
  const asked = () => [...work.querySelectorAll("[data-part]")].find((part) => `#${part.id}` === window.location.hash)?.id;
  showTab(asked() ?? "waiting");
  window.addEventListener("hashchange", () => { if (asked()) showTab(asked()); });
  work.addEventListener("click", (event) => {
    const tab = event.target.closest("[data-tab-for]");
    if (!tab) return;
    event.preventDefault();
    window.history.replaceState(window.history.state, "", tab.hash);
    showTab(tab.dataset.tabFor, true);
  });
}

// ---------- The work list: approve, decline, hand out, check in, undo ----------

async function send(form) {
  const response = await fetch(form.action, { method: "POST", body: new FormData(form), headers: { Accept: "application/json" } });
  const answer = await response.json();
  if (answer.error) throw new Error(answer.error);
  return answer;
}

function explain(error) {
  return error instanceof TypeError || error instanceof SyntaxError
    ? "The shed did not answer. Check your connection and try again." : error.message;
}

async function act(form) {
  if (form.dataset.sent) return;
  form.dataset.sent = "yes";
  const row = form.closest(".job");
  try {
    const answer = await send(form);
    const focus = nextFocus(row);
    await rowLeaves(row);
    row.remove();
    focus.focus();
    showUndo(answer);
    await refresh();
  } catch (error) {
    const problem = form.querySelector("[data-work-error]") ?? row.querySelector("[data-work-error]");
    problem.textContent = explain(error);
    problem.hidden = false;
    announce(problem.textContent);
  }
  delete form.dataset.sent;
}

// After a row leaves, the focus goes to the next thing to do, or to the tab when the list is empty.
function nextFocus(row) {
  const next = row.nextElementSibling ?? row.previousElementSibling;
  return next?.querySelector("[data-first]") ?? work.querySelector(".tabs__tab[aria-current]");
}

function showUndo({ message, batch }) {
  announce(batch ? `${message} You can undo this for 10 seconds.` : message, { visible: !batch });
  window.clearTimeout(undoTimer);
  undo.hidden = !batch;
  if (!batch) return;
  undo.querySelector("[data-undo-text]").textContent = message;
  undo.elements.batch.value = batch;
  countDown(10);
}

function countDown(seconds) {
  undoTimer = window.setTimeout(() => {
    if (undo.contains(document.activeElement)) work.querySelector(".tabs__tab[aria-current]").focus();
    undo.hidden = true;
  }, seconds * 1000);
}

async function takeBack() {
  window.clearTimeout(undoTimer);
  try {
    const { message } = await send(undo);
    announce(message, { visible: true });
  } catch (error) {
    announce(explain(error), { visible: true });
  }
  work.querySelector(".tabs__tab[aria-current]").focus();
  undo.hidden = true;
  refresh();
}

function setUpWork() {
  setUpTabs();
  page.addEventListener("submit", (event) => {
    if (event.target === undo) {
      event.preventDefault();
      takeBack();
    } else if (event.target.matches("[data-work]")) {
      event.preventDefault();
      act(event.target);
    }
  });
  if (!undo.hidden) countDown(Number(undo.dataset.undo));
}

// ---------- Loans this week ----------

let shownDay = week?.querySelector("[aria-current]").getAttribute("href");

function showDay(chosen) {
  for (const day of week.querySelectorAll(".week__day")) day.removeAttribute("aria-current");
  chosen.setAttribute("aria-current", "date");
  shownDay = chosen.getAttribute("href");
  week.querySelector("[data-week-title]").textContent = chosen.dataset.title;
  week.querySelector("[data-week-text]").textContent = chosen.dataset.text;
}

week?.addEventListener("click", (event) => {
  const day = event.target.closest(".week__day");
  if (!day || event.metaKey || event.ctrlKey || event.shiftKey) return;
  event.preventDefault();
  showDay(day);
  announce(`${day.dataset.title}. ${day.dataset.text}`);
});

// ---------- Start ----------

if (work) setUpWork();
arrive();
listen(refresh, "/events?about=loans");
