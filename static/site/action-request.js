export let editionActionRevision = 0;

function requestError(message, userMessage, cause) {
  const error = new Error(message, { cause });
  error.userMessage = userMessage;
  return error;
}

export async function sendEditionAction(form, data, isSuccess) {
  let response;
  try {
    response = await fetch(form.action, {
      method: "POST",
      headers: { Accept: "application/json" },
      body: data,
    });
  } catch (cause) {
    throw requestError("Сбой сети при отправке формы.", "Не удалось связаться с сервером. Попробуйте ещё раз.", cause);
  }

  const { status } = response;
  if (status === 403) {
    throw requestError(`Сервер отклонил форму: HTTP ${status}.`, "Запрос отклонён. Обновите страницу и попробуйте ещё раз.");
  }

  const contentType = response.headers.get("Content-Type")?.split(";")[0];
  if (contentType !== "application/json") {
    throw new Error(`Ожидался ответ в формате JSON: HTTP ${status}.`);
  }

  const result = await response.json();
  if (status === 401 && typeof result?.login_url === "string" && result.login_url) {
    return { loginUrl: result.login_url };
  }
  if (!response.ok) {
    const message = typeof result?.error === "string" ? result.error.trim() : undefined;
    throw requestError(`Ошибка запроса: HTTP ${status}.`, message);
  }
  if (!isSuccess(result)) {
    throw new Error(`В ответе нет подтверждения действия: HTTP ${status}.`);
  }

  editionActionRevision++;
  return { result };
}

export function currentActionForm(form) {
  if (form.isConnected) return form;
  return Array.from(document.forms).find(candidate => candidate.action === form.action) ?? form;
}

export function showActionError(form, className, cause, fallbackMessage) {
  console.error(fallbackMessage, cause);
  const error = document.createElement("p");
  error.className = className;
  error.setAttribute("role", "alert");
  error.textContent = cause?.userMessage || fallbackMessage;
  currentActionForm(form).append(error);
}
