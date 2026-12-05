const profile = document.querySelector(".profile");

if (profile) {
  document.addEventListener("click", (event) => { //? document чтобы окно закрывалось при нажатии вне окна
    if (profile.open && !profile.contains(event.target)) {
      profile.open = false;
    }
  });

  profile.addEventListener("keydown", (event) => { //? profile чтобы окно закрывалось по esc только при фокусе на окне
    if (event.key === "Escape" && profile.open) {
      profile.open = false;
      profile.querySelector("summary").focus();
    }
  });
}
