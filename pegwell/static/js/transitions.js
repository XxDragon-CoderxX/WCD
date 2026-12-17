// Page changes. A plain script in the head, because `pagereveal` fires before the first paint.
// The browser does the moving (see css/transitions.css). This file answers three questions:
// which way to move, which item or card travels, and where the dock's highlight came from.

(() => {
  const ORDER = ["", "board", "items", "plan", "tray", "sign-in", "loans", "desk", "account"];
  const SPRING = "cubic-bezier(0.3, 1.5, 0.5, 1)";
  const root = document.documentElement;

  const place = (url) => Math.max(0, ORDER.indexOf(new URL(url).pathname.split("/")[1]));
  const itemIn = (url) => new URL(url).pathname.match(/^\/items\/([\w-]+)$/)?.[1];
  const isStill = () => root.dataset.motion === "less"
    || window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  // Forward moves left (1), back moves right (-1).
  function directionOf({ from, entry, navigationType }) {
    if (navigationType === "traverse") return entry.index < from.index ? -1 : 1;
    return place(entry.url) < place(from.url) ? -1 : 1;
  }

  function isOnScreen(element) {
    const box = element.getBoundingClientRect();
    return box.width > 0 && box.bottom > 0 && box.top < window.innerHeight;
  }

  // Each name may be on one element only, and only while the page changes.
  function nameForNow(element, name, finished) {
    if (!element || !isOnScreen(element)) return;
    element.style.viewTransitionName = name;
    const clear = () => { element.style.viewTransitionName = ""; };
    finished.then(clear, clear);
  }

  // The item that links two pages: from its peg to its page, or back to its peg.
  function travellingItem(here, there) {
    if (itemIn(here)) return document.querySelector("[data-hero]");
    const slug = itemIn(there);
    return slug && document.querySelector(`.peg__link[data-slug="${slug}"] .peg__spot`);
  }

  function travellingCard() {
    const id = window.sessionStorage.getItem("moving-card");
    return id && document.getElementById(id);
  }

  // A quick second press cancels the movement. That is fine, so the browser need not report it.
  function letItStop(viewTransition) {
    for (const part of [viewTransition.ready, viewTransition.finished, viewTransition.updateCallbackDone]) part.catch(() => {});
  }

  // While a page changes, the browser ignores clicks on every element that has a name, such as the
  // dock. A press ends the movement at once, and its click goes to whatever is under the finger.
  function letPressesThrough(viewTransition) {
    let isMoving = true;
    const stop = () => { isMoving = false; };
    viewTransition.finished.then(stop, stop);
    const onPress = () => {
      if (!isMoving) return;
      viewTransition.skipTransition();
      document.addEventListener("click", (event) => {
        if (event.target !== root) return;
        event.stopPropagation(); // Otherwise an open menu would see a press outside it, and close.
        document.elementFromPoint(event.clientX, event.clientY)?.closest("a, button, summary, input, select, label")?.click();
      }, { once: true, capture: true });
    };
    document.addEventListener("pointerdown", onPress, { once: true, capture: true });
  }

  function springDock() {
    const link = document.querySelector(".dock__link[aria-current]");
    const last = window.sessionStorage.getItem("dock-tab");
    window.sessionStorage.setItem("dock-tab", link?.dataset.tab ?? "");
    const before = last && document.querySelector(`.dock__link[data-tab="${last}"]`);
    if (!link || !before || before === link || isStill()) return;
    const [from, to] = [before.getBoundingClientRect(), link.getBoundingClientRect()];
    link.querySelector(".dock__pill").animate([
      { transformOrigin: "0 0", transform: `translateX(${from.left - to.left}px) scaleX(${from.width / to.width})` },
      { transformOrigin: "0 0", transform: "none" },
    ], { duration: 480, easing: SPRING });
  }

  // Dark mode moves the same way. See display.js.
  document.addEventListener("movement", ({ detail }) => {
    letItStop(detail);
    letPressesThrough(detail);
  });

  window.addEventListener("pageswap", ({ viewTransition, activation }) => {
    if (!viewTransition || !activation) return;
    letItStop(viewTransition);
    if (isStill()) {
      viewTransition.skipTransition();
      return;
    }
    nameForNow(travellingItem(window.location.href, activation.entry.url), "hero", viewTransition.finished);
    nameForNow(travellingCard(), "card", viewTransition.finished);
  });

  window.addEventListener("pagereveal", ({ viewTransition }) => {
    springDock();
    const card = travellingCard();
    window.sessionStorage.removeItem("moving-card");
    if (!viewTransition) return;
    letItStop(viewTransition);
    if (isStill()) {
      viewTransition.skipTransition();
      return;
    }
    letPressesThrough(viewTransition);
    const activation = window.navigation?.activation;
    if (!activation?.from?.url) return;
    root.style.setProperty("--direction", directionOf(activation));
    nameForNow(travellingItem(window.location.href, activation.from.url), "hero", viewTransition.finished);
    nameForNow(card, "card", viewTransition.finished);
  });
})();
