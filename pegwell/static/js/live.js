// Listens for changes made by other people. If the stream drops, it asks every 5 seconds.

const CHECK_MS = 5000;

export function listen(onChange, address = "/events") {
  const status = document.querySelector("[data-live-status]");
  let version = 0;
  let timer = null;
  let source = null;

  function showStatus(isDown) {
    if (status) status.hidden = !isDown;
  }

  function heard(newVersion, items) {
    if (version && newVersion > version) onChange(items);
    version = Math.max(version, newVersion);
  }

  async function check() {
    try {
      const response = await fetch("/api/board/version");
      // No list of items here, so ask for everything.
      heard((await response.json()).version, []);
      showStatus(false);
      if (source?.readyState === EventSource.CLOSED) open();
    } catch {
      showStatus(true);
    }
  }

  function startChecking() {
    timer ??= window.setInterval(check, CHECK_MS);
  }

  function stopChecking() {
    window.clearInterval(timer);
    timer = null;
  }

  function open() {
    source = new EventSource(address);
    source.addEventListener("hello", (event) => {
      stopChecking();
      showStatus(false);
      heard(JSON.parse(event.data).version, []);
    });
    // The server has no room for another stream, so this page checks instead.
    source.addEventListener("full", () => {
      source.close();
      source = null;
      startChecking();
    });
    source.onmessage = (event) => {
      const change = JSON.parse(event.data);
      heard(change.version, change.items);
    };
    source.onerror = () => {
      showStatus(true);
      startChecking();
    };
  }

  open();
  window.addEventListener("pagehide", () => {
    source?.close();
    stopChecking();
  });
  window.addEventListener("pageshow", (event) => {
    if (event.persisted) open();
  });
}
