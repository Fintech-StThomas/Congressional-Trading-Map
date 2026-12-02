// Federal contract awards beside a trade (OrgFile.contract_awards; docs/federal-contracts.md): the awards signed within
// 30 days either side of the trade date and what the data lets the page say. Context only, never a review flag. An
// org file without `contract_coverage` means the company has no reviewed contractor record: "not shown", never "no
// contracts"; "no award" only when the whole window lies inside a coverage span. Pure; tests/contracts.test.mjs loads it.
import type { ContractAward } from "../types.ts";
import { addDays } from "./secevents.ts";
import { dayDiff } from "./flags.ts";

export const CONTRACT_WINDOW_DAYS = 30;

export type ContractState = "undated" | "unlisted" | "outside" | "covered";

/** What the coverage lets the page say about one trade's window. */
export function contractState(coverage: [string, string][] | null | undefined, tradeDate: string | null): ContractState {
  if (!tradeDate) return "undated";
  if (!coverage) return "unlisted";
  const from = addDays(tradeDate, -CONTRACT_WINDOW_DAYS), to = addDays(tradeDate, CONTRACT_WINDOW_DAYS);
  return coverage.some(([s, e]) => s <= from && to <= e) ? "covered" : "outside";
}

/** Awards signed within the window, by date, each with its offset in days from the trade (negative = before). */
export function awardsNear(awards: ContractAward[] | null | undefined, tradeDate: string | null, days = CONTRACT_WINDOW_DAYS): (ContractAward & { offset: number })[] {
  if (!awards || !tradeDate) return [];
  return awards
    .map((a) => ({ ...a, offset: dayDiff(tradeDate, a.date) }))
    .filter((a): a is ContractAward & { offset: number } => a.offset != null && Math.abs(a.offset) <= days)
    .sort((a, b) => a.date.localeCompare(b.date) || a.id.localeCompare(b.id));
}

/** The award's page on USAspending.gov. */
export function awardUrl(id: string): string {
  return `https://www.usaspending.gov/award/${encodeURIComponent(id)}`;
}
