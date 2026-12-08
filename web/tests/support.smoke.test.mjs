// Smoke tests for the running-costs switch against the built site: with PT_SUPPORT_URL unset at build (CI, the default)
// /about has no "Running costs" line and /about/costs answers 404; with it set, the line leads to a noindex page whose
// link is the configured address. Uses BASE_URL when set, otherwise starts `next start` on port 3132.
import { test, before, after } from "node:test";
import assert from "node:assert/strict";
import { spawn } from "node:child_process";

let base = process.env.BASE_URL;
let server;

before(async () => {
  if (!base) {
    base = "http://localhost:3132";
    server = spawn("npx", ["next", "start", "-p", "3132"], { stdio: "ignore", cwd: new URL("..", import.meta.url).pathname, detached: true });
    for (let i = 0; i < 60; i++) {
      try { if ((await fetch(base)).ok) break; } catch {}
      await new Promise((r) => setTimeout(r, 500));
    }
  }
});

after(() => {
  if (server?.pid) try { process.kill(-server.pid); } catch {}
});

test("the running-costs page and its /about line exist together or not at all", async () => {
  const about = await (await fetch(base + "/about")).text();
  const costs = await fetch(base + "/about/costs");
  const hasLine = about.includes('href="/about/costs"');
  if (!hasLine) {
    assert.equal(costs.status, 404, "no link configured: the page must not exist");
    assert.doesNotMatch(about, /Running costs/);
    return;
  }
  assert.equal(costs.status, 200);
  const html = await costs.text();
  assert.match(html, /<meta name="robots" content="noindex, nofollow"/);
  assert.match(html, /<a href="https:\/\/[^"]+"[^>]*data-testid="support-link"/);
});
