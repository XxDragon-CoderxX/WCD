// Loaded on every page: the dock menu, search, the chat, the tour, display switches, steppers, double-tap protection, passwords, messages and the light on the glass.

import { announce } from "./announce.js";
import { setUpChat } from "./chat.js";
import { setUpDisplay } from "./display.js";
import { motionIsOff } from "./motion.js";
import { setUpSearch } from "./search.js";
import { setUpTour } from "./tour.js";

// A drop-down menu closes with Escape or a press outside it.
function setUpMenus() {
  const menus = [...document.querySelectorAll("[data-drop]")];
  document.addEventListener("click", (event) => {
    for (const menu of menus) {
      if (!menu.contains(event.target)) menu.open = false;
    }
  });
  for (const menu of menus) {
    menu.addEventListener("keydown", (event) => {
      if (event.key !== "Escape" || !menu.open) return;
      menu.open = false;
      menu.querySelector("summary").focus();
    });
  }
}

// Plus and minus buttons beside a number. Hidden until this script is running.
export function setUpSteppers(root = document) {
  for (const stepper of root.querySelectorAll("[data-stepper]")) {
    const input = stepper.querySelector("input");
    for (const button of stepper.querySelectorAll("[data-step]")) {
      button.hidden = false;
      button.addEventListener("click", () => {
        const next = Number(input.value || 0) + Number(button.dataset.step);
        const lowest = Math.max(1, Number(input.min), Math.abs(Number(button.dataset.step)) > 1 ? 10 : 1);
        input.value = Math.min(Math.max(next, lowest), Number(input.max));
        input.dispatchEvent(new Event("input", { bubbles: true }));
        announce(input.value);
      });
    }
  }
}

// Ignore a second press while the first is still being sent. The server also checks.
function setUpOnce() {
  document.addEventListener("submit", (event) => {
    const form = event.target;
    if (!form.matches("[data-once]")) return;
    if (form.dataset.sent) {
      event.preventDefault();
      return;
    }
    form.dataset.sent = "yes";
    event.submitter?.setAttribute("aria-busy", "true");
  });
  // Coming back with the Back button should leave the form usable.
  window.addEventListener("pageshow", () => {
    for (const form of document.querySelectorAll("[data-sent]")) {
      delete form.dataset.sent;
      form.querySelector("[aria-busy]")?.removeAttribute("aria-busy");
    }
  });
}

// On a phone the desk menu scrolls sideways, so bring the current page into view.
function showCurrentTab() {
  const link = document.querySelector(".sub-menu__link[aria-current]");
  if (link) link.closest(".sub-menu").scrollLeft = link.offsetLeft - 60;
}

// Show or hide what was typed in a password box.
function setUpPasswords() {
  for (const button of document.querySelectorAll("[data-show-password]")) {
    const input = button.parentElement.querySelector("input");
    button.hidden = false;
    button.addEventListener("click", () => {
      const isShown = input.type === "password";
      input.type = isShown ? "text" : "password";
      button.setAttribute("aria-pressed", isShown);
    });
  }
}

// The new group's name is only needed when no group is picked from the list.
function setUpGroups() {
  const form = document.querySelector("[data-sign-up]");
  if (!form) return;
  const show = () => { form.querySelector("[data-new-group]").hidden = form.elements.group.value !== ""; };
  form.elements.group.addEventListener("change", show);
  show();
}

export function setUpPrint(root = document) {
  for (const button of root.querySelectorAll("[data-print]")) {
    button.hidden = false;
    button.addEventListener("click", () => window.print());
  }
}

// A faint light on the glass follows the pointer. It is only a change of position, never a loop.
function setUpLight() {
  let waiting = false;
  document.addEventListener("pointermove", (event) => {
    if (waiting || motionIsOff() || event.pointerType === "touch") return;
    waiting = true;
    window.requestAnimationFrame(() => {
      waiting = false;
      for (const pane of document.querySelectorAll(".glass")) {
        const box = pane.getBoundingClientRect();
        if (box.bottom < 0 || box.top > window.innerHeight) continue;
        pane.style.setProperty("--light-x", `${event.clientX - box.left}px`);
        pane.style.setProperty("--light-y", `${event.clientY - box.top}px`);
      }
    });
  });
}

// Read out the message shown at the top of the page, and move to an error summary.
function greet() {
  const messages = [...document.querySelectorAll("[data-message]")].map((m) => m.textContent.trim());
  if (messages.length) announce(messages.join(" "));
  document.querySelector("[data-summary]")?.focus();
}

setUpMenus();
showCurrentTab();
setUpSteppers();
setUpOnce();
setUpPasswords();
setUpGroups();
setUpPrint();
setUpLight();
setUpDisplay();
setUpSearch();
setUpChat();
setUpTour();
greet();
