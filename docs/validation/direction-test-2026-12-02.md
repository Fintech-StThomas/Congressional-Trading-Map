# Direction test: do buys come before good news and sells before bad news? (2026-12-02)

One-off measurement, not part of the build and not published on the site. Asked for after `before_contract`
(`docs/federal-contracts.md`) and the earlier 8-K rule (`docs/review-flags.md`) both measured at chance: those asked only
whether a trade came *before* news; this asks whether the trade's *direction* matched the news.

## Design (fixed before the data was read)

- **Unit:** a distinct decision (member, company, date, buy or sell): eligible trades (the `traded_together` rule),
  SEC-registered companies only, deleted trades excluded. Trades snapshot in `pipeline/build` (182,776 trades).
- **Events and expected direction:**
  - `contract`: a federal award of $10M+ signed 0-30 days after (every proposed crosswalk row treated as reviewed). Buys should lead.
  - `good_8k`: an 8-K with item 1.01 (material agreement) filed 1-14 days after. Buys should lead.
  - `bad_8k`: an 8-K with item 1.03, 1.05, 2.04, 2.06, 3.01 or 4.02 filed 1-14 days after. Sells should lead.
  - `earnings`: an 8-K with item 2.02 filed 1-14 days after. Control: news with no sign; no direction expected.
- **Measure:** R = share of buys followed by the event / share of sells followed by it.
- **Chance:** 2,000 shuffles of buy/sell within company x year; one-sided p in the expected direction.
- **Secondary:** the same on each member's first decision in a company.
- 8-Ks from the `sec_events` stage (2,149 companies, all complete, 284,825 filings); only decisions whose window is
  inside the source's coverage.

## Results

**As designed (company x year):** the control failed. Earnings 8-Ks gave R 0.929 against a chance median of 0.970,
p 0.0005, though they have no direction. Buying and selling follow the calendar within a year (for example, selling
in December), and earnings fall on a calendar too, so this shuffle is too narrow. `contract` looked significant (R
1.041, p 0.0005) for the same reason.

**Corrected (company x month; added after the control failed, so treat as exploratory):**

| Event | Decisions | Buys followed | Sells followed | R | Chance median (90%) | p |
|---|---:|---:|---:|---:|---|---:|
| contract | 22,690 | 21.5% | 20.7% | 1.041 | 1.038 (1.026-1.051) | 0.39 |
| good_8k | 96,369 | 4.5% | 4.3% | 1.033 | 1.025 (1.003-1.048) | 0.27 |
| bad_8k | 96,369 | 0.2% | 0.2% | 0.854 | 0.976 (0.871-1.095) | 0.034 |
| earnings (control) | 96,369 | 14.2% | 15.2% | 0.929 | 0.935 (0.923-0.948) | 0.21 |

First decisions only: no event below p 0.33.

`bad_8k` rests on 210 decisions (110 sells, 100 buys) before 108 companies' filings; one member made 67 of them.
Without that member p is 0.08, and eight tests were run (p 0.006 would be needed for any one to count after
correcting for that), so it is not evidence.

## Conclusion

No sign, in the data we hold, that members' buys and sells line up with the direction of later company news or
federal contract awards more than chance. Combined with the two timing tests, the published records do not show a
timing or direction edge that a review flag could point at. Price data (abnormal returns) would be the next test,
and it needs a new source. Limits: a decision's direction is all the filing gives (no sizes beyond ranges); 8-K item
codes are a rough proxy for good or bad news; decisions by one member are not independent, which makes p-values
optimistic, not conservative.
