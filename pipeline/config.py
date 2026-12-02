"""Every tunable constant of the pipeline, in one place.

Reads nothing and writes nothing. Stages import their thresholds from here; the assembler echoes the publication
budget and the case rule into `meta.json.publication_budget` (data dictionary: "Publication budget"), and the
`traded_together` thresholds appear in each such edge's `stat.method`. Changing a value here changes the published
data, so say why in the commit message and rerun validation.
"""
from __future__ import annotations
import os

# ---------------------------------------------------------------- members (data dictionary: "Scope")
MEMBER_CUTOFF = "2000-01-01"   # a person is in scope when any term ends on or after this date

# ---------------------------------------------------------------- downloads
DAY = 86400.0                  # seconds; cache age after which a non-content-addressed download is refetched
FEC_RECENT_CYCLES_MAX_AGE = DAY        # current and previous FEC cycle files change daily
FEC_OLDER_CYCLES_MAX_AGE = 7 * DAY     # older cycles still receive amendments, but rarely
SEC_REQUESTS_PER_SECOND = 8    # SEC fair-access limit is 10 a second; 8 leaves headroom
FSDS_QUARTERS = 2              # SEC Financial Statement Data Sets quarters read for SIC codes

# ---------------------------------------------------------------- SEC 8-K events (docs/sec-events.md)
SEC_EVENT_WINDOW_DAYS = 30     # OrgFile.sec_events: 8-K filings within this many days either side of a counted trade
SEC_EVENTS_FROM = "2011-12-02"  # earliest filing date kept: 30 days before the first possible STOCK Act trade year
SEC_SUBMISSIONS_MAX_AGE = DAY            # a company's submissions file (its recent filings) changes with every filing
SEC_SUBMISSIONS_FILES_MAX_AGE = 30 * DAY  # older-filings pages; a cached page that no longer matches its listing is refetched
SEC_EVENTS_WORKERS = 4         # parallel downloads, all through one limiter of SEC_REQUESTS_PER_SECOND
SEC_EVENTS_MAX_STREAK = 10     # consecutive failed companies after which the stage stops asking (outage, rate limit)

# ---------------------------------------------------------------- federal contracts (docs/federal-contracts.md)
# Off unless PT_ENABLE_CONTRACTS=1 (pending owner approval): no contract data and no before_contract flag otherwise.
CONTRACTS_FROM = "2012-07-01"          # earliest signing date read: the first STOCK Act periodic transaction reports
CONTRACTS_MIN_AWARD = 10_000_000       # awards of at least this (current award amount); DoD announces every award over $7.5M
CONTRACTS_AWARD_TYPES = ("A", "B", "C", "D")  # definitive contracts and purchase/delivery orders, not IDV vehicles
CONTRACTS_REPORTING_LAG_DAYS = 90      # DoD may hold FPDS records 90 days: awards signed this recently may be missing
CONTRACTS_REQUESTS_PER_SECOND = 6      # api.usaspending.gov publishes no limit; stay polite
CONTRACTS_WORKERS = 6
CONTRACTS_HISTORY_MAX_AGE = 30 * DAY   # award searches for past years and recipient profiles
CONTRACTS_CURRENT_MAX_AGE = DAY        # award searches that reach into the current year
CONTRACTS_MAX_PAGES = 100              # 100 awards a page; a recipient with more is listed as truncated, never silent

# ---------------------------------------------------------------- trades (data dictionary: "Trade")
LATE_DAYS = 45                 # `late` = public availability more than this many days after the transaction
STOCK_ACT_YEAR = 2012          # periodic transaction reports begin; coverage is n/a before this year

# ---------------------------------------------------------------- edges (data dictionary: "Edge")
MAX_EVIDENCE = 5               # evidence items kept per edge (largest first, then most recent)

