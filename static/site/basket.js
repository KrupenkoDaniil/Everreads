(() => {
  const basketLink = document.querySelector(".account .basket");
  if (!basketLink || typeof fetch !== "function") return;

  let pending = Promise.resolve();
  let signingIn = false;

  function showBasketCount(count) {
    let badge = basketLink.querySelector(".basket-count");
    if (!badge) {
      badge = document.createElement("span");
      badge.className = "basket-count";
      badge.setAttribute("aria-hidden", "true");
      basketLink.append(badge);
    }
    badge.textContent = count;
    basketLink.setAttribute("aria-label", `Корзина, позиций: ${count}`);
  }

  async function addToBasket(form, button, data) {
    let errorMessage = "Не удалось подтвердить добавление в корзину. Попробуйте ещё раз.";
    try {
      const response = await fetch(form.action, {
        method: "POST",
        headers: { Accept: "application/json" },
        body: data,
      });
      const result = await response.json();
      errorMessage = result.error || errorMessage;
      if (response.status === 401 && result.login_url) {
        signingIn = true;
        window.location.assign(result.login_url);
        return;
      }
      if (!response.ok || !Number.isInteger(result.basket_count)) { //? Если http 500, пользователь увидет соответ. сообщение из result
        errorMessage = result.error || errorMessage;
        throw new Error(errorMessage);
      }

      const link = document.createElement("a");
      link.href = basketLink.href;
      link.className = `${button.className} basket-state`;
      link.textContent = "В корзине";
      if (form.dataset.basketTitle) link.setAttribute("aria-label", `В корзине: ${form.dataset.basketTitle}`);
      const hadFocus = document.activeElement === button;
      form.replaceWith(link);
      showBasketCount(result.basket_count);
      if (hadFocus) link.focus();
    } catch {
      const error = document.createElement("p");
      error.className = "basket-add-error";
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
    if (!form.matches("[data-basket-add]")) return;
    event.preventDefault();
    if (signingIn || form.getAttribute("aria-busy") === "true") return;

    const button = form.querySelector("button[type='submit']");
    const data = new FormData(form);
    form.querySelector(".basket-add-error")?.remove();
    form.setAttribute("aria-busy", "true");
    button.setAttribute("aria-disabled", "true");
    // Apply the server counts in request order when several books are added quickly.
    pending = pending.then(() => {
      if (!signingIn) return addToBasket(form, button, data);
    });
  });
})();
