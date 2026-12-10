# Committee-to-industry table: evidence (December 2026)

`pipeline/crosswalk/committee_sectors.csv` decides which trades meet the `sector_overseen` review flag
(`docs/review-flags.md`). Every row is marked for team review, and nobody has signed it off.
`committee-sectors-evidence-2026-12.csv` puts the evidence for each row in one place: the chamber rule the row
cites, checked against the rule's printed text, and how many trades each SIC prefix brings in. Empty columns are
left for a person's decision. This is a machine collation and does not count as a sign-off. Nothing in the pipeline
reads it.

## Sources (read 2026-12-09; follow-up 2026-12-10)

- The table as of commit `081ccdb` (unchanged on `main` at `3306877`).
- The published data of the build of 2026-12-08T19:52:58Z (pipeline commit `596f003`), read from the public data
  bucket: `orgs.json`, `members.json`, and `trades/<id>.json` and `members/<id>.json` for the 266 current members
  with at least one trade.
- SIC codes from SEC's submissions records (data.sec.gov) for the 1,185 companies those members traded (any asset
  class) on or after 2025-01-03; 1,162 of them have a SIC code. The pipeline takes SIC codes from SEC's Financial
  Statement Data Sets instead (`pipeline/companies.py` `fetch_sic`); see the reproduction check for where the two
  differ.
- House: Rules of the House of Representatives, 119th Congress, the pamphlet linked from rules.house.gov
  (`houserules119thupdated.pdf`), Rule X clause 1.
- Senate: Standing Rules of the Senate, the 2022 edition (S. Doc. 117-9) linked from rules.senate.gov, Rule XXV
  paragraph 1.

## Reproduction check

The rule (`pipeline/assemble/flags.py` `rule_sector`) was re-run on the published trades with these SIC codes. It
meets 478 trades. The build published 474. All 474 published flags are among the 478. The 4 extra trades are in
three foreign issuers: eToro Group (6211), Manulife Financial (6311) and ICICI Bank (6029, two trades). SEC's
submissions records give each a SIC code. The build evaluated none of them, probably because the issuers are not in
the Financial Statement Data Sets the pipeline reads. The CSV's flag column counts only published flags.

## Columns

One row per committee and SIC prefix: `included` for a prefix in `sic_prefixes`, `carved out` for one in
`sic_excluded`, and `not mapped` for a committee with neither (Armed Services in each chamber).

- `rule_cited`, `clause_words_in_table`: the rule reference and the words quoted in the table's `basis`.
- `rule_check`: whether the paragraph letter and the quoted words match the printed rule, and some items of the
  clause that name an industry the table does not map. These are the items the collator noticed, not a complete
  list: whether an item such as crop insurance or water power names an industry is itself a judgement.
- `sic_title`: the major-group label from `pipeline/sic.py`, or the SIC title for a 3- or 4-digit prefix.
- `current_members_seated_with_trades`: current members on the committee who have any trade in the data.
- `members_with_matching_trades`, `companies`, `trades`: trades dated on or after 2025-01-03 by current members on
  the committee, in a company whose SIC code starts with the prefix. As in the rule, only trades in an SEC company
  with a SIC code are counted, and funds and pooled vehicles are left out. For a `carved out` row these are the
  trades the carve-out keeps out. A trade counts on every committee row it matches.
- `published_flags_naming_this_committee`: published flags whose detail names this committee. The rule names only
  the first matching committee in id order, so these add up to 474 across the file. A trade counts in this column
  only once.
- `top_sic_codes`, `top_companies`: the five most-traded 4-digit codes and companies behind the row, with counts.
- `reviewer_decision`, `reviewed_by`, `reviewer_note`: empty. Fill in `keep`, `change` or `remove`, your name and
  the date, and the reason.

## What the counts show

| Committee | Published flags | Trades matched |
|---|---:|---:|
| House Financial Services (HSBA) | 333 | 336 |
| House Energy and Commerce (HSIF) | 54 | 54 |
| House Transportation and Infrastructure (HSPW) | 27 | 27 |
| House Agriculture (HSAG) | 21 | 21 |
| Senate Commerce (SSCM) | 15 | 15 |
| House Natural Resources (HSII) | 9 | 9 |
| Senate HELP (SSHR) | 7 | 7 |
| Senate Banking (SSBK) | 5 | 6 |
| Senate Agriculture (SSAF) | 3 | 3 |
| Senate Energy (SSEG) | 0 | 0 |

The gaps (3 for HSBA, 1 for SSBK) are the four foreign-issuer trades above.

