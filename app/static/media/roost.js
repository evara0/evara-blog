(() => {
  const woods = document.querySelector(".er-woods");
  if (!woods || !window.ResizeObserver || !window.IntersectionObserver) return;
  const find = (q) => woods.querySelector(q);
  const layer = find(".er-flock");
  const motion = matchMedia("(prefers-reduced-motion: reduce)");
  const { sin, cos, PI } = Math;
  let seed = 45;
  function rand() {
    seed = (seed * 16807) % 2147483647;
    return seed / 2147483647;
  }
  function node(tag, parent, attributes = {}) {
    const el = document.createElementNS("http://www.w3.org/2000/svg", tag);
    for (const [k, v] of Object.entries(attributes)) el.setAttribute(k, v);
    parent.append(el);
    return el;
  }
  const path = (parent, d, attrs) => node("path", parent, { d, ...attrs });
  const set = (el, attributes) => {
    for (const [k, v] of Object.entries(attributes)) el.setAttribute(k, v);
  };
  const mix = (a, b, t) => a + (b - a) * t;
  const clamp = (x) => Math.max(0, Math.min(x, 1));
  function smooth(x) {
    x = clamp(x);
    return x * x * (3 - 2 * x);
  }
  const fibres = find("#er-fibres");
  for (let i = 0; i < 660; i++) {
    const x = rand() * 500,
      y = rand() * 900;
    if (i % 5 === 0)
      path(
        fibres,
        "M" +
          x +
          " " +
          y +
          "q" +
          (rand() * 7 - 4) +
          " " +
          (-5 - rand() * 9) +
          " " +
          (rand() * 11 - 6) +
          " " +
          (-6 - rand() * 21),
        {
          stroke: "#8b806e",
          "stroke-width": 0.35 + rand() * 0.7,
          opacity: 0.14 + rand() * 0.28,
          fill: "none",
        },
      );
    else
      node("ellipse", fibres, {
        cx: x,
        cy: y,
        rx: rand() * 1.45,
        ry: 0.4 + rand() * 1.45,
        fill: "#817765",
        opacity: 0.16 + rand() * 0.46,
      });
  }
  function grove(parent, x, y, scale, angle, fade) {
    const g = node("g", parent, {
      transform: "translate(" + x + " " + y + ") rotate(" + angle + ") scale(" + scale + ")",
      opacity: fade,
    });
    for (let i = 0; i < 10; i++) {
      const bend = -84 + i * 18 + rand() * 12,
        ht = 46 + rand() * 89 - Math.abs(bend) / 3;
      const leaf = node("g", g, {
        transform: "rotate(" + bend + ") scale(" + (rand() * 0.55 + 0.62) + " " + ht / 100 + ")",
      });
      const fills = ["#71826b", "#8f9a78", "#abb193", "#577067", "#c7bc8c"];
      path(leaf, "M0 0Q-31-56 0-100Q17-42 0 0Z", {
        fill: fills[i % 5],
        stroke: "#576759",
        "stroke-width": 1.1,
      });
      path(leaf, "M0 0Q-7-50 0-93M-4-42l-8-19M-4-53l8-14M-3-65l-6-11", {
        fill: "none",
        stroke: "#384d41",
        opacity: 0.6,
        "stroke-width": 0.78,
      });
    }
    for (let j = 0; j < 4; j++) {
      const t = -65 + rand() * 108,
        h = 78 + rand() * 90;
      path(g, "M2 0Q-12 " + -h * 0.84 + " " + t + " " + -h, {
        stroke: "#606950",
        fill: "none",
        "stroke-width": 1.45,
      });
      for (let i = 0; i < 5; i++)
        node("ellipse", g, {
          cx: t + rand() * 17 - 8,
          cy: -h + rand() * 17 - 9,
          rx: 3 + rand() * 3,
          ry: 4 + rand() * 3,
          stroke: "#825b3c",
          fill: i % 2 ? "#b76443" : "#ebb775",
          "stroke-width": 1,
        });
    }
  }
  const far = find("#er-far"),
    plants = find("#er-plants");
  [
    [140, 918, 0.68, -9, 0.25],
    [214, 931, 1.38, 1, 0.36],
    [487, 838, 0.84, 4, 0.47],
  ].forEach((p) => grove(far, ...p));
  [
    [462, 949, 1.45, 0, 1],
    [266, 926, 1, -14, 1],
    [355, 938, 0.84, 5, 1],
    [148, 931, 0.55, 3, 0.95],
    [50, 945, 0.52, 36, 0.55],
  ].forEach((p) => grove(plants, ...p));
  for (let i = 0; i < 65; i++)
    node("circle", far, {
      cx: rand() * 460,
      cy: rand() * 840,
      r: 0.5 + rand() * 2.1,
      fill: i % 4 ? "#fffef0" : "#9b7e5e",
      opacity: 0.27 + rand() * 0.51,
    });

  // Perches are in tree coordinates. Feet are pinned in screen space, independently of the torso.
  const sites = [
    [348, 57, 0.28],
    [373, 134, -0.14],
    [346, 209, -0.43],
    [392, 284, 0.33],
    [346, 358, -0.32],
    [399, 434, 0.13],
    [349, 509, -0.24],
    [384, 584, 0.18],
    [348, 660, -0.38],
    [408, 735, 0.3],
    [347, 810, -0.22],
    [176, 273, -0.81],
    [183, 612, -1.14],
  ];
  const birds = [];
  const coarsePointer = matchMedia("(pointer:coarse)");
  let W = 0,
    H = 0,
    treeWidth = 0,
    size = 1,
    now = 0,
    prev = null,
    raf = 0,
    timer = 0,
    visible = false;
  let autoAt = Infinity,
    nextTakeoff = Infinity,
    remaining = 0;
  const randomBetween = (low, high) => mix(low, high, Math.random());
  const ready = (b) => b.mode === "rest" || b.mode === "peek";
  // Coordinates in the supplied drawing, relative to the centre of the thin white body.
  // Shoulder, wrist, broad blade and recurved tip each follow a different phase.
  const profiles = [
    [
      [-13, -5],
      [-25, -12, -40, -28, -58, -42],
      [-79, -58, -92, -65, -99, -85],
      [-105, -101, -110, -126, -106, -134],
      [-104, -136, -102, -129, -100, -125],
      [-93, -109, -69, -92, -53, -76],
      [-37, -59, -31, -22, -13, -5],
    ],
    [
      [4, 7],
      [19, -11, 25, -38, 39, -58],
      [53, -80, 74, -91, 89, -111],
      [96, -123, 98, -143, 101, -141],
      [106, -140, 104, -102, 99, -84],
      [93, -58, 78, -51, 56, -31],
      [39, -17, 19, 2, 4, 7],
    ],
  ];
  const unit = 0.322;
  // Screen projections taken from the supplied group study. The coordinates describe
  // shoulder, wrist, wide section and tip, then two half widths and the visible shade.
  // Upstroke, compression and glide share these contours across consecutive beats.
  const raisedL = [-5, 0, -12, -12, -22, -24, -32, -44, 3.2, 5.4, 0.04];
  const raisedR = [4, 1, 11, -10, 21, -25, 34, -44, 3.3, 5.5, 0.87];
  const closeL = [-3, 0, -5, 12, -5.5, 28, -3.3, 49, 3.2, 4.7, 0.94];
  const closeR = [3, 0, 4.5, 11, 6, 29, 3.5, 50, 3.4, 5, 0];
  const bentL = [-4, 0, -9, -2, -10, 18, -4, 47, 2.9, 4.8, 0.88];
  const bentR = [4, 0, 9, -3, 12, 15, 6, 45, 3, 4.8, 0.02];
  const flatL = [-5, 0, -19, -1, -34, 2, -51, 5, 2.2, 3.9, 0.025];
  const flatR = [5, 0, 20, 0, 36, 1, 51, 14, 2, 3.2, 0.06];
  const poses = [
    [0, [-4, 0, -7, 5, -8, 12, -5, 18, 2.5, 4, 0.4], [4, 0, 6, 5, 7, 12, 6, 18, 3, 4, 0.12]],
    [145, [-5, 0, -11, 1, -13, 11, -10, 22, 2.7, 4, 0.28], [5, 0, 12, 1, 14, 11, 12, 23, 3, 4, 0.1]],
    [
      265,
      [-4, 0, -9, -10, -17, -20, -23, -12, 3.5, 4.7, 0.02],
      [4, 0, 9, -10, 15, -18, 18, -5, 3.3, 4.3, 0.68],
    ],
    [375, [-5, 0, -8, -11, -11, -25, -16, -21, 3, 5, 0.52], [4, 0, 6, -15, 3, -31, 0, -45, 3, 5, 0.03]],
    [
      510,
      [-5, 1, -6, -15, -10, -34, -17, -55, 3.1, 5.1, 0.03],
      [4, 1, 9, -15, 14, -33, 23, -51, 3, 4.8, 0.82],
    ],
    [635, raisedL, raisedR],
    [735, [-4, 0, -19, -6, -35, -13, -51, -15, 3, 4.5, 0.06], [5, 1, 21, -4, 37, -10, 49, -19, 3, 5, 0.74]],
    [805, [-5, 0, -17, 8, -27, 23, -30, 39, 4, 5.2, 0.44], [4, 0, 17, 9, 26, 22, 34, 40, 4, 5, 0.22]],
    [930, closeL, closeR],
    [1000, closeL, closeR],
    [1120, [-4, 0, -10, -1, -7, 8, -3, 24, 3, 4.6, 0.94], [4, 0, 8, -6, 11, 4, 13, 25, 3.2, 4, 0.01]],
    [1240, bentL, bentR],
    [1320, [-4, 0, -15, -6, -23, 11, -26, 39, 3.2, 5, 0.55], [4, 0, 17, -4, 24, 12, 27, 37, 3, 4.6, 0.05]],
    [1450, flatL, flatR],
    [1550, flatL, flatR],
    [1700, raisedL, raisedR],
    [1840, flatL, flatR],
    [1970, closeL, closeR],
    [2130, bentL, bentR],
    [2280, flatL, flatR],
    [2440, raisedL, raisedR],
  ];
  // Limit the time derivatives at reversals to keep the wing from overshooting
  // the narrow gap between the two blades in the hanging pose.
  function sample(keys, time, column) {
    let n = 0;
    while (n < keys.length - 2 && time > keys[n + 1][0]) n++;
    const a = keys[n],
      b = keys[n + 1],
      p = keys[Math.max(0, n - 1)],
      q = keys[Math.min(n + 2, keys.length - 1)];
    const h = b[0] - a[0],
      t = clamp((time - a[0]) / h);
    const slope = (a, b) => (a * b > 0 ? (2 * a * b) / (a + b) : 0);
    return a[column].map((v, j) => {
      const target = b[column][j],
        delta = (target - v) / h;
      const m = slope((v - p[column][j]) / Math.max(1, a[0] - p[0]), delta);
      const k = slope(delta, (q[column][j] - target) / Math.max(1, q[0] - b[0]));
      return mix(v, target, smooth(t)) + h * t * (1 - t) * ((1 - t) * m - t * k);
    });
  }
  function outlineAt(values) {
    const [x, y, wx, wy, bx, by, tx, ty, w, b, tone] = values;
    const normal = (u, v, width) => {
      const len = Math.max(1, Math.hypot(u, v));
      return [(-v * width) / len, (u * width) / len];
    };
    const A = normal(wx - x, wy - y, 1.1),
      B = normal(bx - x, by - y, w),
      C = normal(tx - wx, ty - wy, b);
    const point = (x, y) => x.toFixed(2) + " " + y.toFixed(2);
    function side(sign) {
      const shoulder = [x + sign * A[0], y + sign * A[1]];
      const wrist = [wx + sign * B[0], wy + sign * B[1]];
      const outer = [bx + sign * C[0], by + sign * C[1]];
      return [shoulder, wrist, outer, [tx, ty]];
    }
    function curve(points) {
      let d = "";
      for (let j = 0; j < 3; j++) {
        const u = points[j],
          v = points[j + 1],
          before = points[j - 1] || u,
          after = points[j + 2] || v;
        const h = Math.hypot(v[0] - u[0], v[1] - u[1]);
        function tangent(start, end) {
          const a = end[0] - start[0],
            b = end[1] - start[1],
            r = Math.min(0.16, (h * 0.38) / Math.max(1, Math.hypot(a, b)));
          return [a * r, b * r];
        }
        const c = tangent(before, v),
          e = tangent(u, after);
        d +=
          "C" + point(u[0] + c[0], u[1] + c[1]) + " " + point(v[0] - e[0], v[1] - e[1]) + " " + point(...v);
      }
      return d;
    }
    const leading = side(1),
      rim = "M" + point(...leading[0]) + curve(leading);
    return { rim, d: rim + curve(side(-1).reverse()) + "Z", tone };
  }
  function shadeColor(k) {
    return "rgb(" + [255 - 130 * k, 253 - 122 * k, 250 - 93 * k].map(Math.round).join(",") + ")";
  }
  const liftKeys = [
    //        travel, height, bank, scale, leg angle, leg separation
    [0, [0, 0, 0, 0.78, 1.57, 1]],
    [160, [1, 3, -0.14, 0.83, 1.57, 1]],
    [370, [9, 15, -0.29, 0.94, 1.52, 0.8]],
    [510, [14, 26, -0.12, 1, 1.28, 0.61]],
    [635, [18, 35, -0.06, 1, 1.18, 0.48]],
    [805, [32, 76, 0.04, 1.03, 1.26, 0.28]],
    [950, [51, 119, -0.02, 1, 1.53, 0.17]],
    [1120, [77, 145, -0.46, 0.93, 1.1, 0.11]],
    [1240, [103, 155, -0.12, 0.96, 1.62, 0.12]],
    [1470, [156, 174, -0.04, 0.91, 1.4, 0.18]],
    [1700, [220, 188, 0.14, 0.84, 0.75, 0.43]],
    [1970, [298, 246, 0.08, 0.8, 1.1, 0.3]],
    [2210, [365, 270, 0.22, 0.68, 0.55, 0.38]],
    [2440, [462, 329, 0.1, 0.59, 0.4, 0.6]],
  ];
  function makeBird(index, site, delay) {
    const group = node("g", layer, { "stroke-linejoin": "round", "stroke-linecap": "round" });
    const shade = node("g", group);
    const pressure = node("ellipse", shade, { cx: 0, cy: 5, rx: 10, ry: 2, fill: "#736f62" });
    const shadow = path(shade, "", { fill: "#676f67" });
    const contactShadow = node("g", shade, { fill: "#342d3a" });
    const cast = [path(contactShadow, ""), path(contactShadow, "")];
    node("ellipse", contactShadow, { cx: 0, cy: 0, rx: 9.5, ry: 3 });
    const imprint = node("g", group, { opacity: 0 });
    const blur = path(imprint, "", { fill: "#394c60", opacity: 0.46, filter: "url(#er-penumbra)" });
    const ink = path(imprint, "", { fill: "url(#er-wing-ink)", opacity: 0.79 });
    const edge = path(imprint, "", {
      fill: "#fffef5", stroke: "#817d70", "stroke-width": 0.56, transform: "translate(-1 -1) scale(.62 -.73)",
    });
    const legs = [-1, 1].map(() => {
      const leg = node("g", group);
      const outline = path(leg, "", { fill: "none", stroke: "#464957", "stroke-width": 0.97 });
      const shin = path(leg, "", { fill: "none", stroke: "#eaeaf0", "stroke-width": 0.4 });
      const toe = path(leg, "M0 -1.15Q.65 .8 0 .9Q-.6 1-.55 .4", {
        fill: "none",
        stroke: "#434555",
        "stroke-width": 0.76,
      });
      return { leg, outline, shin, toe };
    });
    const body = node("g", group, { "stroke-width": 0.84, stroke: "#3d4250" });
    const clip = node("clipPath", body, { id: "er-sink-" + index });
    const contactFront = path(clip, "");
    const plumage = node("g", body, { "clip-path": "url(#er-sink-" + index + ")" });
    const wings = [];
    function addWing(i) {
      const group = node("g", plumage);
      const blade = path(group, "", { fill: i ? "#8391aa" : "#fffdfa" });
      const rim = path(group, "", { fill: "none", stroke: "#fffffc", "stroke-width": 0.54 });
      wings.push({ blade, rim });
    }
    addWing(0);
    const core = node("g", plumage);
    path(core, "M-32 -1 Q-13-10 1-9 Q17-8 33-3 Q23 6 5 10 Q-16 10-32-1Z", {
      fill: "#fdfbf9",
      "stroke-width": 2.3,
    });
    path(core, "M-30 -.4 Q-17 4 0 5 Q14 6 29-2 Q18 7 5 10 Q-15 9-30-.4Z", {
      fill: "#8d98af",
      stroke: "none",
    });
    path(core, "M-9 1l1 2 M-6 1l.5 1", { fill: "none", stroke: "#898b99", "stroke-width": 0.95 });
    addWing(1);
    const seam = path(group, "", { stroke: "#81796e", "stroke-width": 1.06, fill: "none" });
    const button = document.createElement("button");
    button.type = "button";
    button.className = "er-hit";

    woods.append(button);
    const b = {
      group,
      shade,
      pressure,
      shadow,
      contactShadow,
      imprint,
      blur,
      ink,
      edge,
      pressureLevel: 0,
      press: null,
      cast,
      legs,
      body,
      contactFront,
      wings,
      core,
      seam,
      button,
      index,
      site,
      mode: "arrive",
      start: delay,
      near: false,
      first: true,
      touch: Math.round(2250 + ((index * 173) % 510)),
      factor: [0.97, 0.68, 0.72, 0.81, 0.64, 0.74, 0.76, 0.67][index],
    };
    button.setAttribute("aria-label", "放飞第" + (index + 1) + "只栖鸟");
    function release() {
      syncTime();
      b.press = null;
      start(b, "leave");
      paint(b);
      find(".er-status").textContent = "第" + (index + 1) + "只鸟飞走了";
      wake();
    }
    button.addEventListener("pointerdown", (event) => {
      if (!event.isPrimary || event.button !== 0 || !ready(b)) return;
      button.setPointerCapture(event.pointerId);
      syncTime();
      b.press = { id: event.pointerId, x: event.clientX, y: event.clientY };
      start(b, "hold");
      paint(b);
      wake();
    });
    function stillInside(event) {
      const rect = button.getBoundingClientRect();
      const { clientX: x, clientY: y } = event;
      if (x < rect.left || x > rect.right || y < rect.top || y > rect.bottom) return false;
      return event.pointerType === "mouse" || Math.hypot(x - b.press.x, y - b.press.y) < 15;
    }
    button.addEventListener("pointermove", (event) => {
      if (event.pointerId === b.press?.id && !stillInside(event)) cancelPress(b);
    });
    button.addEventListener("pointerup", (event) => {
      if (event.pointerId !== b.press?.id) return;
      if (stillInside(event)) release();
      else cancelPress(b);
    });
    for (const type of ["pointercancel", "lostpointercapture"]) {
      button.addEventListener(type, (event) => {
        if (event.pointerId === b.press?.id) cancelPress(b);
      });
    }
    button.addEventListener("contextmenu", (event) => event.preventDefault());
    // Pointer releases are handled above. Retain native keyboard and assistive clicks.
    button.addEventListener("click", (event) => {
      if (!event.detail && ready(b)) release();
    });
    function hint(on) {
      if (b.near === on) return;
      b.near = on;
      if (on && b.mode === "rest" && !motion.matches) {
        syncTime();
        start(b, "peek");
        wake();
      }
    }
    button.addEventListener("pointerenter", (e) => {
      if (e.pointerType === "mouse") hint(true);
    });
    button.addEventListener("pointerleave", () => hint(false));
    button.addEventListener("focus", () => {
      if (button.matches(":focus-visible")) hint(true);
    });
    button.addEventListener("blur", () => hint(false));
    birds.push(b);
  }
  // Six birds settle high, with two stragglers and a clear base to the tree.
  const openingTimeScale = 0.74;
  const openingSites = [4, 2, 12, 11, 1, 6, 0, 3];
  openingSites.forEach((site, i) => makeBird(i, site, (i * 165 + rand() * 57) * openingTimeScale));
  function start(b, mode) {
    b.releaseLevel = b.pressureLevel;
    b.mode = mode;
    b.start = now;
    b.button.dataset.state = mode;
    if (mode === "leave") b.near = false;
    if (mode === "rest") b.first = false;
    b.dirty = true;
  }
  function cancelPress(b) {
    if (!b.press) return;
    b.press = null;
    syncTime();
    start(b, "rest");
    paint(b);
    wake();
  }
  function moveSite(b) {
    // A bird keeps its destination reserved until it has left the tree.
    const free = sites.map((_, i) => i).filter((i) => !birds.some((a) => a.site === i));
    if (free.length) b.site = free[Math.floor(Math.random() * free.length)];
  }
  function planNext() {
    autoAt = now + randomBetween(10000, 30000);
  }
  function launchBatch() {
    if (now >= autoAt) {
      remaining = Math.random() < 0.5 ? 2 : 3;
      nextTakeoff = now;
      planNext();
    }
    if (!remaining || now < nextTakeoff) return;
    const pool = birds.filter((b) => b.mode === "rest" && !b.near && document.activeElement !== b.button);
    if (pool.length) {
      start(pool[Math.floor(Math.random() * pool.length)], "leave");
      remaining--;
    }
    nextTakeoff = remaining ? now + randomBetween(450, 950) : Infinity;
  }
  function draw(b, px, py, z, pose) {
    const { x, y, angle, scale, spread, flap, bank, brace, reach, foot, seal, sink, opacity } = pose;
    const c = cos(angle),
      s = sin(angle);
    const line = 0.24;
    set(b.group, { transform: "translate(" + px + " " + py + ") scale(" + z + ")", opacity });
    set(b.body, {
      transform: "translate(" + x + " " + y + ") rotate(" + (angle * 180) / PI + ") scale(" + scale + ")",
    });
    // The moving line of contact buries the body first and the tips last.
    const front = mix(88, 6, seal) - 40 * sink;
    const launch = pose.keyTime != null;
    const returnBeat = pose.returnBeat || 0;
    const lift = launch ? pose.keyTime : 0;
    const boundary = -10 + smooth(lift / 190) * 69;
    set(b.contactFront, {
      d: launch
        ? "M-95 -95H95V" + boundary + "H-95Z"
        : "M-92 -93H92V" +
          (front + 9) +
          " L18 " +
          (front + 6) +
          " Q1 " +
          (front - 6) +
          " -18 " +
          (front + 6) +
          " L-92 " +
          (front + 9) +
          "Z",
    });
    set(b.shade, { opacity: launch ? 1 : reach * (1 - sink) });
    set(b.contactShadow, {
      opacity: launch ? 0.66 * smooth(lift / 215) * (1 - smooth((lift - 410) / 380)) : 0,
      transform:
        "translate(" +
        (x * 0.54 + 5) +
        " " +
        (y * 0.21 + 6 + lift * 0.018) +
        ") rotate(-18) scale(" +
        scale * 0.68 +
        " " +
        -scale * 0.51 +
        ")",
    });
    set(b.pressure, { opacity: 0.28 * foot, rx: 10 - 4 * seal, ry: 1.25 + seal });
    set(b.shadow, {
      d: "M-3 7 Q-19-9-15-27 Q-3-19 0-21 Q9-24 17-28 Q18-7 3 7Z",
      opacity: launch ? 0 : (0.07 + 0.18 * seal) * foot,
      transform:
        "translate(" +
        x * 0.25 +
        " " +
        (5 + y * 0.27) +
        ") scale(" +
        (1.07 - 0.49 * seal) +
        " " +
        (1.18 - 0.54 * seal) +
        ")",
    });
    // The free ends follow the flight path, swing down and cross as the bird brakes.
    const landing = b.mode === "arrive";
    const hang = pose.hang || 0;
    const drag = landing ? PI - 0.26 + 0.13 * sin(flap * 0.37) : 0.36 + 0.11 * sin(flap * 0.42);
    const direction = pose.legAngle ?? mix(drag, PI * 0.5, hang);
    const parted = pose.separation ?? 1 - 0.82 * returnBeat;
    const pin = smooth(reach);
    for (let i = 0; i < 2; i++) {
      const side = i ? 1 : -1,
        leg = b.legs[i];
      const hipX = x + (side * 1.42 * c - 2.25 * s) * scale,
        hipY = y + (side * 1.42 * s + 2.25 * c) * scale;
      const extension = smooth((reach - 0.07 * i) / (i ? 0.93 : 0.91));
      const length =
        (launch ? 47 + smooth((lift - 700) / 280) * 7 : mix(38 - side * 2.7, 53, returnBeat)) * scale;
      const lateral = -side * (2.3 + 0.55 * sin(flap * 0.25)) * scale;
      const swingX = mix(x, hipX + lateral * sin(direction), parted) + length * cos(direction);
      const swingY = mix(y, hipY - lateral * cos(direction), parted) + length * sin(direction);
      const fixed = extension === 1;
      const tx = fixed ? -side * 2.5 : mix(swingX, -side * 2.5, extension);
      const ty = fixed ? 4 - side * 1.7 : mix(swingY, 4 - side * 1.7, extension);
      const loose = (1 - pin) * scale;
      const bow = loose * (1 - hang) * (6.7 + 1.4 * sin(flap * 0.37)) * (landing ? 1 : -1) * parted;
      const curl = side * loose * (hang * 3.35 + 0.85) * parted;
      const d =
        "M" +
        hipX +
        " " +
        hipY +
        " C" +
        (mix(hipX, tx, 0.32) + curl - bow * 0.29) +
        " " +
        (mix(hipY, ty, 0.33) + bow * 0.84 + 1.1 * pin) +
        " " +
        (mix(hipX, tx, 0.67) - curl - bow * 0.28) +
        " " +
        (mix(hipY, ty, 0.72) + bow + 1.2 * pin) +
        " " +
        tx +
        " " +
        ty;
      set(leg.leg, { opacity: landing || launch ? 1 - smooth((seal - 0.46) / 0.5) : 0 });
      set(leg.outline, { d, "stroke-width": launch ? 1.19 - parted * 0.24 : 0.97 });
      set(leg.shin, { d, opacity: 0.64 * parted });
      set(leg.toe, {
        transform:
          "translate(" +
          tx +
          " " +
          ty +
          ") rotate(" +
          (fixed ? side * 11 : (direction * 180) / PI - 90) +
          ")",
      });
    }
    // Integrate the rotated segments of the wing axis. Each section keeps its width
    // normal to that axis, so a delayed wrist bends the silhouette without stretching it.
    const raised = pose.raised || 0;
    const opened = spread * (1 - brace);
    const tuck = 1 - spread;
    const fade = 1 - 0.45 * sink;
    for (let i = 0; i < 2; i++) {
      const side = i ? 1 : -1,
        wing = b.wings[i];
      if (launch) {
        const { d, rim, tone } = outlineAt(sample(poses, lift, i + 1));
        set(wing.blade, { d, fill: shadeColor(tone), "fill-opacity": 1, "stroke-opacity": 1 });
        set(wing.rim, { d: rim, opacity: 0.33 * tone });
        set(b.cast[i], { d });
        continue;
      }
      const profile = profiles[i];
      const [baseX, baseY] = profile[0];
      const tip = profile[3],
        axisX = tip[4] - baseX,
        axisY = tip[5] - baseY;
      const length = Math.hypot(axisX, axisY);
      const u = axisX / length,
        v = axisY / length;
      const rootX = baseX * unit * (1 - 0.63 * tuck),
        rootY = baseY * unit * (1 - 0.42 * tuck);
      const yaw = opened * (1 - raised);
      const far = side * bank;
      const roll = flap + side * 0.09;
      const span = unit * (1 - tuck * 0.63) * (1 - yaw * (0.135 + 0.14 * far));
      const cross = unit * (1 - tuck * 0.41) * (1 - yaw * (0.27 - 0.2 * cos(roll - 0.41)));
      const chain = [[rootX, rootY]];
      const count = 16;
      const segment = (span * length) / count;
      for (let j = 0; j <= count; j++) {
        const fraction = j / count;
        const wave = roll - 0.94 * fraction ** 1.7;
        const sweep = 1.01 - 0.84 * cos(wave) + 0.11 * sin(2 * wave) + far * 0.23;
        const bend = sin(flap - 0.87) * 0.095 * fraction * (1 - raised);
        const angle = side * (yaw * sweep - 0.28 * tuck + spread * bend + brace * 0.035);
        const co = cos(angle),
          si = sin(angle);
        const dx = u * co - v * si,
          dy = v * co + u * si;
        const a = chain[j];
        a.push(dx, dy);
        chain.push([a[0] + segment * dx, a[1] + segment * dy]);
      }
      function point(X, Y) {
        const ax = X - baseX,
          ay = Y - baseY;
        const along = ((ax * u + ay * v) * count) / length;
        const index = Math.max(0, Math.min(count, Math.floor(along)));
        const [cx, cy, dx, dy] = chain[index];
        const width = (ay * u - ax * v) * cross;
        const offset = (along - index) * segment;
        return (cx + dx * offset - dy * width).toFixed(3) + " " + (cy + dy * offset + dx * width).toFixed(3);
      }
      let d = "M" + point(baseX, baseY),
        rim = "";
      for (let j = 1; j < profile.length; j++) {
        const p = profile[j];
        d += "C" + point(p[0], p[1]) + " " + point(p[2], p[3]) + " " + point(p[4], p[5]);
        if (j === 3) rim = d;
      }
      let fill = i ? "#8391aa" : "#fffdfa";
      if (returnBeat > 0) {
        // The keyed stroke and the hovering outline both use six cubic segments.
        // Align the winding so that leading and trailing edges never cross.
        const stroke = outlineAt(sample(poses, pose.strokeTime, i + 1));
        const coords = (s) => s.match(/-?[0-9]+(?:[.][0-9]+)?/g).map(Number);
        const hovering = coords(d),
          target = coords(stroke.d);
        const reverse = [];
        for (let j = target.length - 2; j >= 0; j -= 2) reverse.push(target[j], target[j + 1]);
        const points = hovering.map((v, k) => mix(v, reverse[k], returnBeat).toFixed(2));
        rim = "M" + points.slice(0, 2).join(" ") + "C" + points.slice(2, 20).join(" ");
        d = rim + "C" + points.slice(20).join(" ");
        fill = shadeColor(mix(i ? 0.96 : 0, stroke.tone, returnBeat));
      }
      set(wing.blade, { d: d + "Z", fill, "fill-opacity": fade, "stroke-opacity": fade });
      set(wing.rim, { d: rim, opacity: fade * (i ? 0.96 : 0.44) * (1 - 0.9 * returnBeat) });
    }
    set(b.core, {
      opacity: launch ? smooth(lift / 135) : 1 - smooth(sink * 1.8),
      transform: "scale(" + unit * (1 - 0.58 * seal) + " " + unit * (1 - 0.4 * seal) + ")",
    });
    set(b.seam, {
      d: "M-8 15 Q-5 10-4 1 Q-3-9 5-19M-2 3Q5-2 6-8 M-3 5 Q-14 -3 -11 -14 Q-5 -10 -3 -2",
      transform: "rotate(" + sites[b.site][2] * 55 + ") scale(" + (b.index % 2 ? -1 : 1) + " 1)",
      opacity: line * (launch ? 1 - smooth(lift / 145) : smooth(sink * 2)),
    });
    drawImprint(b, lift);
  }
  // Fold the downstroke back onto the bark, then let the moving cast shadow take over.
  function drawImprint(b, lift) {
    const level = b.pressureLevel;
    if (!level) {
      if (b.imprint.getAttribute("opacity") !== "0") {
        set(b.imprint, { opacity: 0 });
        b.body.removeAttribute("opacity");
      }
      return;
    }
    const turn = smooth((lift - 40) / 240);
    const time = mix(867, 805, level);
    const d = outlineAt(sample(poses, time, 1)).d + outlineAt(sample(poses, time, 2)).d;
    const transform = "scale(" + (1.08 - 0.22 * turn) + " " + (-0.97 + 0.2 * turn) + ")";
    set(b.imprint, {
      opacity: level,
      transform: "translate(0 " + (3 - 2 * level) + ") rotate(" + sites[b.site][2] * 53 + ") scale(" + (0.65 + 0.35 * level) + ")",
    });
    set(b.blur, { d, transform });
    set(b.ink, { d, transform });
    set(b.edge, { d, opacity: 0.95 * (1 - turn) });
    set(b.seam, { opacity: 0.24 * (1 - level) });
    set(b.body, { opacity: 1 - level * (1 - turn) });
  }
  function paint(b, force = false) {
    if (!force && !b.dirty && b.mode === "rest") return;
    let elapsed = now - b.start;
    const reduced = motion.matches;
    if (reduced && ["arrive", "peek"].includes(b.mode)) start(b, "rest");
    if (b.mode === "peek" && elapsed >= 660) start(b, "rest");
    if (b.mode === "arrive" && elapsed < 0) {
      b.button.style.visibility = "hidden";
      b.button.dataset.state = "incoming";
      b.group.setAttribute("opacity", "0");
      return;
    }
    if (b.mode === "leave" && elapsed >= (reduced ? 330 : 2440)) {
      moveSite(b);
      start(b, "gone");
      elapsed = 0;
    }
    if (b.mode === "gone" && elapsed >= (reduced ? 700 : 1080)) {
      start(b, reduced ? "rest" : "arrive");
      elapsed = 0;
    }
    const touch = b.touch;
    // Speed up only the initial approach. Resume normal time at foot contact.
    if (b.mode === "arrive" && b.first) {
      const contact = touch * openingTimeScale;
      elapsed = elapsed < contact ? elapsed / openingTimeScale : touch + (elapsed - contact);
    }
    const time = elapsed - touch;
    if (b.mode === "arrive" && time >= 1120) start(b, "rest");
    const site = sites[b.site],
      px = W - ((500 - site[0]) * treeWidth) / 500,
      py = (site[1] * H) / 900;
    const z = size * b.factor;
    const restAngle = site[2];
    const pose = {
      x: 0,
      y: 0,
      angle: restAngle,
      scale: 0.93,
      spread: 0,
      flap: 0,
      bank: 0,
      brace: 0,
      reach: 0,
      foot: 0,
      seal: 1,
      sink: 1,
      opacity: 1,
    };
    if (b.mode === "hold") {
      b.pressureLevel = reduced ? 1 : 0.24 + 0.76 * smooth(elapsed / 340);
    } else if (b.mode === "leave" && b.releaseLevel > 0) {
      // Even a short tap gets a visible wing before the cast shadow appears.
      b.pressureLevel = reduced
        ? b.releaseLevel
        : mix(b.releaseLevel, 1, smooth(elapsed / 105)) * (1 - smooth((elapsed - 115) / 300));
    } else {
      b.pressureLevel = 0;
    }
    if (b.mode === "arrive") {
      const t = clamp(elapsed / touch),
        p = 1 - (1 - t) ** 1.27;
      const fromRight = [1, 4, 7].includes(b.index);
      const startX = fromRight ? W + 12 : W * (0.07 + 0.055 * (b.index % 4));
      const startY = (0.03 + (0.935 * site[1]) / 900) * H;
      const wave = [0.01, -0.012, 0.022, -0.009, 0, -0.021, 0.024, 0.01, -0.01, -0.015, 0.025, -0.012, 0.012][
        b.site
      ];
      const approach = smooth((time + 700) / 660);
      const lock = smooth((time + 45) / 85);
      // After contact the bird pitches back against its feet. Acceleration peaks late.
      const recoil = smooth(time / 250);
      const pull = clamp((time - 370) / 270);
      const snap = pull ** 3 * (4 - 3 * pull);
      const settle = smooth((time - 548) / 240);
      const suction = smooth((time - 625) / 445);
      const hover = b.index === 0 ? smooth((elapsed - 430) / 420) * (1 - smooth((elapsed - 1080) / 400)) : 0;
      const beatTime = Math.min(elapsed, touch);
      pose.flap = beatTime * 0.0116 + 1.73 * b.index + 0.6 * sin(beatTime * 0.005);
      pose.hang = Math.max(hover, smooth((time + 890) / 550));
      const pass = elapsed - (touch - 2590);
      pose.returnBeat = smooth((pass - 1010) / 190) * (1 - smooth((pass - 1900) / 220));
      pose.strokeTime = mix(635, 1700, clamp((pass - 1150) / 815));
      pose.hang = mix(pose.hang, 0.97, pose.returnBeat);
      pose.raised = Math.max(hover, recoil, pose.returnBeat);
      const arch = sin(PI * p);
      const offset = (fromRight ? -0.034 : 0.05) * W * sin(2 * PI * p) * arch;
      pose.x = (mix((startX - px) / z, -18, p) - offset / z - 4 * recoil) * (1 - snap);
      const liftRoom = Math.min(1, py / (87 * z));
      pose.y =
        (mix((startY - py) / z, -31 * liftRoom, p) +
          ((wave * H) / z) * arch -
          4 * recoil -
          3.1 * cos(pose.flap) * (1 - approach) * (1 - hover)) *
        (1 - snap);
      pose.reach = clamp((time + 520) / 520);
      pose.foot = lock;
      const turn = fromRight ? -1 : 1;
      pose.angle = mix(
        mix(turn * (0.08 + 0.28 * sin(p * PI * 2)) * (1 - hover), -0.16 - 0.19 * recoil, approach),
        restAngle,
        snap,
      );
      pose.angle = mix(
        pose.angle,
        turn * (0.035 + 0.22 * Math.exp(-(((pose.strokeTime - 1120) / 115) ** 2))),
        pose.returnBeat,
      );
      pose.legAngle = mix(fromRight ? 0.34 : PI - 0.34, PI / 2, pose.hang);
      pose.bank = 0.86 * cos(2 * PI * p) * (1 - approach) * (1 - hover);
      pose.scale = (0.67 + 0.33 * smooth(t / 0.58) + 0.21 * hover) * (1 + 0.04 * recoil - 0.11 * settle);
      pose.spread = 1 - settle;
      pose.brace = 0.28 * approach + 0.72 * recoil;
      pose.seal = snap;
      pose.sink = suction;
      pose.opacity = smooth(t / 0.11);
    } else if (b.mode === "leave") {
      if (reduced) {
        pose.opacity = 1 - clamp(elapsed / 330);
      } else {
        const [travel, height, tilt, scale, legAngle, separation] = sample(liftKeys, elapsed, 1);
        const peel = smooth(elapsed / 480),
          release = smooth((elapsed - 570) / 160);
        const widthFactor = Math.min(1, W / (490 * z));
        const up = Math.min(1, Math.max(0.27, (py / z - 50) / 300));
        pose.keyTime = elapsed;
        pose.x = -Math.min(travel, 19) - Math.max(0, travel - 19) * widthFactor;
        pose.y = -Math.min(height, 36) - Math.max(0, height - 36) * up;
        pose.angle = tilt + restAngle * (1 - peel);
        pose.scale = scale;
        pose.reach = 1 - release;
        pose.foot = 1 - release;
        pose.sink = 1 - smooth(elapsed / 235);
        pose.seal = 1 - peel;
        pose.legAngle = legAngle;
        pose.separation = separation;
        pose.hang = 1 - separation;
        pose.opacity = 1 - smooth((elapsed - 2140) / 300);
      }
    } else if (b.mode === "gone") {
      pose.opacity = 0;
    } else if (b.mode === "peek") {
      const p = clamp(elapsed / 660),
        lift = sin(PI * p) ** 2;
      pose.sink = 1 - lift * 0.49;
      pose.spread = lift * 0.17;
      pose.seal = 1 - 0.45 * lift;
      pose.angle += 0.12 * lift * sin(4 * PI * p);
      pose.flap = p * PI * 4;
      pose.x = -1.5 * lift;
      pose.y = -lift;
    }
    b.button.style.left = px + "px";
    b.button.style.top = py + "px";
    const hit = coarsePointer.matches ? Math.min(44, (H * 73) / 900) : Math.min(39, Math.max(28, z * 40));
    b.button.style.width = hit + "px";
    b.button.style.height = hit + "px";
    b.button.style.visibility = ready(b) || b.press ? "visible" : "hidden";
    b.button.dataset.state = b.mode;
    b.button.dataset.site = b.site;
    b.dirty = false;
    draw(b, px, py, z, pose);
  }
  // Active time excludes hidden tabs and offscreen trees, including idle waits.
  function syncTime() {
    const stamp = performance.now();
    if (prev !== null) now += Math.max(0, stamp - prev);
    prev = visible && !document.hidden ? stamp : null;
  }
  function tick() {
    raf = 0;
    syncTime();
    if (prev === null) return;
    if (!motion.matches) launchBatch();
    for (const b of birds) paint(b);
    if (!motion.matches && !Number.isFinite(autoAt) && birds.every((b) => !b.first)) planNext();
    if (birds.some((b) => b.mode !== "rest" && !(b.press && b.pressureLevel === 1))) raf = requestAnimationFrame(tick);
    else if (!motion.matches) timer = setTimeout(wake, Math.max(0, Math.min(autoAt, nextTakeoff) - now));
  }
  function wake() {
    clearTimeout(timer);
    syncTime();
    if (prev === null) {
      cancelAnimationFrame(raf);
      raf = 0;
      return;
    }
    if (!raf) raf = requestAnimationFrame(tick);
  }
  function resize() {
    W = woods.clientWidth;
    H = woods.clientHeight;
    treeWidth = woods.firstElementChild.getBoundingClientRect().width;
    size = Math.max(0.64, Math.min(1.32, W / 437, H / 710));
    if (W > 0 && H > 0) {
      layer.setAttribute("viewBox", "0 0 " + W + " " + H);
      birds.forEach((b) => paint(b, true));
    }
  }
  resize();
  const observer = new ResizeObserver(resize);
  observer.observe(woods);
  observer.observe(woods.firstElementChild);
  coarsePointer.addEventListener("change", resize);
  new IntersectionObserver(([entry]) => {
    visible = entry.isIntersecting;
    if (!visible) birds.forEach(cancelPress);
    wake();
  }).observe(woods);
  window.addEventListener("blur", () => birds.forEach(cancelPress));
  document.addEventListener("visibilitychange", () => {
    if (document.hidden) birds.forEach(cancelPress);
    wake();
  });
  motion.addEventListener("change", () => {
    birds.forEach(cancelPress);
    remaining = 0;
    autoAt = nextTakeoff = Infinity;
    if (motion.matches) for (const b of birds) start(b, "rest");
    resize();
    wake();
  });
})();
