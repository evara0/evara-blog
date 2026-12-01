const assert = require("node:assert/strict");
const { readFileSync } = require("node:fs");
const { join } = require("node:path");
const { test } = require("node:test");
const { runInNewContext } = require("node:vm");

const source = readFileSync(join(__dirname, "../app/static/analytics.js"), "utf8");

test("reports opens, source clicks and cumulative visible time without changing navigation", () => {
  const sent = [];
  const events = new Map();
  const article = {
    id: "valid-slug",
    classList: { contains: selector => selector === "journal-article" },
  };
  let heartbeat;
  let now = 0;
  const document = {
    visibilityState: "visible",
    currentScript: { dataset: { view: "view", token: "token", endpoint: "/api/analytics/events" } },
    addEventListener: (name, handler) => events.set(name, handler),
    getElementById: id => id === article.id ? article : null,
  };
  runInNewContext(source, {
    document,
    window: {
      addEventListener: (name, handler) => events.set(name, handler),
      setInterval: (callback, period) => {
        assert.equal(period, 15_000);
        heartbeat = callback;
      },
      crypto: require("node:crypto").webcrypto,
    },
    location: { hash: "#valid-slug" },
    performance: { now: () => now },
    fetch: (url, options) => {
      sent.push({ url, transport: "fetch", ...JSON.parse(options.body) });
      return Promise.resolve();
    },
    navigator: {
      sendBeacon: (url, body) => {
        sent.push({ url, transport: "beacon", ...JSON.parse(body) });
        return true;
      },
    },
  });
  assert.equal(sent[0].kind, "content_open");
  assert.equal(sent[0].content_id, "valid-slug");
  const directoryClick = { hash: "#valid-slug", dataset: {}, closest: () => true };
  events.get("click")({ button: 0, target: { closest: () => directoryClick } });
  assert.equal(sent[1].kind, "content_open");
  const mediaLink = { dataset: { analyticsSource: "media" } };
  events.get("auxclick")({ button: 1, target: { closest: () => mediaLink } });
  assert.equal(sent[2].kind, "content_click");
  assert.equal(sent[2].content_id, "media");

  now = 15_000;
  heartbeat();
  now = 20_000;
  document.visibilityState = "hidden";
  events.get("visibilitychange")();
  heartbeat();
  now = 140_000;
  document.visibilityState = "visible";
  events.get("visibilitychange")();
  now = 150_000;
  events.get("pagehide")();

  const duration = sent.filter(item => item.kind === "visible_time");
  assert.deepEqual(duration.map(item => item.visible_ms), [15_000, 20_000, 30_000]);
  assert.deepEqual(duration.map(item => item.transport), ["fetch", "beacon", "beacon"]);
  assert.ok(sent.every(item => item.url === "/api/analytics/events" && item.view_id === "view"));
  assert.equal(new Set(sent.map(item => item.id)).size, sent.length);
});
