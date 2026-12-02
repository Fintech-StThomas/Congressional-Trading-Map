"""The federal contracts stage (pipeline/contracts/; pending owner approval): only reviewed crosswalk rows are read,
one UEI cannot belong to two companies on the same day, and a failed lookup drops the company's coverage."""
from __future__ import annotations

from datetime import date
from typing import Any

import pytest

from pipeline.contracts import crosswalk, run

TODAY = date(2026, 12, 2)


def row(uei: str = "ABCDEFGHJKLM", org: str = "co:1", start: str = "", end: str = "", by: str = "A Reviewer") -> dict[str, str]:
    return {"uei": uei, "recipient_name": "A CORP", "org_id": org, "relation": "recipient", "listed_parent": "",
            "valid_from": start, "valid_to": end, "evidence": "", "note": "", "reviewed_by": by,
            "reviewed_on": "2026-12-02" if by else ""}


def test_unreviewed_rows_are_ignored_and_dates_default_to_the_start() -> None:
    got = crosswalk.links([row(by=""), row(uei="ZZZZZZZZZZZZ")], date(2012, 7, 1))
    assert [(x.uei, x.start, x.end) for x in got] == [("ZZZZZZZZZZZZ", date(2012, 7, 1), None)]


def test_malformed_reviewed_rows_and_overlapping_owners_are_refused() -> None:
    with pytest.raises(ValueError, match="malformed"):
        crosswalk.links([row(uei="short")], date(2012, 7, 1))
    with pytest.raises(ValueError, match="overlapping"):
        crosswalk.links([row(org="co:1"), row(org="co:2", start="2020-01-01")], date(2012, 7, 1))
    ok = crosswalk.links([row(org="co:1", end="2019-12-31"), row(org="co:2", start="2020-01-01")], date(2012, 7, 1))
    assert [x.org for x in ok] == ["co:1", "co:2"]


def award(d: str, uei: str = "ABCDEFGHJKLM") -> dict[str, Any]:
    return {"id": f"A-{uei}-{d}", "piid": "P", "date": d, "amount": 2e7, "agency": None, "subagency": None,
            "description": "", "uei": uei, "recipient": "A CORP"}


def test_build_keeps_awards_inside_ownership_dates_and_drops_a_company_with_a_failed_lookup() -> None:
    links = crosswalk.links([row(org="co:1", end="2019-12-31"), row(uei="BBBBBBBBBBBB", org="co:1", start="2021-01-01"),
                             row(uei="CCCCCCCCCCCC", org="co:2")], date(2012, 7, 1))
    fake = {"ABCDEFGHJKLM": ([award("2015-05-05"), award("2020-06-01")], None),
            "BBBBBBBBBBBB": ([award("2022-02-02", "BBBBBBBBBBBB")], None), "CCCCCCCCCCCC": ([], "search failed: 500")}
    doc = run.build(links, TODAY, fetch=lambda u, _: fake[u])
    assert doc["awards_to"] == "2026-09-03" and list(doc["orgs"]) == ["co:1"]
    co = doc["orgs"]["co:1"]
    assert co["coverage"] == [["2012-07-01", "2019-12-31"], ["2021-01-01", "2026-09-03"]]
    assert [a["date"] for a in co["awards"]] == ["2015-05-05", "2022-02-02"]      # 2020 award: owned by no one we list
    assert doc["report"]["companies_dropped"] == ["co:2"] and "CCCCCCCCCCCC" in doc["report"]["failed"]


def test_clean_description_strips_codes_and_cuts() -> None:
    assert run.clean_description("IGF::OT::IGF SHIP REPAIR") == "SHIP REPAIR"
    assert len(run.clean_description("x" * 500)) <= 120


# ---------------------------------------------------------------- OrgFile.contract_awards (context, not a flag)
from pipeline.contracts import window  # noqa: E402
from pipeline.validate_contracts import check_org_contracts  # noqa: E402

DOC = {"orgs": {"co:1": {"coverage": [["2012-07-01", "2026-09-03"]],
                         "awards": [{**award(d), "uei": "ABCDEFGHJKLM"} for d in ("2020-01-01", "2020-03-01", "2020-03-31", "2021-06-01")]}}}


class Checker:
    def __init__(self) -> None:
        self.fails: list[str] = []

    def check(self, ok: bool, rule: str, where: str) -> None:
        if not ok:
            self.fails.append(rule)


def test_window_keeps_awards_within_30_days_either_side_and_drops_the_uei() -> None:
    got = window.org_fields(DOC, "co:1", [date(2020, 3, 1)])
    assert [a["date"] for a in got["contract_awards"]] == ["2020-03-01", "2020-03-31"]   # 2020-01-01 is 60 days before
    assert "uei" not in got["contract_awards"][0] and got["contract_coverage"] == DOC["orgs"]["co:1"]["coverage"]
    assert window.org_fields(DOC, "co:2", [date(2020, 3, 1)]) == {}                        # not in the award data
    assert window.org_fields(None, "co:1", [date(2020, 3, 1)]) == {}                       # stage off


def test_validator_agrees_with_the_window_and_catches_an_extra_award() -> None:
    days = {"co:1": [date(2020, 3, 1)]}
    c = Checker()
    check_org_contracts(c, DOC, days, "co:1", window.org_fields(DOC, "co:1", days["co:1"]))
    check_org_contracts(c, DOC, days, "co:2", {})
    assert c.fails == []
    bad = window.org_fields(DOC, "co:1", [date(2020, 3, 1), date(2021, 6, 1)])           # an award no counted trade is near
    check_org_contracts(c, DOC, days, "co:1", bad)
    check_org_contracts(c, None, days, "co:1", bad)                                       # fields without the file
    assert c.fails == ["contracts: org awards are those within the window of a counted trade",
                       "contracts: org contract fields exactly when the company is in the award data"]
