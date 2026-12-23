const assert = require("node:assert/strict");
const { readFileSync } = require("node:fs");
const { join } = require("node:path");
const { test } = require("node:test");
const { runInNewContext } = require("node:vm");

const source = readFileSync(join(__dirname, "../app/static/media/roost.js"), "utf8");

// Drive the actual event handlers and SVG renderer with a controllable clock.
function scene(reduced = false) {
  let now = 0, frame, due;
  const buttons = [], shadows = [];
  function element() {
    const listeners = {}, attrs = {};
    return {
      style: {}, dataset: {},
      addEventListener(type, fn) { listeners[type] = fn; },
      send(type, data = {}) {
        listeners[type]?.({ pointerType: "touch", pointerId: 1, isPrimary: true,
          button: 0, clientX: 22, clientY: 22, ...data });
      },
      getBoundingClientRect: () => ({ left: 0, right: 44, top: 0, bottom: 44, width: 44 }),
      setPointerCapture() {},
      setAttribute(key, value) { attrs[key] = String(value); },
      getAttribute(key) { return attrs[key]; },
      removeAttribute(key) { delete attrs[key]; },
      append(child) {
        if (child.className === "er-hit") buttons.push(child);
        if (child.getAttribute("fill") === "url(#er-wing-ink)") shadows.push(this);
      },
    };
  }
  const woods = { ...element(), firstElementChild: element(), querySelector: element,
    clientWidth: 200, clientHeight: 844 };
  const document = { ...element(), querySelector: () => woods, createElementNS: element, createElement: element };
  class ResizeObserver { observe() {} }
  class IntersectionObserver {
    constructor(fn) { this.fn = fn; }
    observe() { this.fn([{ isIntersecting: true }]); }
  }
  const window = { ...element(), ResizeObserver, IntersectionObserver };
  runInNewContext(source, {
    window, document, ResizeObserver, IntersectionObserver,
    matchMedia: () => ({ ...element(), matches: reduced }),
    performance: { now: () => now },
    requestAnimationFrame(fn) { frame = fn; return 1; },
    cancelAnimationFrame() { frame = null; },
    setTimeout(fn, delay) { due = now + delay; return 2; },
    clearTimeout() { due = undefined; },
  });
  function advance(time) {
    now = time;
    const fn = frame;
    frame = null;
    fn?.();
  }
  advance(4200);
  return { buttons, document, advance, due: () => due, opacity: () => Number(shadows[0].getAttribute("opacity")) };
}

test("holding one bird keeps it perched until release and leaves the batch deadline intact", () => {
  const s = scene();
  const [bird] = s.buttons;
  const deadline = s.due();
  assert.ok(deadline >= 14200 && deadline <= 34200);
  bird.send("pointerdown");
  s.advance(4600);
  assert.equal(s.opacity(), 1);
  assert.equal(s.due(), deadline);
  bird.send("pointerup");
  bird.send("lostpointercapture");
  bird.send("click", { detail: 1 });
  assert.equal(bird.dataset.state, "leave");
  assert.equal(s.buttons.filter(b => b.dataset.state === "leave").length, 1);
  s.advance(5050);
  assert.equal(s.opacity(), 0);
});

test("a canceled pointer cannot launch the bird, and a fresh short tap still works", () => {
  const s = scene();
  const [bird] = s.buttons;
  for (const action of ["pointermove", "pointercancel", "lostpointercapture", "visibilitychange"]) {
    bird.send("pointerdown");
    if (action === "visibilitychange") {
      s.document.hidden = true;
      s.document.send(action);
      s.document.hidden = false;
      s.document.send(action);
    } else bird.send(action, { clientX: 80 });
    bird.send("pointerup");
    bird.send("click", { detail: 1 });
    assert.equal(bird.dataset.state, "rest");
    assert.equal(s.opacity(), 0);
  }
  bird.send("pointerdown");
  bird.send("pointerup");
  s.advance(4310);
  assert.equal(s.opacity(), 1);
  assert.equal(bird.dataset.state, "leave");
});

test("reduced motion keeps the pressed silhouette static and native activation available", () => {
  const s = scene(true);
  const [bird] = s.buttons;
  bird.send("pointerdown");
  assert.equal(s.opacity(), 1);
  s.advance(5000);
  assert.equal(s.opacity(), 1);
  bird.send("pointercancel");
  bird.send("click", { detail: 0 });
  assert.equal(bird.dataset.state, "leave");
  assert.equal(s.due(), undefined);
});
