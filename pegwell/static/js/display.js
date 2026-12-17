// Dark mode (the button in the dock), larger text and less motion (the switches in the footer).
// Each one changes the page at once and is kept in a cookie, so the server draws the next page the
// same way. Dark mode spreads out from its button.

import { announce } from "./announce.js";
import { motionIsOff } from "./motion.js";

const ONE_YEAR = 365 * 24 * 60 * 60;
const TURN_MS = 620;
const root = document.documentElement;
const form = document.querySelector("[data-display]");
const darkButton = document.querySelector("[data-dark]");
let latest = null;

// Each choice, the attribute it sets on <html>, and the value the CSS looks for.
const CHOICES = {
  dark: ["theme", "dark"],
  large: ["text", "large"],
  still: ["motion", "less"],
};

const isOn = (name) => root.dataset[CHOICES[name][0]] === CHOICES[name][1];

function set(name, on) {
  const [attribute, value] = CHOICES[name];
  if (on) root.dataset[attribute] = value;
  else delete root.dataset[attribute];
  if (name === "dark") {
    darkButton.setAttribute("aria-pressed", on);
    const sceneColor = getComputedStyle(root).getPropertyValue("--scene-end").trim();
    document.querySelector("meta[name=theme-color]").content = sceneColor;
  } else {
    form.elements.namedItem(name)[0].checked = on;
  }
}

function save() {
  const chosen = Object.keys(CHOICES).filter(isOn);
  const secure = window.location.protocol.endsWith("s:") ? "; Secure" : "";
  document.cookie = `look=${chosen.join(".")}; Path=/; Max-Age=${ONE_YEAR}; SameSite=Lax${secure}`;
}

// Turning dark: the new page grows from the button. Turning light: the dark page shrinks back into it.
function turn(isDark) {
  root.dataset.turning = isDark ? "dark" : "light";
  const change = document.startViewTransition(() => set("dark", isDark));
  document.dispatchEvent(new CustomEvent("movement", { detail: change }));
  const { left, top, width, height } = darkButton.getBoundingClientRect();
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
  return change.updateCallbackDone;
}

export function setUpDisplay() {
  darkButton.addEventListener("click", async (event) => {
    event.preventDefault();
    const isDark = !isOn("dark");
    if (!motionIsOff() && document.startViewTransition) await turn(isDark);
    else set("dark", isDark);
    save();
    announce(`Dark mode ${isDark ? "on" : "off"}.`);
  });
  form.addEventListener("change", ({ target }) => {
    set(target.name, target.checked);
    save();
    announce(`${target.labels[0].textContent.trim()} ${target.checked ? "on" : "off"}.`);
  });
  // A page brought back by the Back button may be older than the last choice.
  window.addEventListener("pageshow", (event) => {
    if (!event.persisted) return;
    const saved = document.cookie.match(/(?:^|; )look=([^;]*)/)?.[1].split(".") ?? [];
    for (const name of Object.keys(CHOICES)) set(name, saved.includes(name));
  });
}