# ---------------------------------------------------------------- traded_together (data dictionary: "traded_together rule")
TOGETHER_WINDOW_DAYS = 7       # two members' same-direction trades of one org at most this many days apart
TOGETHER_MIN_TICKERS = 3       # distinct orgs; fewer draws the edge weak
TOGETHER_MIN_OCCASIONS = 5     # alternative to MIN_TICKERS in the keep rule (see the note in edges_trades.py)
TOGETHER_MIN_OBSERVED = 5      # co-occurrences needed before a pair is tested at all
TOGETHER_MIN_LIFT = 3.0        # observed / expected under the permutation baseline
TOGETHER_SHUFFLES = 200        # permutations of each member's trade dates within the calendar year
TOGETHER_SEED = 20260101       # fixed seed: the baseline is reproducible
TOGETHER_WEAK_P = 0.05         # passing pairs with a permutation p-value above this are drawn weak
TOGETHER_EXCLUDED_CLASSES = ("fund", "bond", "unknown")

# ---------------------------------------------------------------- cases (data dictionary: "Case")
CASE_FAMILIES = ("money", "holding", "people")
CASE_MIN_TYPES = 2             # distinct filed types; at least one holding and one money or people type, overlapping in time
CASE_RULE = ("A Case is a member-org pair with at least 2 distinct filed edge types, at least one of family holding "
             "and at least one of family money or people, whose year ranges overlap. Ranked by number of types, "
             "then money amount, then trade count.")

# ---------------------------------------------------------------- publication budget (data dictionary: "Publication budget")
BOARD_EDGES = 12                     # edge ids listed in MemberFile.board
MONEY_EDGES_PER_MEMBER = 10          # largest money edges per member kept as full Edges (plus every Case edge)
FORMER_MEMBER_LEDGER_ROWS = 100      # ledger rows kept for former members; current members keep all
LEDGER_ONLY_TYPES = ("sits_with",)   # published only as member-ledger rows, never as full edges
MONEY_MEMBERS_PER_ORG = 200          # members listed per org for money ties; the rest is in ledger_totals
ORG_INDEX_TOP = 300                  # organisations per ranking in org-index.json
WALL_YEAR_MIN = 2000                 # first year of wall-years.json

# ---------------------------------------------------------------- validation
SAMPLE_SIZE, SAMPLE_SEED = 25, 13107  # hand-check sample of trades (pipeline/build/validation_sample.csv)

# ---------------------------------------------------------------- review flags (docs/review-flags.md; data dictionary: "Review flags")
FLAGS_METHOD_VERSION = "flags-4" if os.environ.get("PT_ENABLE_CONTRACTS") == "1" else "flags-3"  # flags-4: before_contract; bump (and record in docs/review-flags.md) whenever a rule or threshold below changes
FLAGS_LARGE_MIN_LOW = 250001         # large_amount: disclosed low at least this (the STOCK Act bands $250,001-$500,000 and above)
FLAGS_PILE_ON_DAYS = 7               # pile_on: other members' same-org, same-direction trades at most this many days apart
FLAGS_PILE_ON_MIN_OTHERS = 2         # ... from at least this many other members
FLAGS_PILE_ON_LISTED = 5             # ... of whom at most this many ids are recorded
FLAGS_PILE_ON_LIFT = 3               # ... and observed >= this x expected (sum over other members of min(1, their days in the base window x 15/365))
FLAGS_PILE_ON_BASE_DAYS = 182        # ... base window: trade date +/- this many days (365 days, centred on the trade; flags-3, was the calendar year)
FLAGS_PILE_ON_FLOOR = 1 / 365        # ... expected floored at this
FLAGS_COMMITTEE_FROM = "2025-01-03"  # sector_overseen: committee rosters are the current Congress only (119th from this date)
FLAGS_CONTRACT_DAYS = 30             # before_contract: a contract award signed 0 to this many days after a buy
FLAGS_CONTRACT_LIFT = 3              # ... and the trade date is at least this x as likely to meet it as a random day: the
                                     #     share of days in the base span followed by an award within the window <= 1/LIFT
FLAGS_CONTRACT_BASE_DAYS = 182       # ... base span: trade date +/- this many days, cut to the award data's coverage
FLAGS_RECENT_DAYS = 30               # flags.json: every flagged trade made public in the last this many days of the build
FLAGS_MIN_RULES_LISTED = 2           # flags.json: and every trade meeting at least this many rules
FLAGS_MAX_ROWS = 10000               # flags.json row cap, about 1.3 MB (most rules, then newest public date, then id); stated in the file
