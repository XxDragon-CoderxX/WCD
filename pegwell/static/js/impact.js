// The count of shared loans runs up from zero once, the first time it can be seen.

import { countTo, motionIsOff } from "./motion.js";

export function setUpImpact() {
  const number = document.querySelector("[data-impact-number]");
  if (!number || motionIsOff()) return;
  const watcher = new IntersectionObserver(([entry]) => {
    if (!entry.isIntersecting) return;
    watcher.disconnect();
    const value = Number(number.textContent);
    number.textContent = 0;
    countTo(number, value, 900);
  }, { threshold: 0.6 });
  watcher.observe(number);
}
