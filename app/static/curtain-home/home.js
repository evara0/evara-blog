const root = document.documentElement;
let animationFrame = 0;
function updateScenery() {
  const availableScroll = root.scrollHeight - window.innerHeight;
  const distance = Math.max(1, Math.min(window.innerHeight * .55, 500, availableScroll));
  const progress = Math.max(0, Math.min(window.scrollY / distance, 1));
  root.style.setProperty("--opening", (progress * progress * (3 - 2 * progress)).toFixed(4));
  animationFrame = 0;
}
function scheduleSceneryUpdate() {
  if (!animationFrame) animationFrame = requestAnimationFrame(updateScenery);
}
updateScenery();
window.addEventListener("scroll", scheduleSceneryUpdate, { passive: true });
window.addEventListener("resize", scheduleSceneryUpdate);
window.addEventListener("pageshow", scheduleSceneryUpdate);

// Each sheet uses the same URL as its CSS border image and preload.
for (const preload of document.querySelectorAll("link[data-paper]")) {
  const paper = document.querySelector(preload.dataset.paper);
  if (!paper) continue;
  const art = new Image();
  art.src = preload.href;
  const reveal = () => paper.classList.add("art-ready");
  art.decode().then(reveal, reveal);
}
