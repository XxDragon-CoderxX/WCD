// The head-count dial. The number in the middle is a real field; this makes the ring turn it.

const LOW = 10;
const HIGH = 200;
const STEP = 5;
const TURN = 270; // degrees from the lowest number to the highest
const KEYS = { ArrowUp: STEP, ArrowRight: STEP, ArrowDown: -STEP, ArrowLeft: -STEP, PageUp: 25, PageDown: -25 };

export class Dial {
  constructor(root, onChange) {
    this.ring = root.querySelector("[data-dial-ring]");
    this.input = root.querySelector("input");
    this.fill = root.querySelector("[data-dial-fill]");
    this.grip = root.querySelector("[data-dial-grip]");
    this.ticks = [...root.querySelectorAll(".dial__tick")];
    this.onChange = onChange;

    Object.entries({ role: "slider", tabindex: 0, "aria-label": "People", "aria-valuemin": LOW, "aria-valuemax": HIGH })
      .forEach(([name, value]) => this.ring.setAttribute(name, value));
    this.ring.addEventListener("keydown", (event) => this.onKey(event));
    this.ring.addEventListener("pointerdown", (event) => this.onPress(event));
    this.ring.addEventListener("pointermove", (event) => {
      if (this.ring.hasPointerCapture(event.pointerId)) this.turnTo(event);
    });
    this.input.addEventListener("input", () => {
      this.draw();
      if (this.input.checkValidity()) this.onChange();
    });
    for (const button of root.querySelectorAll("[data-dial-step]")) {
      button.hidden = false;
      button.addEventListener("click", () => this.set(this.value + Number(button.dataset.dialStep)));
    }
    this.draw();
  }

  get value() {
    return Number(this.input.value) || LOW;
  }

  set(people) {
    const next = Math.max(LOW, Math.min(HIGH, Math.round(people / STEP) * STEP));
    if (next === this.value) return;
    this.input.value = next;
    this.draw();
    this.onChange();
  }

  onKey(event) {
    if (event.key === "Home") this.set(LOW);
    else if (event.key === "End") this.set(HIGH);
    else if (event.key in KEYS) this.set(this.value + KEYS[event.key]);
    else return;
    event.preventDefault();
  }

  onPress(event) {
    event.preventDefault();
    this.ring.setPointerCapture(event.pointerId);
    this.ring.focus({ preventScroll: true, focusVisible: false });
    this.turnTo(event);
  }

  // The angle from the middle of the dial to the finger gives the number.
  turnTo({ clientX, clientY }) {
    const box = this.ring.getBoundingClientRect();
    const angle = Math.atan2(clientX - box.left - box.width / 2, box.top + box.height / 2 - clientY) * 180 / Math.PI;
    const share = Math.max(0, Math.min(1, (angle + TURN / 2) / TURN));
    this.set(LOW + (HIGH - LOW) * share);
  }

  draw() {
    const share = Math.max(0, Math.min(1, (this.value - LOW) / (HIGH - LOW)));
    this.fill.setAttribute("stroke-dasharray", `${100 * share} 200`);
    this.grip.setAttribute("transform", `rotate(${-TURN / 2 + TURN * share} 150 150)`);
    this.ticks.forEach((tick, n) => tick.classList.toggle("dial__tick--lit", n / (this.ticks.length - 1) <= share + 0.001));
    this.input.classList.toggle("dial__number--long", this.value > 999);
    this.ring.setAttribute("aria-valuenow", Math.max(LOW, Math.min(HIGH, this.value)));
    this.ring.setAttribute("aria-valuetext", `${this.value} people`);
  }
}
