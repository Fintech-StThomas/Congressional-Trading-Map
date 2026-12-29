<!-- Findings from reading the House Clerk's disclosure files directly, and what they mean for "direct-source" plans. -->
# House Clerk filings, read directly

Checked 2026-12-06 UTC (the evening of 2026-12-05 in America/Chicago) in a cloud session, with a generic User-Agent
and no key. Two kinds of statement are kept apart below:

- **Report figures** are fields of `pipeline/build/clerk_index.json`, written by the command in the next paragraph.
  Anyone can rerun it; the field name is given beside each figure.
- **Session observations** are single requests made by hand that day. No script in this repository repeats them, so
  they are leads, not measurements.

**Command.** `python -m pipeline.clerk_index [--years 2014 ... 2026] [--hf-root DIR]` downloads the yearly index ZIPs
(cached under `pipeline/.cache/clerk/`; the current year refreshed daily, past years weekly), compares every PTR with
the House filings of the cached trades dataset snapshot by DocID, writes the report and prints one line. Run by
hand it writes no plug-in file and fails nothing; the daily job runs the same check as the `clerk_index` stage (below). `--hf-root` takes a snapshot directory holding
`data/political_filings/*.parquet`. The report's `sources` field records each ZIP's address, retrieval time and
SHA-256.

## What the Clerk publishes

- **A yearly index ZIP** at `https://disclosures-clerk.house.gov/public_disc/financial-pdfs/<year>FD.zip`. It holds
  `<year>FD.xml` and a tab-separated copy. Each `<Member>` row has Prefix, Last, First, Suffix, FilingType, StateDst,
  Year, FilingDate (M/D/YYYY) and DocID; periodic transaction reports (PTRs) carry FilingType `P`.
- **PTR PDFs** at `https://disclosures-clerk.house.gov/public_disc/ptr-pdfs/<year>/<DocID>.pdf`. Session observation,
  two files from the 2025 index: `20032062.pdf` has a text layer, and `pdftotext -layout` prints a table (owner, asset
  with ticker and asset-type code, transaction type, dates, amount range); `8220747.pdf` has no text layer (the same
  command prints nothing), so it would need OCR or a person. Two files say nothing about how many PTRs are of each
  kind.
- **Terms.** Session observation: the disclosure search page (`/FinancialDisclosure`) and the files above were served
  without a click-through. The page's "Terms of Service" link opens a PDF listing members' terms in office, not usage
  terms. This is not a legal reading. The statutory limit applies in any case: 5 U.S.C. 13107(c), no commercial use
  other than by news media, no solicitation (STATUS.md, settled decisions). The Senate eFD site is different:
  `docs/SOURCE-EXPANSION.md` 3.1 records that it asks a visitor to accept terms and says not to script that.

## The dataset lists every PTR in the Clerk's indexes

Run 2026-12-06 UTC: `python -m pipeline.clerk_index --hf-root <dir>`, where `<dir>` is named after the dataset
revision `b8cf257b332e996b9e1b4906cffecf3090ea71ea` (austin-starks/congressional-stock-trades) and holds that
revision's `data/political_filings/*.parquet`, downloaded from
`https://huggingface.co/datasets/austin-starks/congressional-stock-trades/resolve/<revision>/data/political_filings/<year>-00000-of-00001.parquet`
for 2012 to 2026.

| | Count | Report field |
|---|---|---|
| Rows in the Clerk's indexes 2014 to 2026, all filing types | 33,537 | `clerk_rows` |
| PTRs among them | 7,762 | `clerk_ptrs` |
| of those, in the dataset | 7,762 (7,761 extracted, 1 failed: DocID 8217394) | `in_dataset`, `dataset_status`, `failed` |
| missing from the dataset; pending (filed fewer than 7 days before the check) | 0; 0 | `missing`, `pending` |
| Latest PTR filing date in the indexes; latest House filing date in the dataset | 2026-12-03; 2026-12-03 | `latest_filed` |
| House filings in the dataset | 8,478 | `dataset_house.filings` |
| of those, dated 2014 to 2026 with no row of any type in those indexes | 716 (2014: 675, 2015: 41) | `not_in_index`, `not_in_index_by_year` |

Rows and PTRs per index (`index_years`):

| Index | 2014 | 2015 | 2016 | 2017 | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Rows | 11 | 2,297 | 2,704 | 3,488 | 3,443 | 3,636 | 2,930 | 2,718 | 2,749 | 2,388 | 2,303 | 2,978 | 1,892 |
| PTRs | 0 | 728 | 765 | 801 | 830 | 683 | 733 | 680 | 624 | 460 | 451 | 515 | 492 |

**The 716.** The dataset holds 675 House filings dated 2014 and 41 dated 2015 whose DocIDs are in none of the indexes
read. The 2014 index lists no PTRs at all, which accounts for the 675. Why the 41 from 2015 are absent from an index
that lists 728 PTRs is not known; their DocIDs are in `not_in_index`. Session observation: the Clerk served a PDF for
one of the 2014 DocIDs (`ptr-pdfs/2014/20000022.pdf`, HTTP 200, `application/pdf`). Nothing here shows the 716 to be
errors in the dataset or in the index; they are leads for a person to check.

