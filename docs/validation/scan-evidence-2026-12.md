<!-- Where to look in six scanned House filings of trade-sample.csv, read by an AI assistant: leads for the team's own check, not a sign-off. -->
# Scanned filings in the trade sample: where to look (December 2026)

Fifteen House rows of [`trade-sample.csv`](trade-sample.csv) point at scanned filings with no text layer. This note
covers six of them: the row recorded `partly` with an amount claim (McCaul, Pioneer Natural Resources) and the five
whose comment still reads "needs checking by eye". An AI assistant (Claude) opened each filing on 2026-12-08
(America/Chicago), found the line it believes is the sampled row and read it from page images by eye; no OCR was run.

The five rows are not untouched. Each has a teammate's "Checked by" entry, but it sits in the `matches_filing`
column, where the result belongs, and `checked_by` is empty. So none of the five has a `yes`, `no` or `partly`, and
the sample does not record what the teammate compared or found.

**This is not a sign-off.** This note changes nothing in `trade-sample.csv`; the result for each row is a teammate's
to record ([README](README.md), "How to check a row", step 4). Each row below says where to look, so the check
itself should be short.

## How the lines were found

- Filings: `https://disclosures-clerk.house.gov/public_disc/ptr-pdfs/<year>/<DocID>.pdf`, the `url` of each row.
- "PDF page" counts from the file's first page; "printed" is the page number the filer printed, where there is one.
- Amount columns follow the form: A $1,001 to $15,000 (some schedules print $1,000), B $15,001 to $50,000, C
  $50,001 to $100,000, and so on to J, over $50,000,000. Two of the forms (DocIDs 9106404 and 9116142) print one more
  column, K, "Transaction in a Spouse or Dependent Child Asset over $1,000,000"; neither sampled line on those two
  forms is marked there. Each mark was read against the column letters printed at the top of the same page.
- A line was matched on owner, asset name, action and transaction date. Where the row's position (the number after
  the last colon, counted from 0) was also counted, the table says so. Tickers are not on these filings (the form asks
  for the full name, not the ticker symbol). Five of the rows have a ticker, each with `ticker_source` `resolved`,
  meaning the pipeline supplied it, so it cannot be checked against the filing; the bond row has none.
- "Agrees?" covers owner, action, transaction date and amount range, and the asset name as far as the line was matched
  on it. `partial` is not in the README's list of fields to compare; one row's remark mentions it all the same.

## The six rows

| Row | Where | What the filing shows | Dataset | Agrees? |
|---|---|---|---|---|
| `house:9105859:202` (M001157, Pioneer Natural Resources) | PDF page 6, printed "5 of 9", DC section, line "PIONEER NATURAL RESOURCES COMPANY" dated 12/19/2014 | DC, Purchase, 12/19/2014, column B | dependent child, buy, 2014-12-19, $15,001 to $50,000 | Yes. See "The McCaul claim" below |
| `house:9106404:15` (B001271, Merck) | PDF page 3, printed "3 of 8", 5th line, handwritten "Merck and Company" | Purchase ticked, 04/02/15, column B; the owner box holds the filer's initials, not SP, DC or JT | not indicated, buy, 2015-04-02, $15,001 to $50,000 | Yes. Position counted: row 15 (4 lines on page 1, 7 on page 2) |
| `house:9108260:493` (M001157, Affiliated Managers Group) | PDF page 16, printed "15 of 16", 7th line, dated 12-18-2015 | DC, Sale, 12-18-2015, column A | dependent child, sell, 2015-12-18, $1,001 to $15,000 | Yes. Position not counted; pages 2 to 11 not searched for a second AMG line of that date |
| `house:9112582:136` (M001157, Extended Stay America) | PDF page 5, printed "4 of 7", DC section, line dated 02/27/2018 | DC, Purchase, 02/27/2018, column B | dependent child, buy, 2018-02-27, $15,001 to $50,000 | Yes. A second DC line (PDF page 6, 02/28/2018, column A) is a different trade |
| `house:9114492:21` (M001157, Xenia Hotels & Resorts) | PDF page 2, printed "1 of 7", line dated 02/26/2019, the second of that page's three Xenia lines (the others are dated 02/05/2019 and 02/27/2019) | SP, Purchase, 02/26/2019, column A | spouse, buy, 2019-02-26, $1,001 to $15,000 | Yes. Position counted: row 21, not counting the partnership heading line at the top of the page |
| `house:9116142:602` (K000389, Miami University Ohio bond) | PDF page 40, printed "40 of 41", DC line "MIAMI UNIV OHIO GEN RCPTS REV 5% 09/01/33 MS" | DC, Purchase, 05/21/26, column A | dependent child, buy, 2026-05-21, $1,001 to $15,000 | Yes. Position not counted; pages 2 to 29 not searched. The same bond also appears on PDF page 39 as an SP purchase, a different trade. Every line on PDF page 40, this one included, also has a mark in the column headed "Partial Transaction"; the row's `partial` is empty, as the contract says for any purchase (`partial` is a partial sale, null for anything but a sale; `docs/data-dictionary.md`, `TradeFile`). Traced 2026-12-09, see below |

