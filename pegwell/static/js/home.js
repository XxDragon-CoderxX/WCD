// The home page: the "One canopy, one month" scene and the dial.

import { Dial } from "./dial.js";
import { makeAsker } from "./fresh.js";
import { countTo, slideIn } from "./motion.js";

// The scene is pinned by CSS. Scroll position only chooses which of three steps to show.
function setUpMonth() {
  const pinned = document.querySelector("[data-month-pinned]");
  const loans = [...pinned.querySelectorAll("[data-month-loan]")];
  const canopy = pinned.querySelector("[data-month-canopy]");
  const days = [...pinned.querySelectorAll("[data-loan]")];
  const end = pinned.querySelector("[data-month-end]");
  let shown = 0;

  function showStep(step) {
    if (step === shown) return;
    shown = step;
    loans.forEach((loan, n) => loan.classList.toggle("month__loan--now", n + 1 === step));
    canopy.classList.toggle("month__canopy--2", step === 2);
    canopy.classList.toggle("month__canopy--3", step === 3);
    for (const day of days) day.classList.toggle("april__day--open", Number(day.dataset.loan) > step);
    end.hidden = step < 3;
  }

  function onScroll() {
    const box = pinned.getBoundingClientRect();
    const distance = box.height - window.innerHeight;
    if (distance <= 0) return;
    const progress = Math.min(Math.max(-box.top / distance, 0), 0.999);
    showStep(1 + Math.floor(progress * 3));
  }

  pinned.classList.add("month__pinned--ready");
  window.addEventListener("scroll", onScroll, { passive: true });
  window.addEventListener("resize", onScroll);
  onScroll();
}

// The same dial as the planner. Every turn asks for the short list for that many people.
function setUpQuickPlan() {
  const form = document.querySelector("[data-quick]");
  const answer = document.querySelector("[data-quick-answer]");
  const ask = makeAsker((page) => showList(answer, page.body), () => {});
  const update = () => {
    const values = new FormData(form);
    ask(`/api/quick-plan?${new URLSearchParams({ people: values.get("people"), place: values.get("place") })}`);
  };
  form.querySelector("[data-quick-button]").hidden = true;
  form.addEventListener("submit", (event) => { event.preventDefault(); update(); });
  form.addEventListener("change", (event) => { if (event.target.name === "place") update(); });
  new Dial(form.querySelector("[data-dial]"), update);
  update();
}

// Replace the list, then let each number count from its old value and new rows slide in.
function showList(answer, fresh) {
  const before = new Map([...answer.querySelectorAll("[data-line]")].map((row) => [row.dataset.line, row.querySelector("[data-amount]").textContent]));
  answer.replaceChildren(...fresh.childNodes);
  for (const row of answer.querySelectorAll("[data-line]")) {
    const number = row.querySelector("[data-amount]");
    const value = Number(number.textContent);
    if (before.has(row.dataset.line)) {
      number.textContent = before.get(row.dataset.line);
      countTo(number, value);
    } else if (before.size) slideIn(row);
  }
}

// Someone reserved, handed out or returned something: bring the counts at the top up to date.
function setUpOverview() {
  const overview = document.querySelector("[data-overview]");
  const ask = makeAsker((page) => {
    if (overview.contains(document.activeElement)) return;
    overview.replaceChildren(...page.querySelector("[data-overview]").childNodes);
  }, () => {});
  document.addEventListener("livechange", () => ask("/"));
}

setUpOverview();
setUpMonth();
setUpQuickPlan();
