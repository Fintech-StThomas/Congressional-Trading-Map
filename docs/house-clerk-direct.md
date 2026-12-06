<!-- Findings from reading the House Clerk's disclosure files directly, and what they mean for "direct-source" plans. -->
# House Clerk filings, read directly

Checked 2026-12-06 in a cloud session, with a generic User-Agent and no key. Everything below was observed in a
request made that day unless marked otherwise.

**Command.** `python -m pipeline.clerk_index [--years 2014 ... 2026] [--hf-root DIR]` downloads the yearly index ZIPs
(cached under `pipeline/.cache/clerk/`; the current year refreshed daily, past years weekly), compares every PTR with
the House filings of the cached trades dataset snapshot by DocID, writes `pipeline/build/clerk_index.json` (missing,
pending within 7 days, failed extractions, dataset-only DocIDs) and prints one line. It is not a stage, writes no
plug-in file and fails nothing. `--hf-root` takes a snapshot directory holding `data/political_filings/*.parquet`.

## What the Clerk publishes

- **A yearly index ZIP** at `https://disclosures-clerk.house.gov/public_disc/financial-pdfs/<year>FD.zip`. It holds
  `<year>FD.xml` and a tab-separated copy. Each `<Member>` row has Prefix, Last, First, Suffix, FilingType,
  StateDst, Year, FilingDate (M/D/YYYY) and DocID. 2025: 2,978 rows, of which 515 PTRs (FilingType `P`). The ZIP
  for 2025 was 107,535 bytes.
- **PTR PDFs** at `https://disclosures-clerk.house.gov/public_disc/ptr-pdfs/<year>/<DocID>.pdf`. Of the 515 PTRs in
  2025, 449 have 8-digit DocIDs and 66 have 7-digit DocIDs. One of each was sampled: the 8-digit one (20032062) was
  filed electronically and `pdftotext -layout` gives a readable table (owner, asset with ticker and asset-type code,
  transaction type, dates, amount range); the 7-digit one (8220747) was a scan with no text layer (needs OCR or a
  person). That the two DocID lengths always mean electronic and scanned is a guess from two files, not a finding.
- **No click-through terms** seen on the House disclosure pages fetched (the search page and the files above). The PDF linked as "Terms of Service" is a list of members' terms in
  office, not usage terms. The statutory limit still applies: 5 U.S.C. 13107(c), no commercial use other than by news
  media, no solicitation (STATUS.md, settled decisions). The Senate eFD site is different: it requires accepting terms
  and `docs/SOURCE-EXPANSION.md` 3.1 says not to scrape it without an owner and counsel decision.

## The dataset already covers the Clerk's PTRs

Run 2026-12-06: `python -m pipeline.clerk_index --hf-root <dir>`, where `<dir>` is named after the dataset revision
`b8cf257b332e996b9e1b4906cffecf3090ea71ea` (austin-starks/congressional-stock-trades) and holds that revision's
`data/political_filings/*.parquet`, downloaded from
`https://huggingface.co/datasets/austin-starks/congressional-stock-trades/resolve/<revision>/data/political_filings/<year>-00000-of-00001.parquet`
for 2012 to 2026. Every figure below is a field of the `pipeline/build/clerk_index.json` it wrote.

| | Count |
|---|---|
| Rows in the Clerk's indexes 2014 to 2026 (all filing types) | 33,537 |
| PTRs among them | 7,762 |
| of those, in the dataset | 7,762 (7,761 extracted, 1 failed: DocID 8217394) |
| missing from the dataset, or pending | 0 |
| House filings in the dataset, filed 2014 to 2026, with no row of any type in those indexes | 716 (2014: 675, 2015: 41) |

Latest PTR filing date, in both the Clerk's 2026 index and the dataset: 2026-12-03 (read from the index and the
parquet files, not a report field). The 716 are not errors in the dataset: the Clerk's own 2014 index holds 11 rows,
none of them PTRs, and the 2015 index is thin early in the year, although the PDFs exist (2014/20000022.pdf answered
200). For those years the dataset lists more than the Clerk's index does.

**Limits of the check.** A year's index also lists some filings dated in another year (the 2025 index holds PTRs
filed in January 2026). Reading a subset of years can therefore show dataset filings as "not in index" when they are
listed only in a year that was not read (`--years 2025` alone shows 8); read the whole range for a full answer.

**What this changes.** An earlier suggestion (chat, 2026-12-05) was to rebuild House trades from the Clerk files to
be fresher and more complete than the dataset. Measured, the dataset is neither late nor incomplete against the
Clerk's index. Rebuilding would add a second extraction to maintain for no coverage gain. The Clerk files are worth
using for something else: an **independent check** that the dataset still lists every filing the Clerk does.

## Attribution: do not use names or districts

The index has no bioguide id. A tempting rule is "the member who held StateDst on FilingDate". Two cases in the 2025
index show it gives the wrong person (index rows read 2026-12-06; terms from congress-legislators
`legislators-current.json` and `legislators-historical.json` the same day):

- Kathy Manning (M001135) served NC06 until 2025-01-03. Her PTRs 20026638 (filed 2025-01-27) and 20029046
  (2025-04-21) are listed under NC06, whose member on those dates was Addison McDowell (M001240).
- Rich McCormick (M001218) has served GA07 since 2025-01-03. His PTRs 20030699, 20032255 and 20033610 (September to
  December 2025) are listed under GA06, his district number before 2025, whose member then was Lucy McBath (M001208).

Only a name comparison would catch these, and project rules forbid names as a matching method. The dataset already
carries `memberId` for every House filing (identity source "legislators"). Any direct use of Clerk files must take
the member from the dataset by DocID, or from a human-reviewed crosswalk, never from the index's name or district.

## Next steps (none switched on)

1. Owner decision: show the check's result to readers (for example on `/status`: "every PTR the Clerk lists from 2014
   to 2026 is in this build: 7,762 of 7,762"), and whether a future gap should only be reported or should block a
   publish. Recommendation: report only, because the trades dataset is outside the team's control.
2. Owner: wire the check into the daily job after `trades` as a report (a change to a scheduled job; needs the line in
   `meta.json` defined in the data dictionary first).
3. Optional, later: spot-check a sample of e-filed PTR PDFs row by row against the dataset's extracted rows
   (`docs/validation/` already holds human spot-checks; this would be an automated companion, not a replacement).
