// Search and help over any page: Control+K, Command+K, or the search button in the dock.
// The server builds every result, so this script only shows them and moves between them.

import { makeAsker } from "./fresh.js";

export function setUpSearch() {
  const box = document.querySelector("[data-seek]");
  const opener = document.querySelector("[data-seek-open]");
  const input = box.querySelector("[data-seek-input]");
  const results = box.querySelector("[data-seek-results]");
  const status = box.querySelector("[data-seek-status]");
  let openedFrom = null;
  let shown = null;

  const rows = () => [...results.querySelectorAll("a, button")];

  const ask = makeAsker((page, address) => {
    shown = address;
    results.replaceChildren(...page.body.childNodes);
    results.scrollTop = 0;
    const { foundCount } = results.querySelector("[data-found-count]").dataset;
    status.textContent = input.value.trim() ? `${Number(foundCount) || "No"} ${foundCount === "1" ? "result" : "results"}.` : "";
  }, () => { status.textContent = "The shed did not answer. Press Enter to try again."; });

  const addressNow = () => `/api/ask?${new URLSearchParams({ q: input.value })}`;
  const update = () => ask(addressNow());

  function open() {
    if (box.open || document.querySelector("dialog[open]")) return;
    openedFrom = document.activeElement;
    for (const menu of document.querySelectorAll("[data-drop][open]")) menu.open = false;
    box.showModal();
    input.select();
    update();
  }

  function close() {
    box.close();
    (openedFrom && openedFrom !== document.body ? openedFrom : opener).focus();
  }

  function fill(question) {
    input.value = question;
    input.focus();
    update();
  }

  opener.addEventListener("click", (event) => {
    if (event.metaKey || event.ctrlKey || event.shiftKey) return;
    event.preventDefault();
    open();
  });
  document.addEventListener("keydown", (event) => {
    if (event.key.toLowerCase() !== "k" || !(event.ctrlKey || event.metaKey) || event.altKey || event.shiftKey) return;
    event.preventDefault();
    if (box.open) close();
    else open();
  });

  input.addEventListener("input", update);
  // Enter opens the first result once the list matches what was typed. Otherwise the help page answers.
  box.querySelector("form").addEventListener("submit", (event) => {
    if (shown !== addressNow() || !rows().length) return;
    event.preventDefault();
    rows()[0].click();
  });

  box.addEventListener("keydown", (event) => {
    if (event.key === "Escape") {
      event.preventDefault();
      close();
      return;
    }
    if (event.key !== "ArrowDown" && event.key !== "ArrowUp") return;
    event.preventDefault();
    const stops = [input, ...rows()];
    const next = stops.indexOf(document.activeElement) + (event.key === "ArrowDown" ? 1 : -1);
    stops[(next + stops.length) % stops.length].focus();
  });

  box.addEventListener("click", (event) => {
    // A press on the dark area around the box, or on Close.
    if (event.target === box || event.target.closest("[data-seek-close]")) close();
    const row = event.target.closest("[data-asks], [data-press], a");
    if (!row || event.metaKey || event.ctrlKey || event.shiftKey) return;
    if (row.dataset.asks) {
      event.preventDefault();
      fill(row.dataset.asks);
    } else if (row.dataset.press) {
      event.preventDefault();
      close();
      // Press the real button or switch, so the choice is made and kept in one place.
      document.querySelector(row.dataset.press === "dark" ? "[data-dark]" : `#${row.dataset.press}`).click();
    } else box.close(); // A link to a part of this same page would otherwise stay hidden behind the box.
  });
  box.addEventListener("cancel", (event) => { event.preventDefault(); close(); });
}
