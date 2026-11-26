const escape = (value) => String(value ?? "").replace(/[&<>"']/g, (c) => ({
  "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
})[c]);

export function exerciseMedia(item, prefix = "") {
  if (!item?.video || !/^exercises\/[a-z0-9_/-]+\.mp4$/.test(item.video)) return "";
  const poster = /^exercises\/[a-z0-9_/-]+\.jpg$/.test(item.image || "")
    ? ` poster="${prefix}${escape(item.image)}"` : "";
  return `<figure class="exercise-media"><video data-exercise-src="${prefix}${escape(item.video)}"${poster} controls loop muted playsinline preload="none" aria-label="Demonstrație: ${escape(item.name)}"></video><figcaption>Animație fără sunet · poți opri și relua redarea.</figcaption></figure>`;
}

const videos = new Map();
const reduced = typeof window !== "undefined" ? window.matchMedia("(prefers-reduced-motion: reduce)") : null;
const expanded = (video) => {
  for (let p = video.parentElement; p; p = p.parentElement) {
    if (p.tagName === "DETAILS" && !p.open) return false;
  }
  return true;
};
function update(video, state) {
  if (!video.isConnected || !state.visible || !expanded(video) || document.hidden) {
    video.pause();
    return;
  }
  if (!video.getAttribute("src")) video.src = video.dataset.exerciseSrc;
  if (!reduced.matches && !state.userPaused) video.play().catch(() => {});
}
const observer = typeof IntersectionObserver === "undefined" ? null : new IntersectionObserver((entries) => {
  for (const entry of entries) {
    const state = videos.get(entry.target);
    if (!state) continue;
    state.visible = entry.isIntersecting;
    update(entry.target, state);
  }
}, { threshold: 0.12 });

export function mountExerciseMedia(root = document) {
  for (const [video, state] of videos) {
    if (video.isConnected) continue;
    state.visible = false;
    video.pause();
    video.removeAttribute("src");
    observer?.unobserve(video);
    videos.delete(video);
  }
  for (const video of root.querySelectorAll("video[data-exercise-src]")) {
    if (videos.has(video)) continue;
    const state = { visible: !observer, userPaused: false };
    videos.set(video, state);
    video.muted = true;
    video.addEventListener("pause", () => {
      if (state.visible && expanded(video) && !document.hidden && !reduced.matches) state.userPaused = true;
    });
    video.addEventListener("play", () => { state.userPaused = false; });
    video.addEventListener("error", () => {
      const caption = video.closest("figure")?.querySelector("figcaption");
      if (caption) caption.textContent = "Animația nu s-a putut deschide. Instrucțiunile rămân disponibile.";
    });
    observer?.observe(video);
    if (!observer) update(video, state);
  }
}

if (typeof document !== "undefined") {
  document.addEventListener("toggle", (event) => {
    if (event.target.tagName !== "DETAILS") return;
    for (const video of event.target.querySelectorAll("video[data-exercise-src]")) {
      const state = videos.get(video);
      if (state) update(video, state);
    }
  }, true);
  document.addEventListener("visibilitychange", () => {
    for (const [video, state] of videos) update(video, state);
  });
  reduced.addEventListener("change", () => {
    for (const [video, state] of videos) {
      if (reduced.matches) video.pause(); else update(video, state);
    }
  });
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", () => mountExerciseMedia());
  else mountExerciseMedia();
}
