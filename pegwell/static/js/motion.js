// Every animation that answers a press. When someone asks for less motion, changes are instant.
// Final positions are always set by CSS classes; these only add movement on the way there.

const prefersLess = window.matchMedia("(prefers-reduced-motion: reduce)");
const SPRING = "cubic-bezier(0.3, 1.5, 0.5, 1)";
const GLIDE = "cubic-bezier(0.22, 0.8, 0.2, 1)";
const REST = "translate(-4px, -5px)";

export function motionIsOff() {
  return prefersLess.matches || document.documentElement.dataset.motion === "less";
}

function play(element, frames, options) {
  if (motionIsOff()) return Promise.resolve();
  return element.animate(frames, { easing: "ease-out", fill: "backwards", ...options }).finished.catch(() => {});
}

// The item lifts off its peg and slides away.
export function animateLeaving(item, delay) {
  play(item, [
    { transform: REST, opacity: 1, visibility: "visible" },
    { transform: "translate(-4px, -20px) rotate(-5deg)", opacity: 1, visibility: "visible", offset: 0.3 },
    { transform: "translate(80px, 40px) rotate(16deg) scale(0.8)", opacity: 0, visibility: "visible" },
  ], { duration: 430, delay, easing: "cubic-bezier(0.4, 0, 0.7, 0.4)" });
}

// The paper tag swings in and settles.
export function animateTag(tag, delay) {
  play(tag, [
    { rotate: "16deg", scale: 0.5, opacity: 0 },
    { rotate: "-4deg", scale: 1.04, opacity: 1, offset: 0.65 },
    { rotate: "0deg", scale: 1, opacity: 1 },
  ], { duration: 420, delay });
}

// The item drops onto its peg and swings.
export function animateReturning(item, delay) {
  play(item, [
    { transform: "translate(-4px, -64px) rotate(-12deg)", opacity: 0 },
    { transform: `${REST} rotate(8deg)`, opacity: 1, offset: 0.5 },
    { transform: `${REST} rotate(-4deg)`, offset: 0.75 },
    { transform: REST },
  ], { duration: 560, delay });
}

// Someone else changed this item: its outline glows once. A second, yellow copy of the
// outline fades in and out on top, so only opacity is animated.
export function animateGlow(outline) {
  if (motionIsOff()) return;
  const glow = outline.cloneNode(true);
  glow.classList.add("peg__outline--glow");
  outline.after(glow);
  play(glow, [{ opacity: 0 }, { opacity: 1, offset: 0.3 }, { opacity: 0 }], { duration: 700 }).then(() => glow.remove());
}

// Move something from where it was to where it is now.
export function springFrom(element, before) {
  const now = element.getBoundingClientRect();
  play(element, [{ transform: `translateX(${before.left - now.left}px)` }, { transform: "none" }], { duration: 480, easing: SPRING });
}

export function glideFrom(element, beforeTop) {
  const distance = beforeTop - element.getBoundingClientRect().top;
  if (Math.abs(distance) < 1) return;
  play(element, [{ transform: `translateY(${distance}px)` }, { transform: "none" }], { duration: 360, easing: GLIDE });
}

export function slideIn(element) {
  play(element, [{ transform: "translateX(40px)", opacity: 0 }, { transform: "none", opacity: 1 }], { duration: 380, easing: GLIDE });
}

// Something that is about to be removed fades first. Wait for it, then remove it.
export function fadeAway(element) {
  return play(element, [{ opacity: 1 }, { opacity: 0, translate: "0 12px" }], { duration: 180, easing: GLIDE });
}

// The bar at the bottom of the screen comes up from below it.
export function riseUp(element) {
  play(element, [{ translate: "0 120%", opacity: 0 }, { translate: "0 0", opacity: 1 }], { duration: 420, easing: GLIDE });
}

