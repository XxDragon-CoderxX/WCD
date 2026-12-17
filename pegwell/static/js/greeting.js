// Greets people by their own device's clock. A plain script placed right after the heading, so the
// words are right before the first paint. Without JavaScript the page says "Hello".

(() => {
  const hour = new Date().getHours();
  const part = hour < 12 ? "morning" : hour < 17 ? "afternoon" : "evening";
  document.querySelector("[data-greeting]").textContent = `Good ${part}`;
})();
