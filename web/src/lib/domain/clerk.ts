// Reads meta.json.reports.clerk_index, the House Clerk index check's summary (contract: docs/house-clerk-direct.md,
// "Report line for meta.json"). Absent or malformed means "not checked in this build", never "nothing missing".
import type { Meta } from "../types.ts";

export type ClerkCheck = {
  asOf: string;
  graceDays: number;
  years: number[];
  clerkPtrs: number;
  inDataset: number;
  failed: string[];
  missingCount: number;
  missingDocIds: string[];
  pendingCount: number;
  latestClerk: string | null;
  latestDataset: string | null;
};

const num = (v: unknown): v is number => typeof v === "number" && Number.isInteger(v) && v >= 0;
const strs = (v: unknown): v is string[] => Array.isArray(v) && v.every((x) => typeof x === "string");
const day = (v: unknown): string | null => (typeof v === "string" && /^\d{4}-\d{2}-\d{2}$/.test(v) ? v : null);

/** The check's summary from this build's meta.json, or null when it did not run or its shape is not the contract's. */
export function readClerkCheck(meta: Meta): ClerkCheck | null {
  const reports = (meta as Record<string, unknown>).reports as Record<string, unknown> | undefined;
  const l = reports?.clerk_index as Record<string, unknown> | undefined;
  if (!l || typeof l !== "object") return null;
  const asOf = day(l.as_of);
  const years = Array.isArray(l.years) && l.years.length > 0 && l.years.every(num) ? (l.years as number[]) : null;
  if (!asOf || !years || !num(l.grace_days) || !num(l.clerk_ptrs) || !num(l.in_dataset) || !num(l.missing_count)
    || !num(l.pending_count) || !strs(l.failed) || !strs(l.missing_doc_ids)) return null;
  // the list is the first DocIDs of the missing ones: never longer than the count, never empty when the count is not
  if (l.missing_doc_ids.length > l.missing_count || (l.missing_count > 0 && l.missing_doc_ids.length === 0)) return null;
  const latest = (l.latest_filed ?? {}) as Record<string, unknown>;
  return {
    asOf, graceDays: l.grace_days, years: [...years].sort((a, b) => a - b), clerkPtrs: l.clerk_ptrs,
    inDataset: l.in_dataset, failed: l.failed, missingCount: l.missing_count, missingDocIds: l.missing_doc_ids,
    pendingCount: l.pending_count, latestClerk: day(latest.clerk_ptrs), latestDataset: day(latest.dataset_house),
  };
}