**Limits of the check.**

- It compares lists of filings, not their contents: it says nothing about whether the trades inside a filing were
  extracted correctly.
- It was run once, on one snapshot. A dataset that matches today can fall behind later; that is what a repeated check
  would be for.
- A filing is not always listed in the index of the year it was filed. Reading a subset of years can therefore show
  dataset filings as "not in index" when another year's index lists them: on 2026-12-06, `--years 2025` alone
  reported 8 (`not_in_index`), and the whole range reported none for 2025. Read the whole range. Since 2026-12-29 the
  check also reads the index of the year before the first year compared (`lookup_years`; 2013 for the daily job;
  `--lookup-years` to choose others), only to look up DocIDs for `not_in_index`: its PTRs are not compared and add
  nothing to `clerk_ptrs`, `missing` or `pending`. One year back does not cover every case: on the 2026-12-28
  snapshot, of 13 dataset filings dated 2020 that the 2020 index does not list, 12 are in the 2019 index. A lookup
  index that cannot be read is left out and named in the report's `lookup_failed`; the line is still written.

## Rerun 2026-12-29: the gaps of 2026-12-09 traced

The first daily-job line (build of 2026-12-09) reported 5 missing PTRs, 7 pending, 1 failed and 8 dataset filings
dated 2014 with no index row. The line of the build of 2026-12-28 (dataset revision
`122fac0bf0c5c8681a345a6876f25c37fbcd2456`; the 2026 index retrieved 2026-12-28, the earlier ones 2026-12-24) and a
hand rerun of the changed command on that revision's filings (downloaded by revision; the report names the local
directory, not the revision), with indexes retrieved 2026-12-29 UTC, give:

| | 2026-12-09 line | 2026-12-28 line | Rerun with `lookup_years` [2013] | Report field |
|---|---|---|---|---|
| Clerk PTRs; in the dataset | 8,487; 8,475 | 8,514; 8,514 | 8,514; 8,514 | `clerk_ptrs`, `in_dataset` |
| Missing; pending | 5; 7 | 0; 0 | 0; 0 | `missing`, `pending` |
| Failed extraction | 8217394 | 8217394 | 8217394 | `failed` |
| Dataset filings with no index row | 8 (2014) | 8 (2014) | 0 | `not_in_index` |

- **The 5 missing** (DocIDs 9116426 to 9116430, filed 2026-11-23 and 2026-11-30) are in the dataset at the
  2026-12-28 revision, extracted: the dataset caught up. The line does not carry pending DocIDs, so the 7 pending
  cannot be named; the later line reports 0 missing and 0 pending. Nothing here says when each filing arrived.
- **The 8 from 2014** are House PTRs filed between 2014-04-07 and 2014-12-03 that the Clerk lists in its 2013 index
  (`2013FD.zip`, retrieved 2026-12-29 UTC); the dataset's own `sourceUrl` for each points to `ptr-pdfs/2013/`. They
  were reported because the check did not read the 2013 index, not because either side lacks them. Hence
  `lookup_years`. The 2014 index now lists 708 PTRs (`index_years`), where it listed none on 2026-12-06, and 667 of
  the 675 dataset filings dated 2014 are in it: that fits the fall from 675 to 8, which the 2026-12-09 line already
  shows (that line has no `index_years`, so when the index changed is not known). The same index lists all 41
  filings dated 2015 that the 2015 index does not, which answers the question left open above.
- **The 1 failed** is DocID 8217394, a scanned 7-page PTR filed 2020-07-17 (image pages, no text layer). The dataset's
  `failureReason` says that one reading of the filed pages lists more transactions than the OCR text holds rows on pages
  6 and 7 (90 against 17, and 74 against 32); it extracted 0 rows. No trade from this filing is on the site. Only the
  dataset's maintainer can re-extract it; the project could ask, or a person could enter its rows from the PDF under a
  reviewed process. Neither is decided.

**What this changes.** An earlier suggestion in the chat brainstorm was to rebuild House trades from the Clerk's files
to be fresher and more complete than the dataset. On this snapshot the dataset lists every PTR the indexes list, up
to the same filing date, so a rebuild would add a second extraction to maintain and, on this measurement, no filings.
The Clerk's index is more useful as an **independent check** that the dataset still lists every filing the Clerk does.

## Report line for `meta.json`

Defined 2026-12-08 (America/Chicago), before any job wrote it. The owner approved, on 2026-12-09, running the check in
the daily job and showing its result on `/status`. Both are built: the `clerk_index` stage (`pipeline/run.py`, after
`holdings_publish`) writes this line with `clerk_index.meta_line`, and `/status` reads it (`web/src/lib/domain/clerk.ts`);
the daily job runs it from its first run after this branch merges. The key in `meta.json.reports` is `clerk_index` (`docs/data-dictionary.md`, type `Meta`).

