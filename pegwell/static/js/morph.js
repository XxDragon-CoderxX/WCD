// Brings a part of the page up to date from a fresh copy of it, changing only what is different.
// Whatever the person is using stays as it is: open forms, typed text and the place of the focus.

import { countTo, glideFrom, slideIn } from "./motion.js";

const isBusy = (element) => element.contains(document.activeElement) && document.activeElement.matches("input, textarea, select");

export function morph(now, fresh) {
  if (now.matches("[data-keep-form]") || now.isEqualNode(fresh)) return;
  if (now.matches("form, details[open]") && isBusy(now)) return;
  if (now.matches("[data-number]")) {
    countTo(now, Number(fresh.textContent));
    return;
  }
  copyAttributes(now, fresh);
  if (now.matches("[data-rows]")) changeRows(now, fresh);
  else if (isSameShape(now, fresh)) [...now.childNodes].forEach((node, n) => morphNode(node, fresh.childNodes[n]));
  else now.replaceChildren(...fresh.cloneNode(true).childNodes);
}

function morphNode(node, fresh) {
  if (node.nodeType === Node.ELEMENT_NODE) morph(node, fresh);
  else if (node.textContent !== fresh.textContent) node.textContent = fresh.textContent;
}

function isSameShape(now, fresh) {
  const [a, b] = [now.childNodes, fresh.childNodes];
  return a.length === b.length && [...a].every((node, n) => node.nodeName === b[n].nodeName);
}

// Scripts choose what is open, shown or marked as current, so a fresh copy must not change it.
const OURS = new Set(["open", "hidden", "data-sent", "aria-busy", "style", "data-tabbed"]);

function copyAttributes(now, fresh) {
  for (const { name } of [...now.attributes]) {
    if (!OURS.has(name) && !fresh.hasAttribute(name)) now.removeAttribute(name);
  }
  for (const { name, value } of fresh.attributes) {
    if (!OURS.has(name) && now.getAttribute(name) !== value) now.setAttribute(name, value);
  }
}

// Rows are matched by id: gone ones leave, new ones slide in, and the rest move up or down.
function changeRows(list, fresh) {
  const rows = new Map([...list.children].map((row) => [row.id, row]));
  const tops = new Map([...rows.values()].map((row) => [row, row.getBoundingClientRect().top]));
  const wanted = [...fresh.children].map((next) => {
    const row = rows.get(next.id);
    if (!row) return document.importNode(next, true);
    morph(row, next);
    rows.delete(next.id);
    return row;
  });
  for (const gone of rows.values()) gone.remove();
  // Moving a row that has the focus would lose it, so only rows out of place are moved.
  wanted.forEach((row, n) => { if (list.children[n] !== row) list.insertBefore(row, list.children[n] ?? null); });
  for (const row of wanted) {
    if (tops.has(row)) glideFrom(row, tops.get(row));
    else slideIn(row);
  }
}
