"""The `before_contract` review flag (docs/review-flags.md; docs/federal-contracts.md). Pending owner approval: the rule
exists only when PT_ENABLE_CONTRACTS=1 (flags.RULE_IDS), and it reads pipeline/build/contract_awards.json, written by
the `contracts` stage from the reviewed recipient crosswalk. Pure apart from `load`; writes nothing.

Met when a dated, eligible buy (the traded_together eligibility) of a company was followed by a federal contract award
to that company of at least $10M signed 0 to FLAGS_CONTRACT_DAYS days after the trade date, and a random day near the
trade would rarely meet that: the share of days in the base span (trade date +/- FLAGS_CONTRACT_BASE_DAYS, cut to the
company's award coverage) that have an award within the window after them is at most 1 / FLAGS_CONTRACT_LIFT. That
share is also the trade's chance of meeting the rule by chance (summed in `chance`). Not evaluated: not a buy, not
eligible, no date, a company outside the reviewed crosswalk, or a window that is not wholly inside the coverage
(including awards too recent to be reported).
"""
from __future__ import annotations

from bisect import bisect_left
from datetime import date
from typing import Any, Mapping

from .. import config as K
from ..edges_trades import eligible
from ..util import BUILD, read_json

AWARDS = BUILD / "contract_awards.json"


def load() -> dict[str, Any] | None:
    return read_json(AWARDS) if AWARDS.exists() else None


class Org:
    """One company's award days (ordinals, sorted), the largest award signed on each, and its coverage spans."""

    def __init__(self, doc: Mapping[str, Any]) -> None:
        best: dict[int, Mapping[str, Any]] = {}
        for a in doc["awards"]:
            d = date.fromisoformat(a["date"]).toordinal()
            if d not in best or (a["amount"] or 0) > (best[d]["amount"] or 0):
                best[d] = a
        self.best, self.days = best, sorted(best)
        self.spans = [(date.fromisoformat(s).toordinal(), date.fromisoformat(e).toordinal()) for s, e in doc["coverage"]]

    def span_of(self, day: int) -> tuple[int, int] | None:
        """The coverage span holding the whole window [day, day + FLAGS_CONTRACT_DAYS], if any."""
        return next(((s, e) for s, e in self.spans if s <= day and day + K.FLAGS_CONTRACT_DAYS <= e), None)

    def next_award(self, day: int) -> int | None:
        i = bisect_left(self.days, day)
        return self.days[i] if i < len(self.days) and self.days[i] - day <= K.FLAGS_CONTRACT_DAYS else None

    def share(self, day: int) -> float:
        """Share of base-span days whose window is inside coverage and holds an award (the trade's own day included)."""
        lo, hi = day - K.FLAGS_CONTRACT_BASE_DAYS, day + K.FLAGS_CONTRACT_BASE_DAYS
        base = [x for x in range(lo, hi + 1) if self.span_of(x)]
        return sum(self.next_award(x) is not None for x in base) / len(base)


class BeforeContract:
    def __init__(self, doc: Mapping[str, Any] | None, companies: Mapping[str, Any], not_met: dict[str, Any]) -> None:
        self.not_met = not_met        # flags.NOT_MET (identity-compared)
        self.orgs = {o: Org(v) for o, v in (doc or {}).get("orgs", {}).items()}
        self.companies = companies
        self.chance = 0.0             # expected number of evaluated trades meeting the rule by chance
        self.share_sum = 0.0

    def __call__(self, t: Mapping[str, Any]) -> dict[str, Any] | None:
        org = self.orgs.get(t["org"] or "")
        if t["action"] != "buy" or org is None or not eligible(t, self.companies):  # type: ignore[arg-type]
            return None
        day = t["date"].toordinal()
        if org.span_of(day) is None:
            return None
        share = org.share(day)
        self.share_sum += share
        rare = share * K.FLAGS_CONTRACT_LIFT <= 1
        self.chance += share if rare else 0.0
        hit = org.next_award(day)
        if hit is None or not rare:
            return self.not_met
        a = org.best[hit]
        return {"award": a["id"], "piid": a["piid"], "signed": a["date"], "days": hit - day,
                "amount": a["amount"], "share": round(share, 3)}
