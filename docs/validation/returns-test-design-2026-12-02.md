# Returns test: do members' trades beat the market? (design, 2026-12-02)

Pre-registered design for a one-off measurement, pushed **before any price data was obtained**. Not part of the build
and not published on the site. Follows [`preregistered-tests-2026-12-02.md`](preregistered-tests-2026-12-02.md).

**Status: not run.** It needs daily adjusted closing prices for about 2,115 tickers and a market index from 2014 to
2026, and the project holds no price source. A source must be chosen whose terms allow this use; prices are used for
the measurement only and are never committed or published (data stays out of git, `AGENTS.md`).

## Design

- **Unit:** a distinct decision (member, company, date, buy or sell) from trades meeting the `traded_together`
  eligibility, SEC-registered companies (`co:`), trade dates 2014-01-01 to 2026-05-31 (so 180 days of prices follow).
  Deleted trades excluded. Sample: 94,272 decisions by 371 members in 2,115 tickers (112,613 trades).
- **Return:** from the adjusted close on the trade date (the next trading day if closed) to the adjusted close
  30, 90 and 180 calendar days later (the last trading day on or before). **Abnormal return (AR)** = the stock's return
  minus the market's (S&P 500 total-return index, or SPY adjusted) over the same days.
- **Signed AR:** AR for a buy, minus AR for a sell (a well-timed sale is followed by the stock lagging the market).
- **Primary:** mean signed 90-day AR, equal weight per decision. Inference by calendar month of the trade date
  (Fama-MacBeth): the monthly means are averaged and tested with a t-test across months, so trades on the same days,
  which share market moves, are not treated as independent. Two-sided p; significant at p < 0.05 (one primary test).
- **Secondary (descriptive):**
  1. 30 and 180 days.
  2. Buys and sells separately.
  3. From the date the trade became public (`available`) instead of the trade date: what a reader copying the trade
     would have earned.
  4. Weighted by the midpoint of the disclosed range.
  5. Per member, members with at least 30 decisions: mean signed 90-day AR with month-clustered standard errors,
     Benjamini-Hochberg at 5% across members; report how many members pass, and how many would by chance.
  6. Each member's first decision in a company only.
- **Coverage:** report the share of decisions with prices. A missing price drops the decision; how many are dropped is
  reported by year.

## Known biases (stated in advance)

- **Survivorship:** free price sources often drop delisted companies. Those tend to be failures, so buys would look
  better than they were and sells worse. Coverage by year shows the size of the gap.
- **Market adjustment only:** no industry or factor model (size, value, momentum). A member who holds tech stocks in a
  year tech beats the market shows a positive AR without any timing skill. A factor-adjusted version is a follow-up.
- **Disclosed ranges, not amounts:** each decision counts once whatever its size (secondary 4 uses midpoints).
- A positive result is a pattern worth reporting, never proof that anyone used non-public information.

## Price sources considered (to be decided by the team)

| Source | Notes |
|---|---|
| Yahoo Finance chart feed | Most complete free coverage; unofficial, terms do not allow this use; blocked in the session that wrote this design. |
| Stooq CSV downloads | Free; personal-use terms; daily download limits; few delisted tickers. |
| Tiingo, Alpha Vantage, Polygon, Nasdaq Data Link (free tiers) | Need an API key; terms differ on research use and redistribution; check before use. |
| CRSP via a university (WRDS) | The research standard: includes delisted companies and delisting returns. A university library may provide access. |

The analysis script reads a folder of per-ticker CSV files (`date, adj_close`) plus one for the market, so any source
can be plugged in.
