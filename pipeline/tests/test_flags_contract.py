"""The before_contract review flag (pipeline/assemble/flags_contract.py; pending owner approval) and its independent
re-derivation (pipeline/validate_flags_contract.py): boundaries, "not evaluated" cases, and agreement on random data."""
from __future__ import annotations

import random
from datetime import date, timedelta
from typing import Any

from pipeline import config as K
from pipeline.assemble.flags import NOT_MET
from pipeline.assemble.flags_contract import BeforeContract
from pipeline.contract import TRADE_COLUMNS
from pipeline.validate_flags_contract import derive_contract

COMPANIES = {"co:1": {"sic": 3812, "pooled_vehicle": False}}
START, END = date(2015, 1, 1), date(2018, 12, 31)


def award(i: int, d: date, amount: float = 20e6) -> dict[str, Any]:
    return {"id": f"CONT_AWD_{i}", "piid": f"P{i}", "date": d.isoformat(), "amount": amount, "agency": "DoD",
            "subagency": "Navy", "description": "ships", "uei": "ABCDEFGHJKLM", "recipient": "A CORP"}


def doc(awards: list[dict[str, Any]], spans: list[tuple[date, date]] | None = None) -> dict[str, Any]:
    return {"orgs": {"co:1": {"coverage": [[s.isoformat(), e.isoformat()] for s, e in spans or [(START, END)]],
                              "awards": awards}}}


def tr(tid: str, d: date | None, action: str = "buy", org: str = "co:1", cls: str = "stock") -> dict[str, Any]:
    return {"id": tid, "member": "A000001", "date": d, "action": action, "org": org, "ticker": "ACO", "asset_class": cls}


def test_met_on_day_0_and_day_30_not_31_and_nearest_award_wins() -> None:
    d = date(2016, 6, 1)
    rule = BeforeContract(doc([award(1, d + timedelta(days=30)), award(2, d + timedelta(days=31))]), COMPANIES, NOT_MET)
    got = rule(tr("a", d))
    assert got is not NOT_MET and got["award"] == "CONT_AWD_1" and got["days"] == 30 and got["share"] < 0.1
    assert rule(tr("b", d - timedelta(days=1))) is NOT_MET   # nearest is 31 days on (award 1 is 31, award 2 is 32)
    assert BeforeContract(doc([award(1, d)]), COMPANIES, NOT_MET)(tr("c", d))["days"] == 0


def test_largest_award_on_the_nearest_day() -> None:
    d = date(2016, 6, 1)
    got = BeforeContract(doc([award(1, d, 11e6), award(2, d, 90e6)]), COMPANIES, NOT_MET)(tr("a", d))
    assert got["award"] == "CONT_AWD_2"


def test_frequent_awards_are_not_met_because_the_share_is_too_high() -> None:
    d = date(2016, 6, 1)
    awards = [award(i, START + timedelta(days=20 * i)) for i in range(70)]        # an award every 20 days
    rule = BeforeContract(doc(awards), COMPANIES, NOT_MET)
    assert rule(tr("a", d)) is NOT_MET
    assert rule.chance == 0.0 and rule.share_sum > 0.9


def test_not_evaluated_cases() -> None:
    d = date(2016, 6, 1)
    rule = BeforeContract(doc([award(1, d)]), COMPANIES, NOT_MET)
    assert rule(tr("a", d, action="sell")) is None
    assert rule(tr("b", d, org="co:9")) is None                   # outside the reviewed crosswalk
    assert rule(tr("c", None)) is None
    assert rule(tr("d", d, cls="fund")) is None                    # not eligible
    assert rule(tr("e", END - timedelta(days=29))) is None         # window runs past coverage
    assert rule(tr("f", END - timedelta(days=30))) is not None
    assert BeforeContract(None, COMPANIES, NOT_MET)(tr("g", d)) is None


def row(t: dict[str, Any]) -> list[Any]:
    full = {c: None for c in TRADE_COLUMNS} | {k: v for k, v in t.items() if k in TRADE_COLUMNS}
    full["date"] = t["date"].isoformat() if t["date"] else None
    return [full[c] for c in TRADE_COLUMNS]


def test_validator_agrees_with_the_assembler_on_random_data() -> None:
    rng = random.Random(7)
    spans = [(START, date(2016, 12, 31)), (date(2017, 3, 1), END)]     # a gap: a failed lookup year
    for _ in range(20):
        awards = [award(i, START + timedelta(days=rng.randrange(1500)), rng.choice([10e6, 30e6]))
                  for i in range(rng.randrange(0, 12))]
        trades = [tr(f"t{i}", START + timedelta(days=rng.randrange(-60, 1500)), rng.choice(["buy", "buy", "sell"]))
                  for i in range(80)]
        d = doc(awards, spans)
        rule = BeforeContract(d, COMPANIES, NOT_MET)
        want, ne = {}, 0
        for t in trades:
            got = rule(t)
            ne += got is None
            if got not in (None, NOT_MET) and got is not NOT_MET:
                want[t["id"]] = got
        met, v_ne, chance = derive_contract({"A000001": {"rows": [row(t) for t in trades]}}, COMPANIES, d)
        assert met == want and v_ne["A000001"] == ne and abs(chance - rule.chance) < 1e-9
        assert K.FLAGS_CONTRACT_LIFT == 3
