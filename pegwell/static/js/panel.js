// The small panel that opens from a peg: dates, how many, and Add to tray.

import { announce } from "./announce.js";
import { setUpSteppers } from "./main.js";

export class Panel {
  constructor(dialog, { onAdded }) {
    this.dialog = dialog;
    this.onAdded = onAdded;
    dialog.addEventListener("click", (event) => {
      // A press on the dark area around the panel lands on the dialog itself.
      if (event.target === dialog || event.target.closest("[data-close]")) dialog.close();
    });
    dialog.addEventListener("change", (event) => {
      if (event.target.matches("[data-panel-date]")) this.changeDates(event.target);
    });
    dialog.addEventListener("submit", (event) => this.add(event));
    // The browser gives focus back to the peg that opened the panel.
  }

  async open(slug, query) {
    this.slug = slug;
    if (await this.load(query)) {
      this.dialog.showModal();
      return;
    }
    // Without the panel, the full item page does the same job.
    window.location.assign(`/items/${slug}?${query}`);
  }

  async load(query) {
    try {
      const response = await fetch(`/items/${this.slug}/panel?${query}`);
      if (!response.ok) return false;
      this.dialog.innerHTML = await response.text();
      setUpSteppers(this.dialog);
      return true;
    } catch {
      return false;
    }
  }

  async changeDates(input) {
    const from = this.dialog.querySelector("[name=from]");
    const to = this.dialog.querySelector("[name=to]");
    if (!from.value || !to.value) return;
    if (to.value < from.value) (input === from ? to : from).value = input.value;
    const { id } = input;
    await this.load(new URLSearchParams({ from: from.value, to: to.value }));
    this.dialog.querySelector(`#${id}`)?.focus();
    announce(this.dialog.querySelector(".panel__free").innerText);
  }

  async add(event) {
    event.preventDefault();
    const form = event.target;
    if (form.dataset.busy) return;
    form.dataset.busy = "yes";
    const problem = form.querySelector("[data-panel-error]");
    try {
      const response = await fetch(form.action, {
        method: "POST", body: new FormData(form), headers: { Accept: "application/json" },
      });
      const answer = await response.json();
      if (answer.error) {
        problem.textContent = answer.error;
        problem.hidden = false;
        announce(answer.error);
      } else {
        this.dialog.close();
        announce(answer.message, { visible: true });
        this.onAdded(form.dataset.slug, answer.tray, new FormData(form));
      }
    } catch {
      problem.textContent = "The shed did not answer. Check your connection and try again.";
      problem.hidden = false;
    }
    delete form.dataset.busy;
  }
}
