// The next 60 days on the item page. One tap chooses a day, a later tap stretches the loan to that
// day, and the next tap starts over. Each day is also a plain link, for pages without scripts.

const KEYS = { ArrowLeft: -1, ArrowRight: 1, ArrowUp: -7, ArrowDown: 7, Home: -60, End: 60 };

export class Calendar {
  // `part` holds the calendar, and stays when its contents are replaced. `onChoose` gets the first
  // and last day, and the day that was pressed.
  constructor(part, onChoose) {
    this.part = part;
    this.onChoose = onChoose;
    this.start = null;
    part.addEventListener("click", (event) => this.onClick(event));
    part.addEventListener("keydown", (event) => this.onKey(event));
    this.refresh();
  }

  get days() { return [...this.part.querySelectorAll("[data-day]")]; }

  // Only one day is a Tab stop: the first chosen one. The arrow keys reach the others.
  refresh() {
    const { days } = this;
    const stop = days.find((day) => day.hasAttribute("aria-current")) ?? days[0];
    for (const day of days) day.tabIndex = day === stop ? 0 : -1;
  }

  // The dates were changed somewhere else, so the next tap chooses a first day again.
  forget() { this.start = null; }

  focus(date) {
    const day = this.part.querySelector(`[data-day="${date}"]`);
    if (!day) return;
    this.moveTo(day);
  }

  moveTo(day) {
    for (const other of this.days) other.tabIndex = other === day ? 0 : -1;
    day.focus({ preventScroll: true });
    // Respects scroll-padding, so the bar at the bottom never covers the day.
    day.scrollIntoView({ block: "nearest" });
  }

  onClick(event) {
    const day = event.target.closest("[data-day]");
    if (!day || event.metaKey || event.ctrlKey || event.shiftKey) return;
    event.preventDefault();
    const { day: date } = day.dataset;
    const stretches = this.start && date > this.start;
    const first = stretches ? this.start : date;
    this.start = stretches ? null : date;
    this.onChoose(first, date);
  }

  onKey(event) {
    const { days } = this;
    const now = days.indexOf(event.target.closest("[data-day]"));
    if (now < 0 || !(event.key in KEYS) || event.metaKey || event.ctrlKey || event.altKey) return;
    event.preventDefault();
    this.moveTo(days[Math.min(Math.max(now + KEYS[event.key], 0), days.length - 1)]);
  }
}
