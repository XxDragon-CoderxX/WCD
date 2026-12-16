// The pull list: the button always says how many items it will reserve.

const form = document.querySelector("[data-pull-list]");

function countItems() {
  const chosen = [...form.querySelectorAll("[data-pull-quantity]")].filter((input) => Number(input.value) > 0);
  form.querySelector("[data-pull-count]").textContent = `${chosen.length} ${chosen.length === 1 ? "item" : "items"}`;
}

if (form) {
  form.addEventListener("input", countItems);
  // A number may have been changed before this script arrived.
  countItems();
}
