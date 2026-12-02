"""Checks for federal contract awards (docs/federal-contracts.md; data dictionary: "Federal contracts"). Context only,
never a review flag. Called through validate_org_context.py.

pipeline/build/contract_awards.json: schema, ISO dates, coverage spans sorted and inside [from, awards_to], every
award at least min_award, inside its company's coverage, sorted, ids unique; companies only those with reviewed rows of
pipeline/crosswalk/contract_recipients.csv. Org files: `contract_awards` / `contract_coverage` appear together, exactly
when the company is in the file, and equal the window rule, re-derived here with its own loop (not
contracts/window.py), so every published award is one of the file's. Without the file no org file may carry them.
"""
from __future__ import annotations

import re
from datetime import date, timedelta
from typing import Any

from .config import CONTRACT_WINDOW_DAYS
from .contracts import crosswalk
from .contracts.window import AWARD_KEYS, load

ORG_CONTRACT_KEYS = {"contract_awards", "contract_coverage"}
FILE_KEYS = {"from", "awards_to", "min_award", "award_types", "orgs", "report"}
RULE = "contracts"
ISO = re.compile(r"\d{4}-\d{2}-\d{2}")


def _iso(v: Any) -> bool:
    try:
        return isinstance(v, str) and bool(ISO.fullmatch(v)) and bool(date.fromisoformat(v))
    except ValueError:
        return False


def check_contract_file(c: Any) -> dict[str, Any] | None:
    doc = load()
    if doc is None:
        print("contracts: no pipeline/build/contract_awards.json (off or not run); org files must carry no contract fields")
        return None
    c.check(set(doc) == FILE_KEYS and _iso(doc["from"]) and _iso(doc["awards_to"]), f"{RULE}: file schema", "contract_awards.json")
    reviewed = {ln.org for ln in crosswalk.links(crosswalk.read(), date.fromisoformat(doc["from"]))}
    c.check(set(doc["orgs"]) <= reviewed, f"{RULE}: companies only from reviewed crosswalk rows", str(sorted(set(doc["orgs"]) - reviewed)[:5]))
    for oid, o in doc["orgs"].items():
        spans = o.get("coverage")
        ok = isinstance(spans, list) and spans == sorted(spans) and all(
            isinstance(s, list) and len(s) == 2 and _iso(s[0]) and _iso(s[1]) and doc["from"] <= s[0] <= s[1] <= doc["awards_to"]
            for s in spans)
        c.check(ok, f"{RULE}: coverage spans sorted, ISO, inside [from, awards_to]", oid)
        aw = o.get("awards") or []
        c.check(all(isinstance(a, dict) and set(AWARD_KEYS) <= set(a) and _iso(a["date"]) for a in aw), f"{RULE}: award schema", oid)
        if not ok or not all(isinstance(a, dict) and _iso(a.get("date")) for a in aw):
            continue
        c.check(all(isinstance(a["amount"], (int, float)) and a["amount"] >= doc["min_award"] for a in aw), f"{RULE}: awards at least min_award", oid)
        c.check(all(any(s <= a["date"] <= e for s, e in spans) or a["date"] > doc["awards_to"] for a in aw),
                f"{RULE}: awards inside the company's coverage (or newer than awards_to)", oid)
        c.check([(a["date"], a["id"]) for a in aw] == sorted((a["date"], a["id"]) for a in aw) and len({a["id"] for a in aw}) == len(aw),
                f"{RULE}: awards sorted by date, ids unique", oid)
    return doc


def near(awards: list[dict[str, Any]], days: list[date]) -> list[dict[str, Any]]:
    """Awards signed within CONTRACT_WINDOW_DAYS of some date, published keys only (a plain double loop)."""
    w = timedelta(days=CONTRACT_WINDOW_DAYS)
    return [{k: a[k] for k in AWARD_KEYS} for a in awards
            if any(abs(date.fromisoformat(a["date"]) - d) <= w for d in days)]


def check_org_contracts(c: Any, doc: dict[str, Any] | None, days: dict[str, list[date]], oid: str, of: dict[str, Any]) -> None:
    present = ORG_CONTRACT_KEYS & set(of)
    c.check(present in (set(), ORG_CONTRACT_KEYS), f"{RULE}: org contract_awards and contract_coverage appear together", oid)
    o = (doc or {}).get("orgs", {}).get(oid)
    c.check(bool(present) == (o is not None), f"{RULE}: org contract fields exactly when the company is in the award data", oid)
    if o is None or present != ORG_CONTRACT_KEYS:
        return
    c.check(of["contract_coverage"] == o["coverage"], f"{RULE}: org contract_coverage equals contract_awards.json", oid)
    c.check(of["contract_awards"] == near(o["awards"], sorted(set(days.get(oid, [])))),
            f"{RULE}: org awards are those within the window of a counted trade", oid)
