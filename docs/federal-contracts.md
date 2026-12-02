# Federal contracts as context beside trades

**Status: pending owner approval. Off by default. Context only, never a review flag.** Nothing here reaches the
published site until the owner approves it and a person reviews rows of the recipient crosswalk. With
`PT_ENABLE_CONTRACTS` unset (the default) the `contracts` stage clears its outputs, no org file carries contract
fields, and every published file is unchanged.

This answers the gate in `docs/SOURCE-EXPANSION.md` section 3.5: a USAspending recipient is joined to one of our
companies only through a reviewed, dated crosswalk row. No name match ever reaches the data.

## What it does

A company's organisation file lists its federal contract awards of $10M or more signed within 30 days either side of
any counted trade in it, and "Around this trade" on the member page shows them beside the trade: date signed, days
before or after the trade, what the award is for, the agency, the value and a link to the award on USAspending.gov.
It works like the 8-K filings in the same panel. There is no badge, no count and no flag: a draft flag for buys shortly
before an award (`before_contract`, below) fired at the rate chance gives, so the awards are shown as context only
(decision of 2026-12-02 on this branch, pending the owner).

## Pieces

| Piece | Path | What it does |
|---|---|---|
| Settings | `pipeline/config.py` (`CONTRACTS_*`, `CONTRACT_WINDOW_DAYS`) | Start date 2012-07-01, $10M minimum, award types A-D (definitive contracts and purchase orders), a 90-day reporting lag, rate limits; window 30 days either side |
| API client | `pipeline/contracts/api.py` | USAspending award search and recipient profiles, cached in `pipeline/.cache/usaspending/` |
| Crosswalk | `pipeline/crosswalk/contract_recipients.csv`, `pipeline/contracts/crosswalk.py` | UEI to company links. Only rows with `reviewed_by` and `reviewed_on` are read |
| Candidates | `python -m pipeline.contracts.candidates [--org co:N ...]` | Proposes unreviewed rows for a person to check |
| Stage | `pipeline/contracts/run.py`, stage `contracts` in `pipeline/run.py` | Writes `pipeline/build/contract_awards.json` and `pipeline/build/sources/contracts.json` |
| Window | `pipeline/contracts/window.py` | `OrgFile.contract_awards` and `contract_coverage`, used by the assembler |
| Check | `pipeline/validate_contracts.py` (through `validate_org_context.py`) | The award file, and each org file's awards re-derived with its own loop |
| Site | `web/src/components/member/TradeContracts.tsx`, `web/src/lib/domain/contracts.ts` | The "Federal contracts" block of "Around this trade" |

## The crosswalk

Columns: `uei, recipient_name, org_id, relation, listed_parent, valid_from, valid_to, evidence, note, reviewed_by,
reviewed_on`.

- `relation` is `recipient` (the company itself) or `subsidiary` (a unit the company owned).
- `valid_from` and `valid_to` bound the dates the company owned the recipient. Blank means from 2012-07-01 and to now.
  An award signed outside those dates is not the company's.
- The pipeline refuses a reviewed row that is malformed, and refuses one UEI linked to two companies on overlapping
  dates.

**Candidate rows** come from `pipeline.contracts.candidates`. For each traded SEC company it searches USAspending for
$10M+ awards and proposes each recipient UEI whose normalised name is exactly the company's, or whose USAspending
profile lists the company as its parent. The name test only decides what a reviewer looks at. Proposed rows have a
blank `reviewed_by` and the pipeline ignores them. The run of 2026-12-02 proposed 976 rows for 242 companies (301
`recipient`, 675 `subsidiary`). Some UEIs are proposed for two companies; the reviewer picks one, or dates both.

**To review a row:** open the `evidence` link, confirm the entity is the company or a unit it owned, look up the dates
it was owned (10-K exhibit 21 subsidiary lists, acquisition and sale press releases), fill `valid_from` and
`valid_to` where ownership did not span the whole period, then put your name in `reviewed_by` and the date in
`reviewed_on`. Delete rows that are wrong rather than leaving them unreviewed.

## Awards (`pipeline/build/contract_awards.json`)

