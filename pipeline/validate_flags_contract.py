"""Re-derivation of the `before_contract` review flag (pending owner approval; docs/federal-contracts.md) from the
published trade files and pipeline/build/contract_awards.json, for validate_flags.py.

Independent of pipeline/assemble/flags_contract.py by a different code path: per company, one pass marks every day
that has an award in the window after it ("covered"), and prefix sums over the covered and in-coverage day marks give
each trade's share in constant time (the assembler bisects and loops over the base span per trade). Shared on purpose:
the `traded_together` eligibility (edges_trades.eligible) and the thresholds in config.py.
"""
from __future__ import annotations

from collections import Counter
from datetime import date
from itertools import accumulate
from typing import Any

from .config import FLAGS_CONTRACT_BASE_DAYS as BASE, FLAGS_CONTRACT_DAYS as WIN, FLAGS_CONTRACT_LIFT as LIFT
from .edges_trades import eligible
from .validate_flags_derive import counted

Files = dict[str, dict[str, Any]]


class Days:
    """One company's day marks from the first coverage day - BASE to the last + BASE."""

    def __init__(self, org: dict[str, Any]) -> None:
        spans = [(date.fromisoformat(s).toordinal(), date.fromisoformat(e).toordinal()) for s, e in org["coverage"]]
        self.lo = min((s for s, _ in spans), default=0) - BASE
        n = max((e for _, e in spans), default=0) + BASE - self.lo + 1
        ok, hit = [0] * n, [0] * n
        for s, e in spans:                       # a day is usable when its whole window lies in one span
            for d in range(s, e - WIN + 1):
                ok[d - self.lo] = 1
        best: dict[int, dict[str, Any]] = {}
        for a in org["awards"]:
            d = date.fromisoformat(a["date"]).toordinal()
            best[d] = max(best.get(d, a), a, key=lambda x: x["amount"] or 0)
            for x in range(max(d - WIN, self.lo), min(d, self.lo + n - 1) + 1):
                hit[x - self.lo] = 1
        self.ok, self.best = ok, best
        self.ok_sum = [0, *accumulate(ok)]
        self.hit_sum = [0, *accumulate(o and h for o, h in zip(ok, hit))]

    def share(self, day: int) -> float:
        i, j = day - BASE - self.lo, day + BASE - self.lo + 1
        return (self.hit_sum[j] - self.hit_sum[i]) / (self.ok_sum[j] - self.ok_sum[i])

    def first_award(self, day: int) -> int | None:
        return next((d for d in range(day, day + WIN + 1) if d in self.best), None)


def derive_contract(files: Files, companies: dict[str, Any], awards: dict[str, Any] | None
                    ) -> tuple[dict[str, dict[str, Any]], Counter[str], float]:
    """trade id -> detail for every met trade; member -> not evaluated count; expected number met by chance."""
    orgs = {o: Days(v) for o, v in (awards or {}).get("orgs", {}).items()}
    met: dict[str, dict[str, Any]] = {}
    ne: Counter[str] = Counter()
    chance = 0.0
    for mid, tf in files.items():
        for r in counted(tf):
            days = orgs.get(r["org"] or "")
            day = date.fromisoformat(r["date"]).toordinal() if r["date"] else None
            if (r["action"] != "buy" or days is None or not eligible(r, companies) or day is None
                    or not (0 <= day - days.lo < len(days.ok)) or not days.ok[day - days.lo]):
                ne[mid] += 1
                continue
            share = days.share(day)
            if share * LIFT > 1:
                continue
            chance += share
            hit = days.first_award(day)
            if hit is not None:
                a = days.best[hit]
                met[r["id"]] = {"award": a["id"], "piid": a["piid"], "signed": a["date"], "days": hit - day,
                                "amount": a["amount"], "share": round(share, 3)}
    return met, ne, chance
