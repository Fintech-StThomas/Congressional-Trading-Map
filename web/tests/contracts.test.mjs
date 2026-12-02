// Federal contract awards in "Around this trade" (src/lib/domain/contracts.ts): context only, never a flag. Coverage
// decides the wording: "not shown" without a reviewed contractor record, "no award" only inside a covered window.
import { test } from "node:test";
import assert from "node:assert/strict";
import { awardsNear, awardUrl, contractState } from "../src/lib/domain/contracts.ts";
import { AROUND } from "../src/lib/copy-flags.ts";

const A = (id, date) => ({ id, piid: "P", date, amount: 2e7, agency: "Department of Defense", subagency: "Navy", description: "ships", recipient: "A CORP" });

test("state: undated, unlisted, outside and covered", () => {
  const cov = [["2012-07-01", "2026-09-03"]];
  assert.equal(contractState(cov, null), "undated");
  assert.equal(contractState(undefined, "2020-03-01"), "unlisted");
  assert.equal(contractState(cov, "2020-03-01"), "covered");
  assert.equal(contractState(cov, "2026-08-20"), "outside", "window runs past the reported span");
  assert.equal(contractState([["2012-07-01", "2019-12-31"], ["2021-01-01", "2026-09-03"]], "2020-01-15"), "outside");
});

test("awards within 30 days either side, by date, with offsets", () => {
  const got = awardsNear([A("c", "2020-03-31"), A("a", "2020-01-01"), A("b", "2020-02-01")], "2020-03-01");
  assert.deepEqual(got.map((x) => [x.id, x.offset]), [["b", -29], ["c", 30]]);
  assert.deepEqual(awardsNear(undefined, "2020-03-01"), []);
  assert.deepEqual(awardsNear([A("a", "2020-03-01")], null), []);
});

test("award link and neutral wording", () => {
  assert.equal(awardUrl("CONT_AWD_X/1"), "https://www.usaspending.gov/award/CONT_AWD_X%2F1");
  const text = Object.values(AROUND).filter((v) => typeof v === "string" && /contract/i.test(v)).join(" ");
  assert.match(text, /not a review flag/);
  assert.doesNotMatch(text, /suspicious|corrupt|insider|red flag/i);
});