- House Financial Services accounts for 333 of the 474 flags (70%). Its insurance prefixes (63, 64) account for
  139 (29%). The table and `docs/review-flags.md` already call the insurance mapping contestable. Its biggest 4-digit
  code is 6331 (fire, marine and casualty, 62 trades). 6324 (hospital and medical service plans, such as
  UnitedHealth and Centene, 35 trades) is flagged on "insurance generally", not on a health clause.
- Its credit-institution prefix (61) brings in 21 trades and 21 flags, all in 6199 (finance services): 14 in
  crypto-asset companies (IREN 6, Bitmine Immersion 6, Coinbase 2) and 7 in card and lending companies (American
  Express 4, Nu Holdings 2, Synchrony 1). Item 7 reads "money and credit, including currency and the issuance of
  notes"; whether crypto-asset companies fall under it is the reviewer's call.
- 30 of the 53 `included` rows bring in no trade at all. Senate Energy brings in none.
- The carve-outs keep out 18 beverage trades (208: 14 by House Agriculture members, 4 by Senate Agriculture
  members). The travel-agency carve-out (4724) keeps out none.

## Findings in the rule text

1. **Senate HELP cites the wrong paragraph.** HELP is Rule XXV 1(l) and 1(m) is Judiciary: the rule's own footnotes say
   S. Res. 299 (106th Congress) redesignated them on 2000-04-27. They do not give the earlier letters; the table's 1(m)
   is presumably HELP's letter before 2000. The quoted words (health, public health, biomedical research and
   development) match items 1, 5 and 16 of 1(l). The fix is to the `basis` text only and changes no flag.
2. **Forestry is named in both agriculture clauses** (House 1(a) item 15, Senate 1(a) item 10). The review of
   2026-11-26 removed 08 (forestry) anyway. No current member on either committee traded a company in 08, so
   restoring it would change no flag today.
3. **House Armed Services' clause names the shipbuilding and ship repair industrial base.** Rule X 1(c) item 9 reads
   "National security aspects of merchant marine, including ... maintenance of the U.S. shipbuilding and ship repair
   industrial base ... as these matters relate to the national security". The table says the clause names no industry;
   whether this item counts as one is the reviewer's call. Mapping shipbuilding (373) would match 2 trades, both General
   Dynamics, by one member. A wider defence mapping would match more: 372 (aircraft and parts) 58 trades and 3812
   (search and navigation) 24 trades, by 4 members each, and 376 (guided missiles) 6 trades by 2 members. These codes
   take in civil business too; among the companies traded are Honeywell, Boeing (5 trades in 3721) and Garmin. These are
   trades matched, not necessarily new flags: a trade already flagged on another committee would not gain a flag. In the
   Senate clause the collator found no item naming an industry: item 1 names aeronautical and space activities of
   weapons systems, and items 7 (naval petroleum reserves) and 10 (strategic and critical materials) are borderline, as
   are House items 3 and 15. Senate Armed Services members have 1 trade in 372 and 1 in 376.
4. **Senate Banking maps securities (62), but its clause does not name securities.** The row rests on item 1
   ("banks, banking, and financial institutions"). It brings in 3 trades and 2 published flags. Mapping Senate
   Banking to insurance (63, 64) would match 5 trades by 2 members; its clause names deposit insurance (item 3)
   but not the insurance industry.
5. **Named but not mapped, and no trades by the committee's members:** House Energy and Commerce item 15 (travel
   and tourism): none in 4724 (travel agencies) or 70 (hotels). House Agriculture item 3 (agricultural and
   industrial chemistry) and item 9 (commodity exchanges): none in 287 (agricultural chemicals) or 6231 (security
   and commodity exchanges); 6221 (commodity contracts brokers) is a pooled-vehicle code the rule never evaluates.
   Senate Agriculture item 14 (pests and pesticides): none in 287. House Energy and Commerce item 13 (the domestic
   nuclear energy industry) has no SIC code of its own; nuclear generators fall in 49, which is mapped.

All other paragraph letters match, and the quoted words match the printed items, some paraphrased (the `rule_check`
column names the items).

## Limits

- Counts cover the 2026-12-08 build only, and only the trades it publishes.
- Committee seats are the current rosters, applied back to 2025-01-03, as in the rule itself.
- SIC codes are SEC's current codes for each company, not the codes on the trade date.
- The Senate text is the 2022 edition (S. Doc. 117-9), which predates the 119th Congress; no later change to
  Rule XXV paragraph 1 was looked for.
- Only House Rule X and Senate Rule XXV were read. Committee rules and referral practice can give a committee more
  or less than its clause says.
