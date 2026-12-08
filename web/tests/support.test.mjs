// Unit tests for the running-costs switch (lib/domain/support.ts) and its wording (lib/copy-support.ts).
import { test } from "node:test";
import assert from "node:assert/strict";
import { supportUrl } from "../src/lib/domain/support.ts";
import { SUPPORT } from "../src/lib/copy-support.ts";

test("only a plain https address switches the page on", () => {
  assert.equal(supportUrl(undefined), null);
  assert.equal(supportUrl(""), null);
  assert.equal(supportUrl("not a url"), null);
  assert.equal(supportUrl("http://example.org/give"), null);
  assert.equal(supportUrl("javascript:alert(1)"), null);
  assert.equal(supportUrl("https://user:pw@example.org/"), null);
  assert.equal(supportUrl(" https://example.org/give "), "https://example.org/give");
});

test("the wording promises that money changes nothing and never claims there are no donations", () => {
  assert.match(SUPPORT.rules.join(" "), /never changes what the site shows/);
  assert.match(SUPPORT.fundingOpen, /nothing on its data pages asks for money/);
  assert.doesNotMatch(SUPPORT.fundingOpen, /no donations/);
});

test("the reader-facing wording states no hosting plan, price or date that could go stale", () => {
  const text = [SUPPORT.description, SUPPORT.fundingOpen, SUPPORT.intro, ...SUPPORT.rules].join(" ");
  assert.doesNotMatch(text, /free plan|today|currently|this year|\$|\d/i);
});
