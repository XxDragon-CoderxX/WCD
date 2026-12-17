// The steward's buttons, on every page that has them: approve, decline, hand out, check in, repairs
// and Undo. The server does the work. This sends each form in place and shows the answer.

import { announce } from "./announce.js";
import { rowLeaves } from "./motion.js";

export async function send(form) {
  const response = await fetch(form.action, { method: "POST", body: new FormData(form), headers: { Accept: "application/json" } });
  const answer = await response.json();
  if (answer.error) throw new Error(answer.error);
  return answer;
}

export function explain(error) {
  return error instanceof TypeError || error instanceof SyntaxError
    ? "The shed did not answer. Check your connection and try again." : error.message;
}

// `refresh` brings the page up to date. `restingPlace` gives the element that takes the focus when a
// list is empty. `rowsLeave` is for lists where a finished row is always done with.
export function setUpWork({ page, refresh, restingPlace, rowsLeave = false, after = () => "" }) {
  const undo = page.querySelector("[data-undo]");
  let undoTimer;

  function nextFocus(row) {
    const next = row?.nextElementSibling ?? row?.previousElementSibling;
    return next?.querySelector("[data-first], .job__who[tabindex]") ?? restingPlace();
  }

  async function act(form) {
    if (form.dataset.sent) return;
    form.dataset.sent = "yes";
    const row = form.closest(".job");
    try {
      const answer = await send(form);
      const focus = nextFocus(row);
      if (row && rowsLeave) {
        await rowLeaves(row);
        row.remove();
      }
      focus?.focus();
      showUndo({ ...answer, message: `${answer.message}${after(form)}` });
      await refresh();
      if (document.activeElement === document.body) restingPlace()?.focus();
    } catch (error) {
      const problem = form.querySelector("[data-work-error]") ?? row.querySelector("[data-work-error]");
      problem.textContent = explain(error);
      problem.hidden = false;
      announce(problem.textContent);
    }
    delete form.dataset.sent;
  }

  function showUndo({ message, batch }) {
    announce(batch ? `${message} You can undo this for 10 seconds.` : message, { visible: !batch });
    window.clearTimeout(undoTimer);
    undo.hidden = !batch;
    if (!batch) return;
    undo.querySelector("[data-undo-text]").textContent = message;
    undo.elements.batch.value = batch;
    countDown(10);
  }

  function countDown(seconds) {
    undoTimer = window.setTimeout(() => {
      if (undo.contains(document.activeElement)) restingPlace()?.focus();
      undo.hidden = true;
    }, seconds * 1000);
  }

  async function takeBack() {
    window.clearTimeout(undoTimer);
    try {
      const { message } = await send(undo);
      announce(message, { visible: true });
    } catch (error) {
      announce(explain(error), { visible: true });
    }
    restingPlace()?.focus();
    undo.hidden = true;
    refresh();
  }

  page.addEventListener("submit", (event) => {
    if (event.target === undo) {
      event.preventDefault();
      takeBack();
    } else if (event.target.matches("[data-work]")) {
      event.preventDefault();
      act(event.target);
    }
  });
  if (!undo.hidden) countDown(Number(undo.dataset.undo));
}
