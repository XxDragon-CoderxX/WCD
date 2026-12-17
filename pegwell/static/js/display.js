// The display switches in the menu. Each one changes the page at once and is kept in a cookie,
// so the server draws the next page the same way. Dark mode spreads out from its switch.

import { announce } from "./announce.js";
import { motionIsOff } from "./motion.js";

const ONE_YEAR = 365 * 24 * 60 * 60;
const TURN_MS = 620;
const root = document.documentElement;
const form = document.querySelector("[data-display]");
let latest = null;

// Each switch, the attribute it sets on <html>, and the value the CSS looks for.
const CHOICES = {
  dark: ["theme", "dark"],
  large: ["text", "large"],
  still: ["motion", "less"],
};

function show() {
  for (const [name, [attribute, value]] of Object.entries(CHOICES)) {
    if (form.elements.namedItem(name)[0].checked) root.dataset[attribute] = value;
    else delete root.dataset[attribute];
  }
  const sceneColor = getComputedStyle(root).getPropertyValue("--scene-end").trim();
  document.querySelector("meta[name=theme-color]").content = sceneColor;
}

function save() {
  const chosen = Object.keys(CHOICES).filter((name) => form.elements.namedItem(name)[0].checked);
  const secure = window.location.protocol.endsWith("s:") ? "; Secure" : "";
  document.cookie = `look=${chosen.join(".")}; Path=/; Max-Age=${ONE_YEAR}; SameSite=Lax${secure}`;
}

// Turning dark: the new page grows from the switch. Turning light: the dark page shrinks back into it.
function turn(box, isDark) {
  root.dataset.turning = isDark ? "dark" : "light";
  const change = document.startViewTransition(show);
  document.dispatchEvent(new CustomEvent("movement", { detail: change }));
  const { left, top, width, height } = box.getBoundingClientRect();
  const [x, y] = [left + width / 2, top + height / 2];
  const far = Math.hypot(Math.max(x, window.innerWidth - x), Math.max(y, window.innerHeight - y));
  const circles = [`circle(0px at ${x}px ${y}px)`, `circle(${far}px at ${x}px ${y}px)`];
  change.ready.then(() => root.animate({ clipPath: isDark ? circles : circles.reverse() }, {
    duration: TURN_MS,
    easing: "cubic-bezier(0.5, 0, 0.2, 1)",
    fill: "both",
    pseudoElement: `::view-transition-${isDark ? "new" : "old"}(root)`,
  }), () => {});
  // A quick second press starts another turn, which then owns the attribute.
  latest = change;
  const done = () => { if (latest === change) delete root.dataset.turning; };
  change.finished.then(done, done);
}

export function setUpDisplay() {
  form.addEventListener("change", ({ target }) => {
    save();
    if (target.name === "dark" && !motionIsOff() && document.startViewTransition) turn(target, target.checked);
    else show();
    announce(`${target.labels[0].textContent.trim()} ${target.checked ? "on" : "off"}.`);
  });
  // A page brought back by the Back button may be older than the last choice.
  window.addEventListener("pageshow", (event) => {
    if (!event.persisted) return;
    const saved = document.cookie.match(/(?:^|; )look=([^;]*)/)?.[1].split(".") ?? [];
    for (const name of Object.keys(CHOICES)) form.elements.namedItem(name)[0].checked = saved.includes(name);
    show();
  });
}
