// Unit tests for the House Clerk index check line on /status (lib/domain/clerk.ts, lib/copy-clerk.ts). The line's
// contract is in docs/house-clerk-direct.md; absent or malformed must read as "not checked", never as "nothing missing".
import { test } from "node:test";
import assert from "node:assert/strict";
import { readClerkCheck } from "../src/lib/domain/clerk.ts";
import { CLERK_CHECK } from "../src/lib/copy-clerk.ts";

const LINE = {
  as_of: "2026-12-09", grace_days: 7, years: [2015, 2014, 2026], dataset_snapshot: "b8cf257b", clerk_ptrs: 7762,
  in_dataset: 7762, dataset_status: { failed: 1, ok: 7761 }, failed: ["8217394"], missing_count: 0,
  missing_doc_ids: [], missing_by_year: {}, pending_count: 0, undated_ptrs: 0, not_in_index_count: 716,
  not_in_index_by_year: { 2014: 675, 2015: 41 }, latest_filed: { clerk_ptrs: "2026-12-03", dataset_house: "2026-12-03" },
  sources: [{ url: "https://disclosures-clerk.house.gov/public_disc/financial-pdfs/2026FD.zip", retrieved: "t", sha256: "s" }],
};
const meta = (line) => ({ reports: { hf_trades: {}, ...(line === undefined ? {} : { clerk_index: line }) } });

test("reads the contract's line, years in order", () => {
  assert.deepEqual(readClerkCheck(meta(LINE)), {
    asOf: "2026-12-09", graceDays: 7, years: [2014, 2015, 2026], clerkPtrs: 7762, inDataset: 7762, failed: ["8217394"],
    missingCount: 0, missingDocIds: [], pendingCount: 0, latestClerk: "2026-12-03", latestDataset: "2026-12-03",
  });
});

test("absent or malformed reads as not checked", () => {
  assert.equal(readClerkCheck({}), null);
  assert.equal(readClerkCheck(meta(undefined)), null);
  assert.equal(readClerkCheck(meta(null)), null);
  for (const [k, v] of [["clerk_ptrs", "7762"], ["missing_count", -1], ["missing_count", undefined], ["failed", "8217394"],
    ["years", []], ["as_of", "yesterday"], ["missing_doc_ids", [1]], ["grace_days", 1.5], ["missing_doc_ids", ["1"]]]) {
    assert.equal(readClerkCheck(meta({ ...LINE, [k]: v })), null, `${k}=${JSON.stringify(v)}`);
  }
});

test("an unreadable latest date shows as none, not as a made-up date", () => {
  const c = readClerkCheck(meta({ ...LINE, latest_filed: { clerk_ptrs: "soon", dataset_house: null } }));
  assert.equal(c.latestClerk, null);
  assert.equal(CLERK_CHECK.latestBoth(c.latestClerk, c.latestDataset), "Clerk none · dataset none");
  assert.equal(CLERK_CHECK.latestBoth("2026-12-03", "2026-12-01"), "Clerk 3 Dec 2026 · dataset 1 Dec 2026");
});

test("copy: year range, grace period and the cut DocID list", () => {
  assert.equal(CLERK_CHECK.listed([2014, 2026]), "Reports the Clerk lists (2014–2026)");
  assert.equal(CLERK_CHECK.listed([2025]), "Reports the Clerk lists (2025)");
  assert.match(CLERK_CHECK.missing(7), /7 or more days before the check, or undated/);
  assert.equal(readClerkCheck(meta({ ...LINE, missing_count: 3, missing_doc_ids: [] })), null);
  assert.equal(readClerkCheck(meta({ ...LINE, missing_count: 300, missing_doc_ids: ["1", "2"] })).missingCount, 300);
  assert.equal(CLERK_CHECK.moreDocs(100, 1234), "First 100 of 1,234.");
  assert.match(CLERK_CHECK.note, /not the trades inside them/);
});