```ts
// meta.json.reports.clerk_index: a summary of pipeline/build/clerk_index.json from the same build. Absent when the
// check did not run; a reader treats absence as "not checked", never as "nothing missing".
type ClerkIndexLine = {
  as_of: string;                   // YYYY-MM-DD, report field as_of (a generation time under Meta's rule)
  grace_days: number;              // grace_days
  years: number[];                 // index years compared: years
  lookup_years: number[];          // index years read only to look up not_in_index DocIDs: lookup_years
  dataset_snapshot: string;        // dataset revision directory name: dataset_snapshot
  clerk_ptrs: number;              // clerk_ptrs
  in_dataset: number;              // in_dataset
  dataset_status: { [status: string]: number };      // dataset_status
  failed: string[];                // DocIDs: failed
  missing_count: number;           // length of missing
  missing_doc_ids: string[];       // DocIDs of missing, sorted, at most 100 (missing_count gives the total)
  missing_by_year: { [year: string]: number };       // missing_by_year ("undated" for a PTR with no filing date)
  pending_count: number;           // length of pending
  undated_ptrs: number;            // undated_ptrs
  not_in_index_count: number;      // length of not_in_index
  not_in_index_by_year: { [year: string]: number };  // not_in_index_by_year
  latest_filed: { clerk_ptrs: string | null; dataset_house: string | null };   // latest_filed
  sources: { url: string; retrieved: string; sha256: string }[];  // sources, one per index ZIP read (lookup ones last)
};
```

Rules for the line:

- **Report only** (owner decision 2026-12-08): no count in it fails the validator, blocks a publish or changes any
  other file. A failed or skipped check leaves the key out; it never stops the build.
- **Same meaning as the report.** Each field is the report field named beside it, or that field's length, with one
  exception: `missing_doc_ids` is the `doc_id` of each row of `missing`, in the report's order (DocIDs sorted as text),
  cut to the first 100. No field is computed any other way.
- **Nothing that names a person or a seat.** Besides counts, index years and the grace period, the line carries the
  dataset's extraction-status names, DocIDs, dates, the dataset snapshot's name and the index ZIPs' addresses and
  hashes. It never carries a name, a state-district or a member id taken from the index (see the next section). Each
  `missing` row's `state_district`, the full `not_in_index` list and the report's top-level `dataset_house` block
  (identity counts and the DocIDs with no member id) stay in the report file, which is not published.
  `latest_filed.dataset_house`, a single date, is in the line.

## Attribution: do not use names or districts

The index has no bioguide id. A tempting rule is "the member who held StateDst on FilingDate". Two cases in the 2025
index show it gives the wrong person. Sources: the index rows (`2025FD.xml`, DocIDs below) and the terms in
congress-legislators `legislators-current.json` and `legislators-historical.json`, both read 2026-12-06 UTC.

- Kathy Manning (M001135) served NC06 until 2025-01-03. Her PTRs 20026638 (filed 2025-01-27) and 20029046
  (2025-04-21) are listed under NC06, whose member on those dates was Addison McDowell (M001240).
- Rich McCormick (M001218) has served GA07 since 2025-01-03. His PTRs 20030699 (2025-09-17), 20032255 (2025-10-09)
  and 20033610 (2025-12-09) are listed under GA06, the district he served until 2025-01-03, whose member on those
  dates was Lucy McBath (M001208).

Only a name comparison would catch these, and project rules forbid names as a matching method.

The dataset carries its own attribution, which the build already uses (`pipeline/trades.py`, `memberId`). Of its 8,478 House filings, `identitySource` is
`legislators` for 8,475, `override` for 1 and `non_member` for 2; those 2 (DocIDs 8218652 and 8219483) have no
`memberId` (`dataset_house.by_identity_source`, `dataset_house.without_member_id`). For the five filings above the
snapshot's `memberId` is M001135 and M001218 respectively. So any direct use of Clerk files should take the member from the dataset by DocID
where the dataset gives one, or from a human-reviewed crosswalk, and never from the index's name or district. A filing
with no `memberId` stays unattributed.

## Next steps

1. Done (owner approval 2026-12-09): the daily job's `clerk_index` stage checks every index year from 2014 against the
   snapshot the `trades` stage read (the revision in `sources/hf_trades.json`, never another cached one) and adds the
   line above to `meta.json`; a failure leaves the line out. A gap is only reported, never blocks a publish (owner
   decision 2026-12-08), because the trades dataset is outside the team's control.
2. Done: `/status` shows the line's counts, the latest filing date on each side and any failed or missing DocIDs, and
   "Not checked in this build" when the line is absent or malformed. It does not show `not_in_index`.
3. Optional, later: compare a sample of text-layer PTR PDFs row by row with the dataset's extracted rows
   (`docs/validation/` holds human spot-checks; this would be an automated companion, not a replacement).