```ts
type ContractAwards = {
  from: string; awards_to: string;      // ISO dates; awards_to = build date - CONTRACTS_REPORTING_LAG_DAYS
  min_award: number; award_types: string[];
  orgs: { [org: string]: {
    coverage: [string, string][];        // ISO date spans where every reviewed UEI of the org was read in full
    awards: { id: string; piid: string | null; date: string; amount: number; agency: string | null;
              subagency: string | null; description: string; uei: string; recipient: string }[];
  } };
  report: object;                        // counts and any failed lookups
};
```

Awards are searched by date signed. `id` is USAspending's `generated_internal_id`; the award page is
`https://www.usaspending.gov/award/<id>`. Only awards whose UEI is exactly a reviewed row's UEI, signed inside that
row's dates, are kept. A company with a failed lookup is left out of the file. Coverage ends 90 days before the build because agencies may
report an award up to 90 days late (DoD contract data is delayed 90 days by policy); awards signed later are kept, but
the site says awards may be missing for a trade whose window runs past the coverage.

## On the site

`OrgFile.contract_coverage` (the spans read) and `OrgFile.contract_awards` (the awards within 30 days either side of a
dated counted trade; the build file's keys without `uei`) appear together, only for companies in the award data. The
block appears only in a build whose `meta.json` sources include `usaspending`. Wording follows the data:
- no reviewed contractor record for the company: "not shown", never "no contracts";
- a window wholly inside coverage with no award: "No federal contract award of $10 million or more ... was signed";
- a window partly outside coverage: the awards found, and "awards may be missing";
- a trade a later filing deleted: awards are kept only near counted trades, so the list may be incomplete.

Under every list: "Context only, not a review flag: a contract's value is often a ceiling over several years, and an
award may have been expected or announced before it was signed."

## Considered and not used as a flag: `before_contract`

The draft rule, built and measured on this branch and then removed from the code:

**Evaluated** for a buy that meets the `traded_together` eligibility (a dated buy with a ticker, not a fund or bond),
of a company with reviewed crosswalk rows, whose window (the trade date to 30 days after) lies wholly inside the
company's award coverage. Sells are not evaluated: the question is a purchase ahead of good news.

**Share:** of the days within 182 days either side of the trade date whose own window lies inside the coverage, the
fraction that have a qualifying award signed 0 to 30 days after them.

**Met** when an award is signed 0 to 30 days after the trade date and the share is at most 1/3 (lift 3: a trade meets
the rule only where an award that soon is at most a one-in-three event). The detail names the nearest award (the
largest on that day): `{award, piid, signed, days, amount, share}`, share to 3 decimals.

**Expected by chance:** the sum of the share over evaluated trades whose share is at most 1/3 (only those can meet
the rule).

**Limits (they apply to the context as well).** An award is public when signed only if the agency announces it: most are published on USAspending days to
months later, and DoD announces awards of $7.5M or more on defense.gov the day they are made. A company's stock can
move on an expected award before it is signed. Contract values are ceilings, not money paid. Awards to joint ventures
and to units the company bought later are only counted where a reviewed row says so.

### Measured on all candidate rows (not a published figure)

Measured 2026-12-02 with every proposed row treated as reviewed (952 rows after dropping the 12 UEIs proposed for two
companies; 242 companies, 23,427 awards of $10M+, no failed lookups) over the trades snapshot in `pipeline/build`:
**557 of 13,463 evaluated buys met the rule (4.1%), against 535 expected by chance (4.0%): observed / chance 1.04**,
within one standard deviation of chance (about 23). One member's trades made up 191 of the 557, and one company 74.
This overstates what a reviewed crosswalk would cover and includes rows a reviewer would reject, but it gives no sign
that buys land before contract awards more often than chance. An earlier name-matched trial on this branch found 0 of
297 company-member pairs significant, against about 3 expected by chance.

Follow-up tests (direction of news, committee industries, the 2020 COVID briefing, late filings) found nothing
beyond chance either: `docs/validation/direction-test-2026-12-02.md`, `docs/validation/preregistered-tests-2026-12-02.md`.

## Owner decision needed

1. Whether federal contracts appear as context in "Around this trade" (the draft flag is not proposed).
2. Who reviews crosswalk rows, and how many companies are enough to publish.

Until both are settled, keep `PT_ENABLE_CONTRACTS` unset in the daily workflow.
