const filtersPanel = document.querySelector(".filters-panel");

if (filtersPanel) {
  const compactLayout = window.matchMedia("(max-width: 700px)");

  function syncFilterPanel() {
    filtersPanel.open = !compactLayout.matches || filtersPanel.dataset.errors === "true";
  }

  syncFilterPanel();
  compactLayout.addEventListener("change", syncFilterPanel);
}
