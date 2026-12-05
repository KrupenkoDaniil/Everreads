const filtersPanel = document.querySelector(".filters-panel");

if (filtersPanel) {
  const compactLayout = window.matchMedia("(max-width: 700px)"); //? matchMedia чтобы событие срабатывало только кодгда меняется макс ширина
  //? Это нужно, чтобы не отслеживать предыдущую ширину и не выполнять обработчик при каждом resize.

  function syncFilterPanel() {
    filtersPanel.open = !compactLayout.matches || filtersPanel.dataset.errors === "true";
  }

  syncFilterPanel();
  compactLayout.addEventListener("change", syncFilterPanel);
}
