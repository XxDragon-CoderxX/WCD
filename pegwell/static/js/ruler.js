// The day strip: a native slider with two buttons. It reports the chosen day by number.

import { announce } from "./announce.js";
import { motionIsOff, springFrom } from "./motion.js";

const REST_MS = 400;
const WEEK = 7;

export class Ruler {
  constructor(form, onChange) {
    this.form = form;
    this.range = form.querySelector("input[type=range]");
    this.day = document.querySelector("[data-ruler-day]");
    this.summary = document.querySelector("[data-ruler-summary]");
    this.title = document.querySelector("[data-day-title]");
    this.scroller = form.querySelector("[data-ruler-scroll]");
    this.pill = form.querySelector("[data-ruler-pill]");
    this.cells = [...form.querySelectorAll(".ruler__cell")];
    this.buttons = [...form.querySelectorAll("[data-ruler-step]")];
    this.onChange = onChange;
    this.last = Number(this.range.max);
    this.range.value = this.range.defaultValue;

    this.range.addEventListener("input", () => this.move(Number(this.range.value)));
    this.range.addEventListener("keydown", (event) => this.onKey(event));
    form.addEventListener("submit", (event) => event.preventDefault());
    for (const button of this.buttons) {
      button.addEventListener("click", () => this.move(this.index + Number(button.dataset.rulerStep)));
    }
    this.keepInView(false);
  }

  get index() {
    return Number(this.range.value);
  }

  // The browser already handles the arrow keys, Home and End. Pages move by a week.
  onKey(event) {
    const steps = { PageUp: WEEK, PageDown: -WEEK };
    if (!(event.key in steps)) return;
    event.preventDefault();
    this.move(this.index + steps[event.key]);
  }

  move(index) {
    const next = Math.min(Math.max(index, 0), this.last);
    this.range.value = next;
    this.movePill(next);
    for (const button of this.buttons) {
      const atEnd = next === (button.dataset.rulerStep === "1" ? this.last : 0);
      button.toggleAttribute("aria-disabled", atEnd);
      if (atEnd) button.setAttribute("aria-disabled", "true");
    }
    this.keepInView(!motionIsOff());
    this.onChange(next);
  }

  // The white highlight springs from the old day to the new one.
  movePill(next) {
    const before = this.pill.getBoundingClientRect();
    this.cells.forEach((cell, n) => cell.classList.toggle("ruler__cell--chosen", n === next));
    if (this.pill.parentElement === this.cells[next]) return;
    this.cells[next].prepend(this.pill);
    springFrom(this.pill, before);
  }

  describe(dayName, summary) {
    if (this.title) this.title.textContent = `Free ${this.index === 0 ? "today" : `on ${dayName.split(",")[0]}`}`;
    this.day.textContent = dayName;
    this.summary.textContent = summary;
    this.range.setAttribute("aria-valuetext", `${dayName}. ${summary}`);
    // Say it only once the ruler has stopped moving.
    window.clearTimeout(this.restTimer);
    this.restTimer = window.setTimeout(() => announce(`${dayName}. ${summary}`), REST_MS);
  }

  // On a phone the strip is wider than the screen, so bring the chosen day into view.
  keepInView(smooth) {
    const cell = this.cells[this.index];
    const left = cell.offsetLeft - (this.scroller.clientWidth - cell.offsetWidth) / 2;
    this.scroller.scrollTo({ left, behavior: smooth ? "smooth" : "instant" });
  }
}
