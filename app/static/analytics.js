(() => {
  "use strict";

  const { view, token, endpoint } = document.currentScript.dataset;
  let accumulated = 0;
  let visibleSince = document.visibilityState === "visible" ? performance.now() : null;
  let lastQueued = -1;

  function send(kind, data, useBeacon = false) {
    const bytes = window.crypto.getRandomValues(new Uint8Array(16));
    const id = Array.from(bytes, byte => byte.toString(16).padStart(2, "0")).join("");
    const body = JSON.stringify({ id, kind, view_id: view, token, ...data });
    if (useBeacon && navigator.sendBeacon?.(endpoint, body)) return;
    fetch(endpoint, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body,
      keepalive: true,
      mode: "same-origin",
      credentials: "same-origin",
    }).catch(() => {});
  }

  function reportDuration(useBeacon) {
    const elapsed = visibleSince === null ? 0 : performance.now() - visibleSince;
    const milliseconds = Math.floor(accumulated + elapsed);
    // Resend the cumulative value during later heartbeats if a delivery was lost.
    if (!useBeacon && milliseconds === lastQueued) return;
    lastQueued = milliseconds;
    send("visible_time", { visible_ms: milliseconds }, useBeacon);
  }

  function pause() {
    if (visibleSince !== null) {
      accumulated += performance.now() - visibleSince;
      visibleSince = null;
      reportDuration(true);
    }
  }

  function resume() {
    if (document.visibilityState === "visible" && visibleSince === null) {
      visibleSince = performance.now();
    }
  }

  document.addEventListener("visibilitychange", () => {
    if (document.visibilityState === "visible") resume();
    else pause();
  });
  window.addEventListener("pagehide", pause);
  window.addEventListener("pageshow", resume);
  window.setInterval(() => {
    if (visibleSince !== null) reportDuration(false);
  }, 15_000);

  function recordClick(event) {
    if (event.defaultPrevented || event.button > 1) return;
    const anchor = event.target.closest?.("a");
    if (!anchor) return;
    if (anchor.dataset.analyticsSource) {
      send("content_click", { content_id: anchor.dataset.analyticsSource }, true);
    }
  }

  document.addEventListener("click", recordClick);
  document.addEventListener("auxclick", recordClick);
})();
