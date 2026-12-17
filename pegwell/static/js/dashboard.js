// Both dashboards: the arrival, live updates, the work list, and the bars.

import { announce } from "./announce.js";
import { makeAsker } from "./fresh.js";
import { DayStrip } from "./days.js";
import { setUpImpact } from "./impact.js";
import { listen } from "./live.js";
import { countTo, drawArc, drawLine, fillUp, growBars, springFrom } from "./motion.js";
import { morph } from "./morph.js";
import { setUpWork } from "./work.js";

const page = document.querySelector("[data-dashboard]");
const work = page.querySelector("[data-work-list]");
const week = page.querySelector("[data-week]");
const days = week && new DayStrip(week);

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
    "[data-part-of=conflicts]", ".dash", "[data-part-of=impact]"]) {
    const [now, then] = [document.querySelector(part), fresh.querySelector(part)];
    if (now && then) morph(now, then);
  }
  if (work) showTab(shownTab);
  days?.restore();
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

function setUpWorkList() {
  setUpTabs();
  // After a row leaves, the focus goes to the next thing to do, or to the tab when the list is empty.
  setUpWork({ page, refresh, rowsLeave: true, restingPlace: () => work.querySelector(".tabs__tab[aria-current]") });
}

// ---------- Start ----------

if (work) setUpWorkList();
arrive();
setUpImpact();
listen(refresh, "/events?about=loans");

// The Next event card's title goes to the planner with the number shown in the card.
const event = page.querySelector("[data-event-link]");
event?.closest("form").addEventListener("input", ({ target }) => {
  const link = new URL(event.href);
  link.searchParams.set("people", target.value);
  event.href = link;
});
