/* Tema se aplică înainte de primul cadru; o eroare de încărcare nu blochează interfața. */
(() => {
  const root = document.documentElement;
  try {
    root.dataset.theme =
      localStorage.getItem("getfit-theme") === "dark" ? "dark" : "light";
  } catch {
    root.dataset.theme = "light";
  }
  const state = { startedAt: performance.now(), done: false };
  window.GetFitBoot = state;
  state.watchdog = setTimeout(() => {
    if (state.done) return;
    state.done = true;
    state.failed = true;
    document.getElementById("startup-screen")?.remove();
    const shell = document.getElementById("app-shell");
    if (shell) {
      shell.inert = false;
      shell.removeAttribute("aria-hidden");
    }
    root.classList.remove("booting");
    const main = document.getElementById("main");
    if (main && !main.querySelector("h1, h2, button")) {
      main.innerHTML =
        '<section class="card"><h1>Nu am putut porni GetFit.</h1><p>Încearcă să deschizi din nou aplicația. Profilurile rămân pe dispozitiv.</p><button class="primary" id="startup-retry">Reîncearcă</button></section>';
      document
        .getElementById("startup-retry")
        .addEventListener("click", () => location.reload());
    }
  }, 6000);
})();
