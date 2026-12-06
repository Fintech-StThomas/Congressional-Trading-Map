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
  2025, 449 have 8-digit DocIDs and were filed electronically: `pdftotext -layout` gives a readable table (owner,
  asset with ticker and asset-type code, transaction type, dates, amount range). 66 have 7-digit DocIDs; the one
  sampled was a scan with no text layer (needs OCR or a person).
- **No click-through terms** on the House site. The PDF linked as "Terms of Service" is a list of members' terms in
  office, not usage terms. The statutory limit still applies: 5 U.S.C. 13107(c), no commercial use other than by news
  media, no solicitation (STATUS.md, settled decisions). The Senate eFD site is different: it requires accepting terms
  and `docs/SOURCE-EXPANSION.md` 3.1 says not to scrape it without an owner and counsel decision.

## The dataset already covers the Clerk's PTRs

Compared by DocID against the trades dataset snapshot `b8cf257b…` (austin-starks/congressional-stock-trades):

| | Count |
|---|---|
| PTRs in the Clerk's indexes, 2014 to 2026 | 7,762 |
| of those, in the dataset | 7,762 (7,761 extracted, 1 failed: DocID 8217394) |
| missing from the dataset, or pending | 0 |
| latest Clerk PTR / latest dataset House filing | 2026-12-03 / 2026-12-03 |
| House filings in the dataset with no row in any Clerk index | 716 (675 from 2014, 41 from 2015) |

The 716 are not errors in the dataset. The Clerk's own 2014 index holds only 11 rows (none of them PTRs), and early
2015 is thin, although the PDFs exist (2014/20000022.pdf answered 200). For those years the dataset is more complete
than the Clerk's index.

**What this changes.** An earlier suggestion (chat, 2026-12-05) was to rebuild House trades from the Clerk files to
be fresher and more complete than the dataset. Measured, the dataset is neither late nor incomplete against the
Clerk. Rebuilding would add work and a second extraction to maintain, for no coverage gain. The Clerk files are worth
using for something else: an **independent check** that the dataset still lists every filing the Clerk does, run
regularly, with the result shown to readers.

## Attribution: do not use names or districts

The index has no bioguide id. A tempting rule is "the member who held StateDst on FilingDate". Measured on the 515
PTRs of 2025 against congress-legislators terms:

- 500 found one member with the same surname.
- 15 found one member with a different surname. 10 are right (April McClain Delaney files as "Delaney"). 5 are wrong:
  Manning filed under NC06 after leaving that seat, and McCormick filed under GA06, his old district number, so the
  rule picked McDowell and McBath.

So the seat-and-date rule silently gives the wrong person about 1% of the time, and only a name comparison catches
it, which project rules forbid as a matching method. The dataset already carries `memberId` for every House filing
(identity source "legislators"). Any direct use of Clerk files must take the member from the dataset by DocID, or
from a human-reviewed crosswalk, never from the index's name or district.

## Next steps (none switched on)

1. Owner decision: show the check's result to readers (for example on `/status`: "every PTR the Clerk lists since
   2015 is in this build: 7,762 of 7,762"), and whether a future gap should only be reported or should block a
   publish. Recommendation: report only, because the trades dataset is outside the team's control.
2. Wire the check into the daily job after `trades` as a report (needs the line in `meta.json` defined in the data
   dictionary first).
3. Optional, later: spot-check a sample of e-filed PTR PDFs row by row against the dataset's extracted rows
   (`docs/validation/` already holds human spot-checks; this would be an automated companion, not a replacement).
