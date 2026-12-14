const carousel = document.querySelector(".articles-carousel");

if (carousel) {
  const visual = carousel.querySelector(".articles-visual");
  const track = visual.querySelector(".articles-track");
  const cards = [...track.querySelectorAll(".article-card")];
  const index = [...carousel.querySelectorAll(".articles-index ol button")];
  const indexList = carousel.querySelector(".articles-index ol");
  const counter = carousel.querySelector(".articles-count");
  const status = carousel.querySelector(".articles-status");
  const dial = carousel.querySelector(".article-dial");
  const slider = carousel.querySelector(".article-ruler");
  const ruler = slider?.querySelector("input");
  const directoryToggle = carousel.querySelector(".directory-toggle");
  const pageCount = carousel.querySelector(".articles-page-count");
  const wide = matchMedia("(min-width: 901px)");
  const total = cards.length;
  let selected = 0;

  const dialLabels = dial.querySelector(".dial-labels");
  const rulerLabels = slider?.querySelector(".ruler-ends");
  for (let position = 0; position < total; position += 1) {
    const number = String(position + 1).padStart(2, "0");
    if (total <= 12) {
      const mark = document.createElement("span");
      const angle = 2 * Math.PI * position / total - Math.PI / 2;
      mark.dataset.position = position;
      mark.textContent = number;
      mark.style.left = `${50 + 59 * Math.cos(angle)}%`;
      mark.style.top = `${50 + 59 * Math.sin(angle)}%`;
      dialLabels.append(mark);
    }
    if (rulerLabels && (total <= 8 || position === 0 || position === total - 1)) {
      const label = document.createElement("span");
      label.dataset.position = position;
      label.textContent = number;
      label.style.top = (100 * position / (total - 1)) + "%";
      rulerLabels.append(label);
    }
  }

  function sizeTrack() {
    visual.style.setProperty("--track-height", track.offsetHeight + "px");
  }

  const resize = new ResizeObserver(sizeTrack);

  function select(requested, announce = true) {
    const next = (requested + total) % total;
    const direction = Math.sign(requested - selected);
    const readingLinkFocused = cards[selected].contains(document.activeElement);
    if (next !== selected) {
      resize.unobserve(cards[selected]);
      track.style.setProperty("--entry-offset", 12 * direction + "px");
    }
    selected = next;

    cards.forEach((card, position) => {
      let offset = (position - selected + total) % total;
      if (offset > total / 2 || (offset === total / 2 && direction < 0)) {
        offset -= total;
      }

      const current = offset === 0;
      card.classList.toggle("is-before", offset === -1);
      card.classList.toggle("is-after", offset === 1);
      card.classList.toggle("is-selected", current);
      card.inert = !current;
      index[position].setAttribute("aria-pressed", String(current));
    });

    resize.observe(cards[selected]);
    sizeTrack();
    counter.textContent = `${String(selected + 1).padStart(2, "0")} / ${String(total).padStart(2, "0")}`;
    if (pageCount) pageCount.textContent = counter.textContent;
    dial.style.setProperty("--dial-angle", `${selected * 360 / total - 90}deg`);
    dial.setAttribute("aria-valuenow", String(selected + 1));
    dial.setAttribute("aria-valuetext", cards[selected].querySelector("h2").textContent);
    if (ruler) {
      ruler.value = String(selected);
      ruler.setAttribute("aria-valuetext", dial.getAttribute("aria-valuetext"));
      slider.style.setProperty("--ruler-position", (100 * selected / (total - 1)) + "%");
    }
    for (const label of carousel.querySelectorAll(".dial-labels [data-position], .ruler-ends [data-position]")) {
      label.classList.toggle("is-current", Number(label.dataset.position) === selected);
    }
    if (readingLinkFocused) cards[selected].querySelector(".article-read").focus({ preventScroll: true });
    if (!announce) return;

    if (!wide.matches || total > 8) {
      const selectedButton = index[selected].getBoundingClientRect();
      const list = indexList.getBoundingClientRect();
      if (selectedButton.bottom > list.bottom) {
        indexList.scrollTop += selectedButton.bottom - list.bottom;
      } else if (selectedButton.top < list.top) {
        indexList.scrollTop -= list.top - selectedButton.top;
      }
    }
    status.textContent = `第 ${selected + 1} 篇，共 ${total} 篇 · ${cards[selected].querySelector("h2").textContent}`;
  }

  index.forEach((button, position) => {
    button.addEventListener("click", () => select(position));
  });

  function selectFromRuler(event) {
    const { top, height } = ruler.getBoundingClientRect();
    const thumbSize = parseFloat(getComputedStyle(slider).getPropertyValue("--thumb-size"));
    const fraction = (event.clientY - top - thumbSize / 2) / (height - thumbSize);
    select(Math.round(Math.max(0, Math.min(1, fraction)) * (total - 1)));
  }

  ruler?.addEventListener("pointerdown", (event) => {
    if (!event.isPrimary || event.button !== 0) return;
    event.preventDefault();
    ruler.setPointerCapture(event.pointerId);
    selectFromRuler(event);
  });
  ruler?.addEventListener("pointermove", (event) => {
    if (ruler.hasPointerCapture(event.pointerId)) selectFromRuler(event);
  });
  ruler?.addEventListener("input", () => select(Number(ruler.value)));
  ruler?.addEventListener("keydown", (event) => {
    event.stopPropagation();
    const step = { ArrowUp: -1, ArrowDown: 1, ArrowLeft: -1, ArrowRight: 1 }[event.key];
    if (!step) return;
    event.preventDefault();
    select(Math.max(0, Math.min(total - 1, selected + step)));
  });
  directoryToggle.addEventListener("click", () => {
    const open = directoryToggle.getAttribute("aria-expanded") !== "true";
    directoryToggle.setAttribute("aria-expanded", String(open));
    directoryToggle.textContent = open ? "目录 ⌃" : "目录 ⌄";
  });

  function selectFromPointer(event) {
    const rect = dial.getBoundingClientRect();
    const angle = Math.atan2(event.clientY - rect.top - rect.height / 2, event.clientX - rect.left - rect.width / 2);
    const turns = ((angle + Math.PI / 2) / (2 * Math.PI) + 1) % 1;
    select(Math.round(turns * total) % total);
  }
  if (total > 1) {
    dial.addEventListener("pointerdown", (event) => {
      if (!event.isPrimary || event.button !== 0) return;
      dial.setPointerCapture(event.pointerId);
      selectFromPointer(event);
      event.preventDefault();
    });
    dial.addEventListener("pointermove", (event) => {
      if (dial.hasPointerCapture(event.pointerId)) selectFromPointer(event);
    });
    dial.addEventListener("pointerup", (event) => {
      if (dial.hasPointerCapture(event.pointerId)) dial.releasePointerCapture(event.pointerId);
    });
  }

  for (const button of carousel.querySelectorAll("[data-step]")) {
    button.addEventListener("click", () => select(selected + Number(button.dataset.step)));
  }

  if (total > 1) {
    carousel.addEventListener("keydown", (event) => {
      if (event.altKey || event.ctrlKey || event.metaKey || event.shiftKey) return;

      const step = { ArrowLeft: -1, ArrowUp: -1, ArrowRight: 1, ArrowDown: 1 }[event.key];
      if (step !== -1 && step !== 1) return;

      event.preventDefault();
      const fromIndex = index.includes(event.target);
      select(selected + step);
      if (fromIndex) index[selected].focus();
    });

    let wheelDistance = 0;
    let lastWheelTime = -Infinity;
    let lastWheelTurn = -Infinity;
    track.addEventListener("wheel", (event) => {
      if (!wide.matches || event.ctrlKey || !event.cancelable) return;

      const delta = Math.abs(event.deltaY) >= Math.abs(event.deltaX) ? event.deltaY : event.deltaX;
      if (!delta) return;

      event.preventDefault();
      const now = performance.now();
      if (now - lastWheelTime > 160 || Math.sign(wheelDistance) !== Math.sign(delta)) {
        wheelDistance = 0;
      }
      lastWheelTime = now;
      if (now - lastWheelTurn < 380) return;

      const unit = event.deltaMode === 1 ? 16 : event.deltaMode === 2 ? track.clientHeight : 1;
      wheelDistance += delta * unit;
      if (Math.abs(wheelDistance) < 44) return;

      select(selected + Math.sign(wheelDistance));
      lastWheelTurn = now;
      wheelDistance = 0;
    }, { passive: false });

    let touch;
    track.addEventListener("pointerdown", (event) => {
      if (wide.matches || event.pointerType !== "touch" || !event.isPrimary || event.target.closest("a")) return;

      touch = { id: event.pointerId, x: event.clientX, y: event.clientY };
      track.setPointerCapture(event.pointerId);
    });
    track.addEventListener("pointerup", (event) => {
      if (touch?.id !== event.pointerId) return;

      const horizontal = event.clientX - touch.x;
      const vertical = event.clientY - touch.y;
      touch = undefined;
      if (Math.abs(vertical) >= 38 && Math.abs(vertical) > 1.4 * Math.abs(horizontal)) {
        select(selected + (vertical < 0 ? 1 : -1));
      }
    });
    track.addEventListener("lostpointercapture", () => { touch = undefined; });
  }

  carousel.hidden = false;
  select(0, false);
  document.querySelector(".articles-fallback").hidden = true;
}
