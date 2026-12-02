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

## Results

Not yet run.
