/** Pictograme vectoriale și navigare mobilă, fără modificarea structurii desktop. */
export function themeIcon(mode) {
  if (mode === "dark")
    return `<svg viewBox="0 0 32 32" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3.5a11.7 11.7 0 0 0 15.4 17A12.1 12.1 0 1 1 12 3.5Z"/><path fill="currentColor" stroke="none" d="m22 3 1 3 3 1-3 1-1 3-1-3-3-1 3-1Zm5 9 .8 2.2L30 15l-2.2.8L27 18l-.8-2.2L24 15l2.2-.8ZM16 8l.5 1.5L18 10l-1.5.5L16 12l-.5-1.5L14 10l1.5-.5Z"/></svg>`;
  return `<svg viewBox="0 0 32 32" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" aria-hidden="true"><circle cx="16" cy="16" r="8.1"/><path d="M16 1.7v3M16 27.3v3M1.7 16h3M27.3 16h3M5.9 5.9 8 8m16 16 2.1 2.1M5.9 26.1 8 24M24 8l2.1-2.1"/></svg>`;
}

export function createMobileMenu() {
  const drawer = document.querySelector("#mobile-menu");
  const trigger = document.querySelector("#menu-toggle");
  const links = document.querySelector("#mobile-navigation");
  const media = matchMedia("(max-width: 900px)");
  let timer = null,
    closing = false;
  function finishClose() {
    clearTimeout(timer);
    timer = null;
    if (drawer.open) drawer.close();
  }
  function close() {
    if (!drawer.open) return false;
    if (closing) return true;
    closing = true;
    drawer.classList.add("closing");
    trigger.setAttribute("aria-expanded", "false");
    if (matchMedia("(prefers-reduced-motion: reduce)").matches) finishClose();
    else timer = setTimeout(finishClose, 240);
    return true;
  }
  function open() {
    if (!media.matches || (drawer.open && !closing)) return;
    clearTimeout(timer);
    closing = false;
    drawer.classList.remove("closing");
    if (!drawer.open) drawer.showModal();
    document.documentElement.classList.add("menu-is-open");
    trigger.setAttribute("aria-expanded", "true");
  }
  trigger.addEventListener("click", open);
  document.querySelector("#menu-close").addEventListener("click", close);
  drawer.addEventListener("cancel", (event) => {
    event.preventDefault();
    close();
  });
  drawer.addEventListener("click", (event) => {
    const bounds = drawer.getBoundingClientRect();
    if (
      event.target === drawer &&
      (event.clientX < bounds.left ||
        event.clientX > bounds.right ||
        event.clientY < bounds.top ||
        event.clientY > bounds.bottom)
    )
      close();
    else if (event.target.closest("a")) close();
  });
  drawer.addEventListener("close", () => {
    clearTimeout(timer);
    timer = null;
    closing = false;
    drawer.classList.remove("closing");
    document.documentElement.classList.remove("menu-is-open");
    trigger.setAttribute("aria-expanded", "false");
  });
  media.addEventListener("change", () => {
    if (!media.matches) finishClose();
  });
  return {
    close,
    open,
    isOpen: () => drawer.open,
    updateLinks: (html) => {
      links.innerHTML = html;
    },
  };
}
