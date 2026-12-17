// The quick tour. The server writes the card and its links. This script dims the page around the real
// control, keeps the light on it, and closes the tour in place. It never moves on by itself.

import { fadeAway } from "./motion.js";

const ONE_YEAR = 365 * 24 * 60 * 60;
const ROOM = 8;
// What each stop lights. Two parts share one light.
const LIGHTS = {
  days: "[data-ruler], [data-shelf]:not([hidden])",
  dial: "[data-dial]",
  tray: "[data-tab=tray]",
  "sign-in": "[data-tab=sign-in]",
  work: "[data-work-list]",
};

function remember() {
  const secure = window.location.protocol.endsWith("s:") ? "; Secure" : "";
  document.cookie = `tour=seen; Path=/; Max-Age=${ONE_YEAR}; SameSite=Lax${secure}`;
}

export function setUpTour() {
  const card = document.querySelector("[data-tour], [data-tour-offer]");
  if (!card) return;
  const light = card.dataset.tour ? shine(card) : null;

  async function leave() {
    remember();
    const hadFocus = card.contains(document.activeElement);
    const url = new URL(window.location);
    url.searchParams.delete("tour");
    window.history.replaceState(window.history.state, "", url);
    light?.remove();
    await fadeAway(card);
    card.remove();
    if (hadFocus) document.getElementById("main").focus({ preventScroll: true });
  }

  card.querySelector("[data-tour-leave]").addEventListener("submit", (event) => {
    event.preventDefault();
    leave();
  });
  if (!light) return;
  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape" && !event.defaultPrevented && card.isConnected && !document.querySelector("dialog[open]")) leave();
  });
  card.focus({ preventScroll: true });
}

// The light is a clear window with a very wide shadow. Presses pass through it, so everything still works.
function shine(card) {
  const light = document.createElement("div");
  light.className = "tour__light";
  light.setAttribute("aria-hidden", "true");
  document.body.append(light);
  const parts = () => [...document.querySelectorAll(LIGHTS[card.dataset.tour])].filter((part) => part.checkVisibility()).slice(0, 2);
  const inDock = () => Boolean(parts()[0]?.closest(".dock"));

  let last = "";
  function place() {
    if (!light.isConnected) return;
    const boxes = parts().map((part) => part.getBoundingClientRect());
    if (boxes.length) {
      const [left, top] = [Math.min(...boxes.map((b) => b.left)) - ROOM, Math.min(...boxes.map((b) => b.top)) - ROOM];
      const [right, bottom] = [Math.max(...boxes.map((b) => b.right)) + ROOM, Math.max(...boxes.map((b) => b.bottom)) + ROOM];
      const now = [left, top, right - left, bottom - top].map(Math.round).join(" ");
      if (now !== last) {
        last = now;
        light.style.translate = `${left}px ${top}px`;
        light.style.width = `${right - left}px`;
        light.style.height = `${bottom - top}px`;
      }
    }
    window.requestAnimationFrame(place);
  }

  const first = parts()[0];
  if (first && !inDock()) {
    // Bring the control to the middle of the free space: under the dock, and above a card that fills the width.
    const box = first.getBoundingClientRect();
    const dock = document.querySelector(".dock").getBoundingClientRect();
    const top = (dock.top < window.innerHeight / 2 ? dock.bottom : 0) + 2 * ROOM;
    const bottom = (card.offsetWidth > window.innerWidth / 2 ? card.getBoundingClientRect().top : window.innerHeight) - 2 * ROOM;
    const aim = top + Math.max(0, (bottom - top - box.height) / 2);
    if (box.bottom > bottom) window.scrollTo({ top: window.scrollY + box.top - aim, behavior: "instant" });
  }
  place();
  return light;
}
