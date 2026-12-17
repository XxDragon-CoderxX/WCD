// Loans by day: 60 days in a strip that shows seven at a time. The browser does the scrolling, so a
// trackpad and a finger work by themselves. This adds the scroll bar, the buttons, the keys and the choice.

import { announce } from "./announce.js";
import { motionIsOff } from "./motion.js";

const KEYS = { ArrowLeft: -1, ArrowRight: 1, PageUp: -7, PageDown: 7, Home: -60, End: 60 };

export class DayStrip {
  constructor(card) {
    this.card = card;
    this.strip = card.querySelector("[data-week-scroll]");
    this.chosen = this.days.findIndex((day) => day.hasAttribute("aria-current"));
    this.today = card.querySelector("[data-week-today]");
    for (const button of card.querySelectorAll("[data-week-step]")) {
      button.hidden = false;
      button.addEventListener("click", () => this.scrollTo(this.first + 7 * Number(button.dataset.weekStep)));
    }
    this.today.addEventListener("click", () => this.goToToday());
    this.slider = card.querySelector("[data-week-slider]");
    this.slider.hidden = false;
    this.slider.addEventListener("input", () => { this.strip.scrollLeft = this.left(Number(this.slider.value)); });
    // While the bar is held, it leads and the strip follows.
    this.isHeld = false;
    this.slider.addEventListener("pointerdown", () => { this.isHeld = true; });
    for (const name of ["pointerup", "pointercancel"]) window.addEventListener(name, () => { this.isHeld = false; });
    this.strip.addEventListener("click", (event) => this.onClick(event));
    this.strip.addEventListener("keydown", (event) => this.onKey(event));
    this.strip.addEventListener("scroll", () => this.describe(), { passive: true });
    window.addEventListener("resize", () => this.describe());
    this.choose(this.chosen);
    if (this.chosen > 6) this.strip.scrollLeft = this.left(this.chosen);
    this.describe();
  }

  get days() { return [...this.strip.querySelectorAll("[data-day]")]; }

  left(index) { return this.days[index].offsetLeft - this.days[0].offsetLeft; }

  // The first day in view. Near the end the strip stops before that day reaches the left edge.
  get first() { return Math.round(this.strip.scrollLeft / this.left(1)); }

  get lastFirst() { return this.days.length - 7; }

  scrollTo(index) {
    const to = Math.min(Math.max(index, 0), this.lastFirst);
    this.strip.scrollTo({ left: this.left(to), behavior: motionIsOff() ? "auto" : "smooth" });
  }

  // Which days are in view, and whether there are more on each side.
  describe() {
    const { first, days } = this;
    const last = Math.min(first + 6, days.length - 1);
    this.card.querySelector("[data-week-span]").textContent = `${days[first].dataset.date} to ${days[last].dataset.date}`;
    if (!this.isHeld) this.slider.value = first;
    this.slider.setAttribute("aria-valuetext", this.card.querySelector("[data-week-span]").textContent);
    for (const button of this.card.querySelectorAll("[data-week-step]")) {
      button.setAttribute("aria-disabled", Number(button.dataset.weekStep) < 0 ? first <= 0 : first >= this.lastFirst);
    }
    const isAway = first > 0 || this.chosen > 0;
    if (!isAway && document.activeElement === this.today) days[0].focus({ preventScroll: true });
    this.today.hidden = !isAway;
  }

  // Only the chosen day is a Tab stop. The arrow keys reach the others.
  choose(index) {
    this.chosen = index;
    const { days } = this;
    const chosen = days[index];
    for (const day of days) {
      day.tabIndex = day === chosen ? 0 : -1;
      if (day !== chosen) day.removeAttribute("aria-current");
    }
    chosen.setAttribute("aria-current", "date");
    this.card.querySelector("[data-week-title]").textContent = chosen.dataset.title;
    this.card.querySelector("[data-week-text]").textContent = chosen.dataset.text;
    for (const link of this.card.querySelectorAll("[data-week-link]")) link.href = `/desk/loans?day=${chosen.dataset.day}`;
  }

  // After a live update the fresh page marks today, so mark the chosen day again.
  restore() {
    this.choose(this.chosen);
    this.describe();
  }

  goToToday() {
    this.choose(0);
    this.scrollTo(0);
    this.describe();
    this.say();
  }

  say() {
    const { title, text } = this.days[this.chosen].dataset;
    announce(`${title}. ${text}`);
  }

  onClick(event) {
    const day = event.target.closest("[data-day]");
    if (!day || event.metaKey || event.ctrlKey || event.shiftKey) return;
    event.preventDefault();
    this.choose(this.days.indexOf(day));
    this.describe();
    this.say();
  }

  onKey(event) {
    if (!(event.key in KEYS) || event.altKey || event.metaKey || event.ctrlKey) return;
    event.preventDefault();
    const to = Math.min(Math.max(this.chosen + KEYS[event.key], 0), this.days.length - 1);
    this.choose(to);
    this.days[to].focus({ preventScroll: true });
    const { first } = this;
    if (to < first) this.scrollTo(to);
    else if (to > first + 6) this.scrollTo(to - 6);
    this.describe();
  }
}
