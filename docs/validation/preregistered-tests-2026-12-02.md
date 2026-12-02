# Three pre-registered tests (2026-12-02)

One-off measurements, not part of the build and not published on the site. Follows
[`direction-test-2026-12-02.md`](direction-test-2026-12-02.md). **This design was committed and pushed before any of
the three was run** (only sample sizes were looked at), so the git history shows it was not tuned to the results.

Shared rules:
- **Unit:** a distinct decision (member, company, date, buy or sell) from trades meeting the `traded_together`
  eligibility (dated buy or sell with a ticker, not a fund or bond), deleted trades excluded. Trades snapshot in
  `pipeline/build` (182,776 trades).
- **Three primary tests**, so a primary result counts only at p < 0.0167 (0.05 / 3). Secondary results are reported
  but are descriptive.
- Shuffles use a fixed random seed (20261202), 5,000 each.
- A positive result is a pattern worth reporting, never proof that anyone used non-public information.

## Test 1: committee members trade the industries their committee oversees

- **Decisions:** current members (spine of 2026-12-02), trade date on or after 2025-01-03 (current rosters only),
  `co:` companies with a SIC code, not a pooled vehicle. Sample: 18,868 trades by 129 members.
- **Overseen:** the company's SIC code is covered by one of the member's own full committees in
  `pipeline/crosswalk/committee_sectors.csv` (the `sector_overseen` test).
- **Statistic:** O = decisions in an overseen industry.
- **Chance:** each trading member is given the committee seats of another trading member of the same chamber (a
  random permutation of seat sets within chamber), keeping every member's own trades. E = mean of O over shuffles.
- **Reported:** O / E and one-sided p (O larger).
- **Secondary:** (a) each member counted equally (mean over members of their overseen share), same shuffle;
  (b) without the member with the most decisions.
- **Caveat:** members seek committees that match their background (a former banker on Financial Services), so a
  positive result can reflect expertise or interest, not information.

## Test 2: senators' selling after the 24 January 2020 COVID briefing

- **Window W:** trade dates 2020-01-24 (the all-Senate briefing) to 2020-02-20 (the last trading day before the market
  fell). **Baseline B:** the same calendar dates in 2014 to 2019. Sample in W: 1,195 decisions (122 Senate by 11
  senators, 1,073 House by 43 members).
- **Statistic:** difference in differences of the sell share of decisions:
  (Senate W - Senate B) - (House W - House B).
- **Chance:** chamber labels shuffled among the members who traded in W or B, keeping each member's trades.
- **Reported:** the difference and one-sided p (Senate sold more).
- **Secondary:** each member counted equally (member-level sell shares).
- **Caveat:** 11 senators is a small group, so the test can miss a real effect; House members were also briefed
  around the same time, which narrows the contrast; stock trades only (funds are excluded by the eligibility).

## Test 3: trades filed late are followed by company news more often

- **Decisions:** with a known `lag_days`; late means more than 45 days. SEC-registered companies whose 8-K list is
  complete over the window (`sec_events` stage of 2026-12-02).
- **Event:** an 8-K with item 1.01, 1.02, 1.03, 2.01, 2.05, 2.06, 3.01, 4.02 or 5.01 filed 1 to 14 days after the
  trade date (the item list of the retired 8-K rule).
- **Statistic:** R = event rate among late decisions / rate among on-time decisions.
- **Chance:** the late label shuffled within member x calendar month (a member's own trades in the same month), so
  differences between members and calendar timing cancel out.
- **Reported:** R and one-sided p (R larger).
- **Secondary:** shuffled within member x year.

## Results (run 2026-12-02, after the design above was pushed)

**None of the three primary tests is significant.** Two fixes to my analysis code were needed after the first run;
neither changes the design, and both are stated here:
- Test 1 first returned zero overseen trades because the local `companies.json` (rebuilt from published files) carries
  placeholder SIC codes. The rerun reads each company's SIC code from the SEC submissions downloaded by the
  `sec_events` stage (2,057 companies), and treats SIC 6221 and 6726 (commodity and investment trusts) as pooled
  vehicles, as an approximation of the `companies` stage. It also drops `fund` trades, as `sector_overseen` does.
- Test 2 first used each member's current chamber, which put Kevin Hern and Peter Welch (House members in 2020) in
  the Senate. The rerun uses the chamber of the term covering the trade date.

### Test 1: committee industries: no

| | Observed | Expected by chance | Ratio | p |
|---|---:|---:|---:|---:|
| Decisions in an overseen industry (128 members, 17,468 decisions) | 431 | 929 | 0.46 | 0.86 |
| Without the member with the most decisions (K000389) | 431 | 538 | 0.80 | 0.71 |
| Each member counted equally (share of their decisions) | 5.9% | 6.1% | | 0.56 |

Members traded the industries their own committees oversee *less* often than they would have with other members'
seats.

### Test 2: senators after the COVID briefing: not significant

| Sell share of decisions | Window (2020-01-24 to 02-20) | Same dates 2014-2019 |
|---|---:|---:|
| Senate | 83% (79 of 95) | 56% (321 of 571) |
| House | 50% (458 of 925) | 50% (1,570 of 3,152) |

Difference in differences +0.27, chance 90% range -0.32 to +0.40, **p 0.12**. Each member counted equally: +0.11,
p 0.24. Three senators made 67 of the 79 Senate sells in the window (Kelly Loeffler 36, David Perdue 20, Richard Burr
11), the cases reported publicly at the time; the Justice Department investigated and brought no charges. With nine
senators trading in the window, the test cannot tell a few individuals from chance, so it says nothing either way
about the Senate as a whole.

### Test 3: late filings before company news: no

96,369 decisions, 10,561 late. A material 8-K followed 5.09% of late decisions and 5.23% of on-time ones: R 0.975,
chance median 0.999 (90%: 0.969 to 1.032), **p 0.92** within member x month; p 0.95 within member x year.

## Where this leaves the question

Across five tests (contract timing, 8-K timing, direction of news, committee industries, late filings) and one
event study (COVID), the published disclosures show no pattern beyond chance. The one striking event, the 2020
Senate sales, comes from three named individuals and is already public. The remaining test is returns (did the trades
earn more than the market), which needs daily stock prices: a new source whose terms must allow the use before
anything derived from it is published.