// A copy of a row slides out while the rest of the list closes up behind it.
export function slideOut(row) {
  if (motionIsOff()) {
    row.remove();
    return;
  }
  const { offsetTop, offsetWidth } = row;
  Object.assign(row.style, { position: "absolute", top: `${offsetTop}px`, width: `${offsetWidth}px`, pointerEvents: "none" });
  row.inert = true;
  play(row, [{ transform: "none", opacity: 1 }, { transform: "translateX(40px)", opacity: 0 }], { duration: 240 }).then(() => row.remove());
}

// Bars grow from the bottom, one after the other.
export function growBars(bars) {
  bars.forEach((bar, n) => play(bar, [{ transform: "scaleY(0)" }, { transform: "none" }], { duration: 480, delay: 120 + n * 22, easing: SPRING }));
}

// A line chart draws itself from left to right.
export function drawLine(line) {
  play(line, [{ clipPath: "inset(-4px 100% -4px 0)" }, { clipPath: "inset(-4px 0 -4px 0)" }], { duration: 900 });
}

// Part of a ring fills from nothing.
export function drawArc(arc, delay) {
  const [length] = arc.getAttribute("stroke-dasharray").split(" ");
  play(arc, [{ strokeDasharray: "0 100" }, { strokeDasharray: `${length} 100` }], { duration: 520, delay, easing: GLIDE });
}

export function fillUp(bar) {
  play(bar, [{ transform: "scaleX(0)" }, { transform: "none" }], { duration: 600, delay: 160, easing: GLIDE });
}

// A finished row slides away, then the space it took closes up.
export function rowLeaves(row) {
  row.inert = true;
  const height = `${row.offsetHeight}px`;
  return play(row, [
    { transform: "none", opacity: 1, height },
    { transform: "translateX(70px)", opacity: 0, height, offset: 0.55 },
    { transform: "translateX(70px)", opacity: 0, height: "0px", paddingBlock: "0px" },
  ], { duration: 440, easing: "cubic-bezier(0.4, 0, 0.2, 1)" });
}

// Count a number up or down to its new value.
const counting = new WeakMap();
export function countTo(element, value, duration = 380) {
  const from = Number(element.textContent) || 0;
  window.cancelAnimationFrame(counting.get(element));
  if (motionIsOff() || from === value) {
    element.textContent = value;
    return;
  }
  const started = performance.now();
  function step(now) {
    const share = Math.min(1, Math.max(0, now - started) / duration);
    element.textContent = Math.round(from + (value - from) * (1 - (1 - share) ** 3));
    if (share < 1) counting.set(element, window.requestAnimationFrame(step));
  }
  counting.set(element, window.requestAnimationFrame(step));
}

// A copy of each item arcs into the dock's tray, then the count bumps.
export function flyToTray(items) {
  const count = document.querySelector("[data-tray-count]");
  if (motionIsOff() || !count) return Promise.resolve();
  const to = count.getBoundingClientRect();
  const gap = Math.min(55, 330 / Math.max(1, items.length));
  const flights = items.map((item, n) => {
    const from = item.getBoundingClientRect();
    const flyer = item.cloneNode(true);
    flyer.classList.add("flyer");
    Object.assign(flyer.style, { left: `${from.left}px`, top: `${from.top}px`, width: `${from.width}px`, height: `${from.height}px` });
    document.body.append(flyer);
    const x = to.left + to.width / 2 - from.left - from.width / 2;
    const y = to.top + to.height / 2 - from.top - from.height / 2;
    return play(flyer, [
      { transform: "none" },
      { transform: `translate(${x * 0.45}px, ${y * 0.7 - 60}px) scale(0.6) rotate(-8deg)`, offset: 0.55 },
      { transform: `translate(${x}px, ${y}px) scale(0.08)`, opacity: 0.4 },
    ], { duration: 560, delay: n * gap, easing: "cubic-bezier(0.4, 0.1, 0.3, 1)", fill: "both" }).then(() => flyer.remove());
  });
  return Promise.all(flights);
}

export function bump(element) {
  play(element, [{ transform: "scale(1)" }, { transform: "scale(1.5)" }, { transform: "scale(1)" }], { duration: 360 });
}
