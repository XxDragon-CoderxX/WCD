// Asks the server for a page and gives back its HTML. Only the newest question gets an answer,
// and only one is in the air at a time, so turning the dial quickly never floods the server.

export function makeAsker(onPage, onProblem) {
  let waiting = null;
  let isBusy = false;

  return async function ask(address) {
    waiting = address;
    if (isBusy) return;
    isBusy = true;
    while (waiting) {
      const next = waiting;
      waiting = null;
      try {
        const response = await fetch(next);
        if (!response.ok) throw new Error("No answer.");
        const page = new DOMParser().parseFromString(await response.text(), "text/html");
        // Skip an answer that is already out of date.
        if (!waiting) onPage(page, next);
      } catch {
        if (!waiting) onProblem();
      }
    }
    isBusy = false;
  };
}