## The McCaul claim

The row is recorded `partly`, and its comment includes "high is in 1000000-5000000 range", which would be column G.
Every schedule page (PDF pages 2 to 10) was read for Pioneer Natural Resources. The filing has four such lines:

- PDF page 2 (printed "1 of 9"): SP, Purchase, 12/19/2014, column C ($50,001 to $100,000). A spouse's trade, not the
  sampled row.
- PDF page 3 (printed "2 of 9"): SP, Purchase, 12/31/2014, column B.
- PDF page 6 (printed "5 of 9"): DC, Purchase, 12/19/2014, column B. This is the sampled row (owner and date match).
- PDF page 7 (printed "6 of 9"): DC, Purchase, 12/31/2014, column B.

No Pioneer line in the filing is marked in column G. Three of the four, the sampled row among them, are in column B;
the spouse's 12/19 line on PDF page 2 is in column C. On this reading the dataset's $15,001 to $50,000 is right for
the sampled row and the claim does not hold, but the row stays open until a teammate looks at PDF page 6 and records
the result.

## Not covered

- The other nine scanned House rows. Each already has a teammate's result (eight `yes`, one `partly` about a date
  written as ditto marks) and was not read again here.
- The three Senate rows. They need the eFD site, which asks a visitor to accept its terms first; the project does not
  script that acceptance ([`docs/SOURCE-EXPANSION.md`](../SOURCE-EXPANSION.md), section 3.1, the "Terms" item: "Do not
  scrape or script the acceptance"), so they stay with a person.

## The "Partial Transaction" marks on DocID 9116142 (traced 2026-12-09)

This filer's form has its own "Partial Transaction" column, which applies to purchases as well as sales. The House
form's own codes have a partial flag for sales only ("S (partial)"), and so does the site: `pipeline/trades.py` sets
`partial` from the dataset's `partialSale` for a sale and null otherwise. The dataset (revision `eb084ea3…`,
`political_trades`, 2026 file) was read against PDF pages 39 and 40, rows 587 to 608:

- Sales: all four agree with the filing. Rows 606, 607 and 608 (page 40) are marked partial on the form and have
  `partialSale` true; row 592 (page 39) is not marked and has `partialSale` false. Their amount columns and
  capital-gains marks agree too.
- Purchases: every one on both pages is marked partial on the form. The dataset has `partialSale` true for the five
  on page 39 (rows 587 to 591) and false for the thirteen on page 40 (rows 593 to 605). The site never shows this flag
  for a purchase, so nothing published depends on it.

So the empty `partial` on the sampled row is the contract working, not a lost mark. Pages other than 39 and 40 were
not read for this.

