const libraryEditions = document.querySelector(".library-editions");

libraryEditions?.addEventListener("submit", (event) => {
  const confirmation = event.target.dataset.confirm;
  if (confirmation && !window.confirm(confirmation)) {
    event.preventDefault();
  }
});
