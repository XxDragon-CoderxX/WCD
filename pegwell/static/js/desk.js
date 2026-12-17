// The Loans, Repairs and scan pages for stewards: the same buttons as the dashboard, and live updates.

import { announce } from "./announce.js";
import { makeAsker } from "./fresh.js";
import { listen } from "./live.js";
import { morph } from "./morph.js";
import { setUpWork } from "./work.js";

const page = document.querySelector("[data-desk]");
const part = page.querySelector("[data-live-part]");

const ask = makeAsker((fresh) => {
  const next = fresh.querySelector("[data-live-part]");
  if (next) morph(part, next);
}, () => announce("The shed did not answer. Reload the page to see the latest.", { visible: true }));

const refresh = () => ask(window.location.href);

setUpWork({ page, refresh, restingPlace: () => page.querySelector("[data-list-title]") });
// Choosing a day or a group is enough. The button is for pages without scripts.
const filters = page.querySelector(".filters--open");
if (filters) {
  filters.querySelector("button").hidden = true;
  filters.addEventListener("change", () => { if (filters.checkValidity()) filters.requestSubmit(); });
}
listen(refresh, "/events?about=loans");
