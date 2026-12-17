// Draws pegs and list rows from the server's data. All wording comes from the server.

import { animateGlow, animateLeaving, animateReturning, animateTag } from "./motion.js";

const STAGGER_MS = 35;
const TAG_AFTER_MS = 160;  // the item leaves first, then its tag swings in
const GLOW_FIRST_MS = 250; // a live change glows, then moves

export class Pegs {
  constructor(root) {
    this.pegs = new Map();
    for (const element of root.querySelectorAll("[data-item]")) {
      this.pegs.set(Number(element.dataset.item), {
        element,
        link: element.querySelector(".peg__link"),
        outline: element.querySelector(".peg__outline"),
        item: element.querySelector(".peg__item"),
        tag: element.querySelector(".peg__tag"),
        count: element.querySelector(".peg__count"),
      });
    }
    this.rows = new Map([...root.querySelectorAll("[data-row]")].map((row) => [Number(row.dataset.row), row]));
    this.shown = new Map();
  }

  get ids() {
    return [...this.pegs.keys()];
  }

  // Remember what the server drew, so the first move animates only real changes.
  remember(states) {
    for (const [id, state] of states) this.shown.set(id, state);
  }

  // states: [[id, peg], ...] for one day. Only pegs that changed are touched.
  show(states, { glow = false } = {}) {
    const changed = states.filter(([id, state]) => this.pegs.has(id) && !isSame(this.shown.get(id), state));
    changed.forEach(([id, state], order) => {
      this.draw(id, state, STAGGER_MS * order + (glow ? GLOW_FIRST_MS : 0));
      if (glow) animateGlow(this.pegs.get(id).outline);
    });
  }

  draw(id, state, delay) {
    const before = this.shown.get(id);
    const { link, item, tag, count } = this.pegs.get(id);
    this.shown.set(id, state);
    link.setAttribute("aria-label", state.label);
    count.textContent = `${state.free} of ${state.total} free`;
    item.classList.toggle("peg__item--away", !state.hanging);
    tag.replaceChildren(...state.tag.map(makeTagLine));
    tag.hidden = state.tag.length === 0;
    tag.classList.toggle("peg__tag--late", state.state === "late");
    tag.classList.toggle("peg__tag--low", state.hanging);
    this.drawRow(id, state);

    if (before && before.hanging && !state.hanging) animateLeaving(item, delay);
    if (before && !before.hanging && state.hanging) animateReturning(item, delay);
    if (state.tag.length && String(before?.tag) !== String(state.tag)) animateTag(tag, delay + TAG_AFTER_MS);
  }

  drawRow(id, state) {
    const row = this.rows.get(id);
    if (!row) return;
    row.querySelector("[data-row-free]").textContent = `${state.free} of ${state.total} free`;
    row.querySelector("[data-row-status]").textContent = state.tag.join(", ") || "On the board";
  }
}

function makeTagLine(text) {
  const line = document.createElement("span");
  line.className = "peg__line";
  line.textContent = text;
  return line;
}

function isSame(a, b) {
  return Boolean(a) && a.label === b.label && a.state === b.state;
}
