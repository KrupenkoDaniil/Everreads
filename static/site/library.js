import { currentActionForm, sendEditionAction, showActionError } from "./action-request.js";

(() => {
  if (typeof fetch !== "function") return;

  let pending = Promise.resolve();
  let signingIn = false;

  async function addToLibrary(form, button, data) {
    try {
      if (signingIn) return;
      const { loginUrl } = await sendEditionAction(form, data, value => value?.added === true);
      if (loginUrl) {
        signingIn = true;
        window.location.assign(loginUrl);
        return;
      }

      const link = document.createElement("a");
      link.href = form.dataset.libraryAdd;
      link.className = "library-state";
      link.textContent = "В библиотеке";
      link.setAttribute("aria-label", `В библиотеке: ${form.dataset.libraryTitle}`);
      const current = currentActionForm(form);
      const hadFocus = current.contains(document.activeElement);
      current.replaceWith(link);
      if (hadFocus) link.focus();
    } catch (cause) {
      showActionError(form, "library-add-error", cause, "Не удалось подтвердить добавление в библиотеку. Попробуйте ещё раз.");
    } finally {
      form.removeAttribute("aria-busy");
      button.removeAttribute("aria-disabled");
    }
  }

  document.addEventListener("submit", (event) => {
    const form = event.target;
    if (!form.matches("[data-library-add]")) return;
    event.preventDefault();
    if (signingIn || form.getAttribute("aria-busy") === "true") return;

    const button = form.querySelector("button[type='submit']");
    const data = new FormData(form);
    form.querySelector(".library-add-error")?.remove();
    form.setAttribute("aria-busy", "true");
    button.setAttribute("aria-disabled", "true");
    // Wait for each response before sending another addition.
    pending = pending.then(() => addToLibrary(form, button, data));
  });
})();
