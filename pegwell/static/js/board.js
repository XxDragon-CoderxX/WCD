// Runs the board on the home page and on /board: day strip, pegs, search and live updates.

import { listen } from "./live.js";
import { Pegs } from "./pegs.js";
import { Ruler } from "./ruler.js";

const SEARCH_WAIT_MS = 200;

const pegs = new Pegs(document);
const filters = document.querySelector("[data-filters]");
const ruler = new Ruler(document.querySelector("[data-ruler]"), onDay);
let board = null;

// ---------- The board's data ----------

async function loadBoard(items = []) {
  const query = items.length ? `?items=${items.join(",")}` : "";
  const response = await fetch(`/api/board${query}`);
  if (!response.ok) throw new Error("The board did not load.");
  return response.json();
}

function statesFor(index) {
  return pegs.ids.filter((id) => board.pegs[id]).map((id) => [id, board.pegs[id][index]]);
}

function showDay(index, options) {
  const states = statesFor(index);
  const free = states.filter(([, state]) => state.free > 0).length;
  pegs.show(states, options);
  ruler.describe(board.days[index].name, `${free} of ${states.length} items free.`);
}

function onDay(index) {
  if (!board) return;
  showDay(index);
  const { date, name } = board.days[index];
  setAddress({ day: date, offset: null });
  updateLinks(date);
  const field = document.querySelector("[data-day-field]");
  if (field) field.value = date;
  const caption = document.querySelector("[data-table-day]");
  if (caption) caption.textContent = name;
  // "Free on my dates" means the day on the ruler when no dates are typed.
  if (filters?.elements.free.checked && !filters.elements.from.value) search();
}

async function onLiveChange(items) {
  const fresh = await loadBoard(items).catch(() => null);
  if (!fresh || !board) return;
  board = { ...board, version: fresh.version, pegs: { ...board.pegs, ...fresh.pegs } };
  showDay(ruler.index, { glow: true });
  document.dispatchEvent(new Event("livechange"));
  if (filters) search();
}

// ---------- The page address ----------

function setAddress(changes) {
  const url = new URL(window.location.href);
  for (const [name, value] of Object.entries(changes)) {
    if (value) url.searchParams.set(name, value);
    else url.searchParams.delete(name);
  }
  window.history.replaceState(null, "", url);
}

// ---------- Search and filters ----------

let searchTimer;
let searchNumber = 0;

async function search() {
  const { elements } = filters;
  if (elements.from.value && elements.to.value < elements.from.value) elements.to.value = elements.from.value;
  const values = {
    q: elements.q.value.trim(), shelf: elements.shelf.value, from: elements.from.value,
    to: elements.to.value, free: elements.free.checked ? "1" : "", now: elements.now?.value ?? "",
  };
  setAddress(values);
  updateLinks(board?.days[ruler.index].date ?? elements.day.value);
  const number = ++searchNumber;
  const query = new URLSearchParams({ ...values, day: elements.day.value });
  const response = await fetch(`/api/search?${query}`).catch(() => null);
  // A slower, older answer must not replace a newer one.
  if (!response?.ok || number !== searchNumber) return;
  showFound(await response.json(), values.q);
}

function showFound({ items, message }, query) {
  const found = new Set(items);
  for (const element of document.querySelectorAll("[data-item]")) element.hidden = !found.has(Number(element.dataset.item));
  for (const row of document.querySelectorAll("[data-row]")) row.hidden = !found.has(Number(row.dataset.row));
  for (const shelf of document.querySelectorAll("[data-shelf]")) shelf.hidden = !shelf.querySelector("[data-item]:not([hidden])");
  document.querySelector("[data-result-count]").textContent = message;
  const nothing = document.querySelector("[data-nothing]");
  nothing.hidden = items.length > 0;
  nothing.querySelector("[data-nothing-text]").textContent = query
    ? `No items match “${query}.” Ask the steward to add one, or try another word.`
    : "Nothing is free on those dates. Choose other dates or another shelf.";
  nothing.querySelector("[data-wish]").hidden = !query;
  nothing.querySelector("[data-wish-text]").value = query;
  showView(currentView(), items.length > 0);
}

// Keep each peg's address in step. Typed dates count while the day on the strip is inside them.
function updateLinks(day) {
  const from = filters?.elements.from.value;
  const to = filters?.elements.to.value || from;
  const dates = from && from <= day && day <= to ? { from, to } : { from: day, to: day };
  for (const link of document.querySelectorAll("[data-slug][href]")) {
    link.href = `/items/${link.dataset.slug}?${new URLSearchParams({ day, ...dates })}`;
  }
}

// ---------- Board or list ----------

function currentView() {
  return document.querySelector("[data-view][aria-current]").dataset.view;
}

function showView(view, hasItems = true) {
  for (const choice of document.querySelectorAll("[data-view]")) {
    if (choice.dataset.view === view) choice.setAttribute("aria-current", "true");
    else choice.removeAttribute("aria-current");
  }
  for (const part of document.querySelectorAll("[data-view-panel]")) {
    part.hidden = part.dataset.viewPanel !== view || !hasItems;
  }
}

// On a phone only the search box shows until Filters is pressed. CSS ignores this on wide screens.
function setUpFiltersButton() {
  const button = filters.querySelector("[data-filters-toggle]");
  const isInUse = ["shelf", "from"].some((name) => filters.elements[name].value) || filters.elements.free.checked;
  const setOpen = (isOpen) => {
    filters.classList.toggle("filters--closed", !isOpen);
    button.setAttribute("aria-expanded", isOpen);
  };
  button.hidden = false;
  setOpen(isInUse);
  button.addEventListener("click", () => setOpen(filters.classList.contains("filters--closed")));
}

function setUpBoardPage() {
  filters.querySelector("[data-filter-button]").hidden = true;
  setUpFiltersButton();
  filters.addEventListener("submit", (event) => { event.preventDefault(); search(); });
  filters.addEventListener("input", () => {
    window.clearTimeout(searchTimer);
    searchTimer = window.setTimeout(search, SEARCH_WAIT_MS);
  });
  document.querySelector("[data-view-switch]").addEventListener("click", (event) => {
    const choice = event.target.closest("[data-view]");
    if (!choice) return;
    event.preventDefault();
    showView(choice.dataset.view, document.querySelector("[data-nothing]").hidden);
    setAddress({ view: choice.dataset.view === "list" ? "list" : null });
  });
}

// ---------- Start ----------

async function start() {
  if (filters) setUpBoardPage();
  const shownAtFirst = ruler.index;
  board = await loadBoard().catch(() => null);
  if (!board) return;
  pegs.remember(statesFor(shownAtFirst));
  if (ruler.index !== shownAtFirst) onDay(ruler.index);
  document.documentElement.dataset.boardReady = "yes";
  listen(onLiveChange);
}

start();
