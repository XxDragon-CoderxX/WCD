// The home page: the "One canopy, one month" scene and the small planner.

// The scene is pinned by CSS. Scroll position only chooses which of three steps to show.
function setUpMonth() {
  const pinned = document.querySelector("[data-month-pinned]");
  const loans = [...pinned.querySelectorAll("[data-month-loan]")];
  const canopy = pinned.querySelector("[data-month-canopy]");
  const days = [...pinned.querySelectorAll("[data-loan]")];
  const end = pinned.querySelector("[data-month-end]");
  let shown = 0;

  function showStep(step) {
    if (step === shown) return;
    shown = step;
    loans.forEach((loan, n) => loan.classList.toggle("month__loan--now", n + 1 === step));
    canopy.classList.toggle("month__canopy--2", step === 2);
    canopy.classList.toggle("month__canopy--3", step === 3);
    for (const day of days) day.classList.toggle("april__day--open", Number(day.dataset.loan) > step);
    end.hidden = step < 3;
  }

  function onScroll() {
    const box = pinned.getBoundingClientRect();
    const distance = box.height - window.innerHeight;
    if (distance <= 0) return;
    const progress = Math.min(Math.max(-box.top / distance, 0), 0.999);
    showStep(1 + Math.floor(progress * 3));
  }

  pinned.classList.add("month__pinned--ready");
  window.addEventListener("scroll", onScroll, { passive: true });
  window.addEventListener("resize", onScroll);
  onScroll();
}

function setUpQuickPlan() {
  const form = document.querySelector("[data-quick]");
  const answer = document.querySelector("[data-quick-answer]");
  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    const query = new URLSearchParams(new FormData(form));
    const response = await fetch(`/api/quick-plan?${query}`).catch(() => null);
    if (!response?.ok) {
      form.submit();
      return;
    }
    answer.innerHTML = await response.text();
    answer.tabIndex = -1;
    answer.focus();
  });
}

setUpMonth();
setUpQuickPlan();
