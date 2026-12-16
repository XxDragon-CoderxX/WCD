// Every animation on the site. When someone asks for less motion, changes are instant.
// Final positions are always set by CSS classes; these only add movement on the way there.

const prefersLess = window.matchMedia("(prefers-reduced-motion: reduce)");

export function motionIsOff() {
  return prefersLess.matches || document.documentElement.dataset.motion === "less";
}

function play(element, frames, options) {
  if (!motionIsOff()) {
    element.animate(frames, { easing: "ease-out", ...options });
  }
}

// The item lifts 8 px off its peg and slides away.
export function animateLeaving(item, delay, duration) {
  play(item, [
    { transform: "translate(-3px, -4px)", opacity: 1, visibility: "visible" },
    { transform: "translate(-3px, -12px)", opacity: 1, visibility: "visible", offset: 0.35 },
    { transform: "translate(40px, -12px)", opacity: 0, visibility: "visible" },
  ], { duration, delay, fill: "backwards" });
}

// The tag swings in from 8 degrees and settles at -3.
export function animateTag(tag, delay, duration) {
  play(tag, [
    { rotate: "11deg", opacity: 0 },
    { rotate: "-4deg", opacity: 1, offset: 0.7 },
    { rotate: "0deg", opacity: 1 },
  ], { duration, delay, fill: "backwards" });
}

// The item drops onto its peg with one small swing.
export function animateReturning(item, delay, duration) {
  play(item, [
    { transform: "translate(-3px, -34px)", opacity: 0 },
    { transform: "translate(-3px, -4px) rotate(5deg)", opacity: 1, offset: 0.55 },
    { transform: "translate(-3px, -4px) rotate(-3deg)", offset: 0.8 },
    { transform: "translate(-3px, -4px)" },
  ], { duration, delay, fill: "backwards" });
}

// Someone else changed this item: its outline glows once. A second, yellow copy of the
// outline fades in and out on top, so only opacity is animated.
export function animateGlow(outline) {
  if (motionIsOff()) return;
  const glow = outline.cloneNode(true);
  glow.classList.add("peg__outline--glow");
  outline.after(glow);
  const fade = glow.animate([{ opacity: 0 }, { opacity: 1, offset: 0.3 }, { opacity: 0 }], { duration: 600 });
  fade.onfinish = () => glow.remove();
}

// A copy of the chosen item flies from its peg to the tray.
export function animateToTray(item, tray) {
  if (motionIsOff() || !item || !tray) return;
  const from = item.getBoundingClientRect();
  const to = tray.getBoundingClientRect();
  const flyer = item.cloneNode(true);
  flyer.classList.add("peg__item--flying");
  flyer.style.left = `${from.left}px`;
  flyer.style.top = `${from.top}px`;
  document.body.append(flyer);
  const flight = flyer.animate([
    { transform: "translate(0, 0) scale(1)", opacity: 1 },
    { transform: `translate(${to.left - from.left}px, ${to.top - from.top - 30}px) scale(0.35)`, opacity: 0.6 },
  ], { duration: 450, easing: "ease-in-out" });
  flight.onfinish = () => flyer.remove();
}
