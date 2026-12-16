// The one live region. Screen readers hear what is put here; `visible` also shows it.

let clearTimer;

export function announce(text, { visible = false } = {}) {
  const region = document.getElementById("live");
  region.classList.toggle("toast--quiet", !visible);
  // Emptying it first makes the same message heard twice if it happens twice.
  region.textContent = "";
  window.setTimeout(() => { region.textContent = text; }, 50);
  window.clearTimeout(clearTimer);
  clearTimer = window.setTimeout(() => { region.textContent = ""; }, 5000);
}
