// Copy for the House Clerk index check on /status (app/status/page.tsx; reader: lib/domain/clerk.ts).
import { count, date } from "./format.ts";

export const CLERK_CHECK = {
  heading: "Check against the House Clerk’s filing lists",
  note: "Each update compares the House Clerk’s yearly lists of periodic transaction reports with the House filings in the trades dataset this build used, by document number. It compares lists of filings, not the trades inside them. A gap is reported here; it never stops an update.",
  notChecked: "Not checked in this build.",
  listed: (years: number[]) => `Reports the Clerk lists (${years[0] === years[years.length - 1] ? years[0] : `${years[0]}–${years[years.length - 1]}`})`,
  inDataset: "In the dataset",
  notRead: "In the dataset, but its trades could not be read",
  missing: (graceDays: number) => `Missing from the dataset (filed ${graceDays} or more days before the check, or undated)`,
  pending: (graceDays: number) => `Filed fewer than ${graceDays} days before the check, not in the dataset yet`,
  latest: "Latest filing date",
  latestBoth: (clerk: string | null, dataset: string | null) =>
    `Clerk ${clerk ? date(clerk) : "none"} · dataset ${dataset ? date(dataset) : "none"}`,
  checked: "Checked",
  docs: "Document numbers",
  moreDocs: (shown: number, total: number) => `First ${count(shown)} of ${count(total)}.`,
} as const;
