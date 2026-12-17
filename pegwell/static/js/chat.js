// The chat in the corner. The server writes every answer. This script shows them, keeps the conversation
// while this tab is open, and remembers which thing was talked about last so "Is it free?" works.

const PLACE = "pegwell-chat";
const MOST_KEPT = 40;

export function setUpChat() {
  const box = document.querySelector("[data-chat]");
  if (!box) return;
  const opener = document.querySelector("[data-chat-open]");
  const log = box.querySelector("[data-chat-log]");
  const input = box.querySelector("[data-chat-input]");
  // A conversation may hold a group's loans, so it is never shown to the next person who signs in.
  const who = box.dataset.chatWho;
  const empty = () => ({ who, open: false, about: "", kind: "", said: [] });
  let talk = recall();
  let queue = Promise.resolve();

  function recall() {
    try {
      const kept = JSON.parse(sessionStorage.getItem(PLACE));
      if (kept?.who === who) return kept;
      sessionStorage.removeItem(PLACE);
      return empty();
    } catch {
      return empty();
    }
  }

  function keep() {
    talk.said = talk.said.slice(-MOST_KEPT);
    try { sessionStorage.setItem(PLACE, JSON.stringify(talk)); } catch { /* A full or blocked store only means it is forgotten. */ }
  }

  function make(tag, className, text) {
    const node = document.createElement(tag);
    node.className = className;
    if (text) node.textContent = text;
    return node;
  }

  function show({ mine, text, link, page, asks }) {
    log.querySelector(".chat__asks")?.remove();
    const said = make("div", mine ? "chat__said chat__said--you" : "chat__said");
    said.append(make("span", "visually-hidden", mine ? "You: " : "Pegwell: "), make("span", "", text));
    if (link) {
      const line = make("p", "");
      const way = make("a", "link link--row", page);
      way.href = link;
      line.append(way);
      said.append(line);
    }
    log.append(said);
    if (!asks?.length) return said;
    const list = make("ul", "chat__asks");
    for (const ask of asks) {
      const entry = make("li", "");
      const button = make("button", "chat__ask", ask);
      button.type = "button";
      button.dataset.chatAsk = ask;
      entry.append(button);
      list.append(entry);
    }
    log.append(list);
    return said;
  }

  // A long answer is read from its question down, so the question goes to the top.
  function goTo(node) {
    if (node) log.scrollTop = node.offsetTop - 12;
  }

  // One question at a time and none lost, because each answer decides what "it" means in the next question.
  function ask(question) {
    queue = queue.then(() => answerTo(question));
  }

  async function answerTo(question) {
    let asked = null;
    if (question) {
      talk.said.push({ mine: true, text: question });
      asked = show({ mine: true, text: question });
    }
    let answer;
    try {
      const response = await fetch(`/api/chat?${new URLSearchParams({ q: question, about: talk.about, kind: talk.kind })}`);
      if (!response.ok) throw new Error("No answer.");
      answer = await response.json();
      talk.about = answer.about || talk.about;
      talk.kind = answer.kind || talk.kind;
      talk.said.push(answer);
    } catch {
      answer = { text: "The site did not answer. Check that it is running, then ask again.", asks: question ? [question] : [] };
    }
    const shown = show(answer);
    goTo(asked ?? shown);
    keep();
  }

  function open() {
    box.hidden = false;
    opener.setAttribute("aria-expanded", "true");
    talk.open = true;
    keep();
    if (!talk.said.length) ask("");
  }

  function close() {
    box.hidden = true;
    opener.setAttribute("aria-expanded", "false");
    talk.open = false;
    keep();
    opener.focus();
  }

  opener.setAttribute("role", "button");
  opener.setAttribute("aria-expanded", "false");
  opener.setAttribute("aria-controls", "chat");
  for (const said of talk.said) show(said);
  // On a phone the chat covers the page, so a new page starts with it closed.
  if (talk.open && window.matchMedia("(min-width: 48em)").matches) {
    open();
    goTo(log.querySelector(".chat__said--you:nth-last-of-type(2)") ?? log.lastElementChild);
  }

  function press(event) {
    if (event.metaKey || event.ctrlKey || event.shiftKey) return;
    event.preventDefault();
    if (!box.hidden) {
      close();
      return;
    }
    box.classList.add("chat--opening");
    open();
    log.scrollTop = log.scrollHeight;
    input.focus();
  }
  opener.addEventListener("click", press);
  opener.addEventListener("keydown", (event) => { if (event.key === " ") press(event); });

  box.querySelector("form").addEventListener("submit", (event) => {
    event.preventDefault();
    const question = input.value.trim();
    if (!question) return;
    input.value = "";
    ask(question);
  });
  box.addEventListener("click", (event) => {
    const { chatAsk } = event.target.dataset;
    if (chatAsk) {
      ask(chatAsk);
      input.focus(); // The button just pressed is gone.
    } else if (event.target.closest("[data-chat-close]")) close();
    else if (event.target.closest("[data-chat-clear]")) {
      talk = { ...empty(), open: true };
      log.replaceChildren();
      ask("");
      input.focus();
    }
  });
  box.addEventListener("keydown", (event) => { if (event.key === "Escape") close(); });
}
