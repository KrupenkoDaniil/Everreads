const profile = document.querySelector(".profile");

if (profile) {
  document.addEventListener("click", (event) => {
    if (profile.open && !profile.contains(event.target)) {
      profile.open = false;
    }
  });

  profile.addEventListener("keydown", (event) => {
    if (event.key === "Escape" && profile.open) {
      profile.open = false;
      profile.querySelector("summary").focus();
    }
  });
}
