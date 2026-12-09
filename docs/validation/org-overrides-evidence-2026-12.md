# Evidence for the 205 PAC-sponsor overrides (2026-12-09)

`pipeline/crosswalk/org_overrides.csv` has 205 rows, all `fec_connected_org`, added in commit `1bc1c6f`. Each row maps an
FEC "connected organisation" name (the company that sponsors a PAC) to an SEC registrant (`org_id` `co:<CIK>`, 134
distinct companies). Every row's `reviewed_by` reads "claude (machine-assisted review; awaiting human sign-off)".
`pipeline/util.py` `read_overrides` applies any row whose `reviewed_by` is not empty. **So all 205 rows are applied in
live builds today, before any person has signed them off.** That was not recorded as an owner decision. Changing it
changes published PAC-to-company ties, so it is the owner's call; nothing here changes it.

[`org-overrides-evidence-2026-12.csv`](org-overrides-evidence-2026-12.csv) puts, beside each row, what a person needs
to decide it. It is a machine collation, not a sign-off.

## Sources (retrieved 2026-12-09 UTC)

- SEC EDGAR submissions, `https://data.sec.gov/submissions/CIK##########.json`, one per company: the current name,
  former names, tickers and exchanges, SIC code and description, state of incorporation, business city and state, and
  the latest filing date.
- FEC committee master files `cm00.zip` to `cm26.zip` (cycles 2000 to 2026) from the FEC's bulk downloads: every
  committee whose connected-organisation name normalises (`pipeline/util.py` `normalise_name`, as the FEC stage does)
  to the row's sponsor name, with its id, name, committee type and first and last cycle. Treasurer names are left out.

## Columns

- From the override row: `row` (its position in the CSV, from 1), `sponsor_name`, `org_id`, `cik`.
- From SEC: `sec_name`, `sec_tickers`, `sec_exchanges`, `sec_former_names`, `sec_sic`, `sec_sic_description`,
  `sec_state_of_incorporation`, `sec_business_address`, `sec_latest_filing`.
- From FEC: `fec_committees` (`id name (type T, first-last cycle)`, name and type as of the latest cycle; type Q or N
  is a PAC), `fec_committee_count`.
- `name_check`: the words that differ between the normalised sponsor name and the normalised SEC name (`&` read as
  AND), sorted into kinds, in this order:
  - *entity label*: SERVICES, SERVICE, GLOBAL, HOLDINGS, HOLDING, GROUP, INTERNATIONAL or ENTERPRISES. It may mean
    another legal entity of the group. It is also counted when the word is on one side only before suffixes are
    dropped, because `normalise_name` drops a trailing HOLDINGS or GROUP as a suffix (as the FEC stage does).
  - *suffix*: a corporate suffix (`pipeline/util.py` `SUFFIXES`, whose HOLDINGS and GROUP count as entity labels
    here, plus INCORPORATED, LIMITED, LP, LLP, NA, SA, AG, NV, SE and COS).
  - *US label*: USA, US, U, S, AMERICA, AMERICAS, NORTH or OF.
  - *PAC-name words*: POLITICAL, ACTION, COMMITTEE, PAC, FEDERAL, EMPLOYEE(S), GOOD, GOVERNMENT, FUND, AFFILIATES,
    SUBSIDIARIES or ITS. They mean the sponsor field holds the PAC's own name.
  - *connector*: AND, including `&`.
  - *other*: a word in no list. `differing_words` lists the words.
- `attention`: the flags below. `decision`, `decided_by`, `decided_on`, `decision_note`: empty, for the person.

## What it shows

| `name_check` | Rows |
|---|---:|
| same after normalising | 55 |
| suffix, US label or connector only | 50 |
| PAC-name words, with no entity label | 47 |
| entity label (with any of the others) | 53 |
| any *other* word, or no shared core word | 0 |

- Every row has at least one FEC committee naming that sponsor (224 committee links in all), and every one is type Q
  or N in every cycle. Every company filed with SEC on or after 2026-10-27. No row's SEC name or ticker in `note` has
  changed.
- 93 rows carry no flag. 53 are flagged because an entity label differs: the subsidiary-or-parent question, e.g.
  "AMENTUM SERVICES, INC." against "Amentum Holdings, Inc.", "BARCLAYS GROUP US INC" against "BARCLAYS PLC", or
  "UBS AMERICAS INC." against "UBS Group AG". 51 are flagged because the sponsor field holds a PAC name (4 of them
  also carry an entity label). 12 rows' sponsor name equals an SEC former name of the company.
- Row 204, "EXXON MOBIL CORPORATION", maps to CIK 2115436, "ExxonMobil Holdings Corp", whose earliest filing in the
  SEC record is 2026-07-01 and which has no former names: a new holding registrant, not the long-standing Exxon
  Mobil Corporation filer. It is flagged; which entity the PAC means is for the person.
- The word lists cannot see every entity question. Row 129, "MORGAN STANLEY & CO INCORPORATED" (the broker-dealer)
  against "MORGAN STANLEY", differs only by a connector and suffixes, so it carries no flag.
- 203 rows' `note` says the sponsor name "differs ... only by suffix, punctuation or a US-subsidiary label"; rows 204
  and 205 say "PAC sponsor is, or is the US arm of, SEC registrant". By these word lists the first claim holds for the
  105 rows in the first two lines of the table, all of which carry it. For the other 98 rows that carry it, it is
  wider than the evidence: PAC-name words and entity labels are not suffixes or US labels. Whether a PAC sponsored by
  a subsidiary should count for the SEC parent is a rule question as much as a row question.

## Not checked

- Why 55 rows needed an override at all when the names match after normalising (46 of them match even without
  reading `&` as AND, which the FEC stage does not do; 10 match an SEC former name). The FEC stage matches against
  SEC's `company_tickers.json` titles, which could not be fetched here (`www.sec.gov` answered 403). A different
  title there, or two companies with the same normalised title, would explain it; neither was seen.
- Corporate ownership: no row's parent-subsidiary relation was checked against a filing (an exhibit 21 list of
  subsidiaries would be the place to look).

## How a person decides a row

Read the row, fill in `decision` (`yes`, `no` or `unsure`), `decided_by`, `decided_on` and `decision_note` here.
Turning the decisions into `reviewed_by` values in `org_overrides.csv` changes published data and waits for the owner.
