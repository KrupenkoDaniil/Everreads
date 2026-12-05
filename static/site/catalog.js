import { editionActionRevision } from "./action-request.js";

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

function initCatalogSearch() {
  const input = document.querySelector("#catalog-query");
  const results = document.querySelector("[data-catalog-results]");
  if (!input?.form || !results || typeof fetch !== "function" || typeof AbortController !== "function") return;

  const mediaType = "text/vnd.everreads.catalog-results+html";
  const heading = document.querySelector("#results-heading");
  const status = document.querySelector("[data-catalog-status]");
  const error = document.querySelector("[data-catalog-error]");
  const filterQuery = document.querySelector('#catalog-filters input[name="q"]');
  const resetLink = document.querySelector(".filter-reset");
  const loginLink = document.querySelector(".account .login");
  let timer;
  let activeRequest;

  function cancelSearch() {
    clearTimeout(timer);
    activeRequest?.abort();
    activeRequest = undefined;
    results.removeAttribute("aria-busy");
    status.textContent = "";
    error.textContent = "";
  }

  async function searchCatalog() {
    cancelSearch();
    const query = input.value.trim();
    const url = new URL(input.form.action);
    url.search = window.location.search;
    url.searchParams.delete("page");
    if (query) url.searchParams.set("q", query);
    else url.searchParams.delete("q");

    const controller = new AbortController();
    activeRequest = controller;
    const revision = editionActionRevision;
    status.textContent = "Поиск изданий…";
    results.setAttribute("aria-busy", "true");

    try {
      const response = await fetch(url, { headers: { Accept: mediaType }, signal: controller.signal });
      if (!response.ok) throw new Error(`Не удалось загрузить выдачу: HTTP ${response.status}.`);
      const contentType = response.headers.get("Content-Type")?.split(";")[0];
      if (contentType !== mediaType) throw new Error("Получен неожиданный формат выдачи каталога.");

      const html = new DOMParser().parseFromString(await response.text(), "text/html");
      if (controller.signal.aborted) return;
      const page = html.querySelector("[data-catalog-page]");
      if (!page) throw new Error("В ответе нет блока выдачи каталога.");
      // A concurrent basket or library update can make the returned cards stale.
      if (revision !== editionActionRevision) return searchCatalog();

      results.replaceChildren(page);
      heading.textContent = page.dataset.heading;
      status.textContent = page.dataset.status;
      filterQuery.value = query;

      const resetUrl = new URL(resetLink.href);
      if (query) resetUrl.searchParams.set("q", query);
      else resetUrl.searchParams.delete("q");
      resetLink.href = resetUrl;
      if (loginLink) {
        const loginUrl = new URL(loginLink.href);
        loginUrl.searchParams.set("next", url.pathname + url.search);
        loginLink.href = loginUrl;
      }
      window.history.replaceState(window.history.state, "", url);
    } catch (cause) {
      if (controller.signal.aborted) return;
      console.error("Ошибка живого поиска по каталогу.", cause);
      status.textContent = "";
      error.textContent = "Не удалось обновить выдачу. Нажмите Enter в поле поиска, чтобы повторить.";
    } finally {
      if (activeRequest === controller) {
        activeRequest = undefined;
        results.removeAttribute("aria-busy");
      }
    }
  }

  function scheduleSearch(event) {
    cancelSearch();
    if (!event.isComposing) timer = setTimeout(searchCatalog, 300);
  }

  input.addEventListener("compositionstart", cancelSearch);
  input.addEventListener("compositionend", scheduleSearch);
  input.addEventListener("input", scheduleSearch);
  input.form.addEventListener("submit", event => {
    event.preventDefault();
    searchCatalog();
  });
}

initCatalogSearch();
