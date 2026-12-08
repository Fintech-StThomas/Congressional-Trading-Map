// Smoke test for the running-costs switch against the built site: /about's "Running costs" line and /about/costs exist
// together or not at all. Which half runs depends on the build: CI builds without PT_SUPPORT_URL, so CI only ever
// checks the switched-off half (no line, /about/costs answers 404). The switched-on half (noindex page, https link)
// runs only against a build made with PT_SUPPORT_URL set, by hand; the address check itself is unit-tested in
// support.test.mjs. Uses BASE_URL when set, otherwise starts `next start` on a free port the system picks, so it
// cannot take a port another smoke file is using.
import { test, before, after } from "node:test";
import assert from "node:assert/strict";
import { spawn } from "node:child_process";
import net from "node:net";

let base = process.env.BASE_URL;
let server;

async function freePort() {
  const probe = net.createServer();
  await new Promise((resolve, reject) => probe.listen(0, "127.0.0.1", resolve).on("error", reject));
  const { port } = probe.address();
  await new Promise((resolve) => probe.close(resolve));
  return port;
}

before(async () => {
  if (base) return;
  const port = await freePort();
  base = `http://127.0.0.1:${port}`;
  server = spawn("npx", ["next", "start", "-p", String(port)], { stdio: "ignore", cwd: new URL("..", import.meta.url).pathname, detached: true });
  let ready = false;
  for (let i = 0; i < 80 && !ready; i++) {
    try { ready = (await fetch(base)).ok; } catch {}
    if (!ready) await new Promise((r) => setTimeout(r, 250));
  }
  assert.ok(ready, `built Next site unavailable at ${base}; run npm run build first`);
});

after(() => {
  if (server?.pid) try { process.kill(-server.pid); } catch {}
});

test("the running-costs page and its /about line exist together or not at all", async (t) => {
  const about = await (await fetch(base + "/about")).text();
  const costs = await fetch(base + "/about/costs");
  const hasLine = about.includes('href="/about/costs"');
  if (!hasLine) {
    t.diagnostic("switched-off build: checked that the line and the page are both absent");
    assert.equal(costs.status, 404, "no link configured: the page must not exist");
    assert.doesNotMatch(about, /Running costs/);
    return;
  }
  t.diagnostic("switched-on build: checked the page, its noindex tag and its https link");
  assert.equal(costs.status, 200);
  const html = await costs.text();
  assert.match(html, /<meta name="robots" content="noindex, nofollow"/);
  assert.match(html, /<a href="https:\/\/[^"]+"[^>]*data-testid="support-link"/);
});
