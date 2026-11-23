/** Secvență de pornire unică; navigarea și profilurile nu reinițializează animația. */
export async function finishStartup(viewReady) {
  const splash = document.getElementById("startup-screen");
  const state = window.GetFitBoot;
  if (!splash || !state || state.done) return;
  const reduced = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const total = reduced ? 200 : 2000;
  const fade = reduced ? 0 : 340;
  const wait = (ms) =>
    new Promise((resolve) => setTimeout(resolve, Math.max(0, ms)));
  try {
    await Promise.all([
      viewReady,
      wait(total - fade - (performance.now() - state.startedAt)),
    ]);
    if (state.done) return;
    splash.classList.add("leaving");
    await wait(fade);
  } finally {
    if (!state.done) {
      state.done = true;
      state.finishedAt = performance.now();
      clearTimeout(state.watchdog);
      splash.remove();
      const shell = document.getElementById("app-shell");
      if (shell) {
        shell.inert = false;
        shell.removeAttribute("aria-hidden");
      }
      document.documentElement.classList.remove("booting");
      if (document.activeElement === document.body)
        document.getElementById("main")?.focus({ preventScroll: true });
    }
  }
}
