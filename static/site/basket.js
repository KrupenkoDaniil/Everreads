import { currentActionForm, sendEditionAction, showActionError } from "./action-request.js";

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
    try {
      if (signingIn) return;
      const { result, loginUrl } = await sendEditionAction(form, data, value => Number.isInteger(value?.basket_count));
      if (loginUrl) {
        signingIn = true;
        window.location.assign(loginUrl);
        return;
      }

      const link = document.createElement("a");
      link.href = basketLink.href;
      link.className = `${button.className} basket-state`;
      link.textContent = "В корзине";
      if (form.dataset.basketTitle) link.setAttribute("aria-label", `В корзине: ${form.dataset.basketTitle}`);
      const current = currentActionForm(form);
      const hadFocus = current.contains(document.activeElement);
      current.replaceWith(link);
      showBasketCount(result.basket_count);
      if (hadFocus) link.focus();
    } catch (cause) {
      showActionError(form, "basket-add-error", cause, "Не удалось подтвердить добавление в корзину. Попробуйте ещё раз.");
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
    pending = pending.then(() => addToBasket(form, button, data));
  });
})();
