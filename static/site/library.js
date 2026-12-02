const libraryEditions = document.querySelector(".library-editions");

libraryEditions?.addEventListener("submit", (event) => {
  const confirmation = event.target.dataset.confirm;
  if (confirmation && !window.confirm(confirmation)) {
    event.preventDefault();
  }
});

if (typeof fetch === "function") {
  let signingIn = false;
  let pending = Promise.resolve();

  async function addToLibrary(form, button, data) {
    let errorMessage = "Не удалось подтвердить добавление в библиотеку. Попробуйте ещё раз.";
    try {
      if (signingIn) return;
      const response = await fetch(form.action, {
        method: "POST",
        headers: { Accept: "application/json" },
        body: data,
      });
      const result = await response.json();
      if (response.status === 401 && result.login_url) {
        signingIn = true;
        window.location.assign(result.login_url);
        return;
      }
      if (!response.ok || result.added !== true) {
        errorMessage = result.error || errorMessage;
        throw new Error(errorMessage);
      }

      const link = document.createElement("a");
      link.href = form.dataset.libraryAdd;
      link.className = "library-state";
      link.textContent = "В библиотеке";
      link.setAttribute("aria-label", `В библиотеке: ${form.dataset.libraryTitle}`);
      const hadFocus = document.activeElement === button;
      form.replaceWith(link);
      if (hadFocus) link.focus();
    } catch {
      const error = document.createElement("p");
      error.className = "library-add-error";
      error.setAttribute("role", "alert");
      error.textContent = errorMessage;
      form.append(error);
    } finally {
      form.removeAttribute("aria-busy");
      button.removeAttribute("aria-disabled");
    }
  }

  document.addEventListener("submit", (event) => {
    const form = event.target;
    if (!form.matches("[data-library-add]")) return;
    event.preventDefault();
    if (signingIn || form.hasAttribute("aria-busy")) return;

    const button = form.querySelector("button[type='submit']");
    const data = new FormData(form);
    form.querySelector(".library-add-error")?.remove();
    form.setAttribute("aria-busy", "true");
    button.setAttribute("aria-disabled", "true");
    pending = pending.then(() => addToLibrary(form, button, data));
  });
}
