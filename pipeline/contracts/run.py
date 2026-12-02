"""The `contracts` stage: federal contract awards for the companies in the reviewed crosswalk (docs/federal-contracts.md).

Off unless PT_ENABLE_CONTRACTS=1 (pipeline/run.py). Reads pipeline/crosswalk/contract_recipients.csv (reviewed rows
only). For each linked UEI it searches USAspending for contract awards of at least CONTRACTS_MIN_AWARD signed from
CONTRACTS_FROM, keeps an award only when its recipient UEI equals the linked UEI exactly and the link covers its
signing date, and files it under the linked company. Writes pipeline/build/contract_awards.json (read by the review
flags) and pipeline/build/sources/contracts.json. A UEI whose search fails or is cut short takes its company out of
coverage (its trades are then "not evaluated", never "not met"). Never raises for a download problem.
"""
from __future__ import annotations

import re
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from typing import Any

from .. import config as K
from ..util import BUILD, SOURCES_DIR, utc_now, write_json, write_source_meta
from . import api, crosswalk

OUT = BUILD / "contract_awards.json"
SOURCE_ID = "usaspending"


def clear() -> None:
    for p in (OUT, SOURCES_DIR / "contracts.json"):
        if p.exists():
            p.unlink()


def clean_description(text: str | None) -> str:
    """USAspending descriptions carry FPDS codes such as IGF::OT::IGF; drop them and cut to 120 characters."""
    return re.sub(r"\s+", " ", re.sub(r"IGF::\w+::IGF", "", text or "")).strip(" :;,-")[:120]


def awards_for(uei: str, today: date) -> tuple[list[dict[str, Any]], str | None]:
    """Awards whose recipient UEI is exactly `uei`; (awards, problem or None)."""
    year_start = date(today.year, 1, 1)
    spans = [(K.CONTRACTS_FROM, (year_start - timedelta(days=1)).isoformat(), K.CONTRACTS_HISTORY_MAX_AGE),
             (year_start.isoformat(), today.isoformat(), K.CONTRACTS_CURRENT_MAX_AGE)]
    out: dict[str, dict[str, Any]] = {}
    for start, end, age in spans:
        try:
            rows, truncated = api.award_search(uei, start, end, age)
        except RuntimeError as e:
            return [], f"search failed: {e}"
        if truncated:
            return [], f"more than {K.CONTRACTS_MAX_PAGES * 100} awards in {start[:4]}-{end[:4]}: search cut short"
        for a in rows:
            signed, aid = (a.get("Base Obligation Date") or "")[:10], a.get("generated_internal_id")
            if (a.get("Recipient UEI") or "").upper() != uei or not signed or not aid or not start <= signed <= end:
                continue
            out[aid] = {"id": aid, "piid": a.get("Award ID"), "date": signed, "amount": a.get("Award Amount"),
                        "agency": a.get("Awarding Agency"), "subagency": a.get("Awarding Sub Agency"),
                        "description": clean_description(a.get("Description")), "uei": uei,
                        "recipient": a.get("Recipient Name")}
    return sorted(out.values(), key=lambda x: (x["date"], x["id"])), None


def build(links: list[crosswalk.Link], today: date, fetch=awards_for) -> dict[str, Any]:
    """The contract_awards.json document. Coverage per company is its links' spans, cut to [CONTRACTS_FROM, awards_to]
    where awards_to is CONTRACTS_REPORTING_LAG_DAYS before the build date (later awards may not be reported yet)."""
    awards_to = today - timedelta(days=K.CONTRACTS_REPORTING_LAG_DAYS)
    by_uei: dict[str, list[crosswalk.Link]] = defaultdict(list)
    for ln in links:
        by_uei[ln.uei].append(ln)
    with ThreadPoolExecutor(K.CONTRACTS_WORKERS) as pool:
        fetched = dict(zip(by_uei, pool.map(lambda u: fetch(u, today), by_uei)))
    orgs: dict[str, dict[str, Any]] = defaultdict(lambda: {"coverage": [], "awards": []})
    failed: dict[str, str] = {}
    for uei, (awards, problem) in sorted(fetched.items()):
        if problem:
            failed[uei] = problem
            continue
        for ln in by_uei[uei]:
            start, end = max(ln.start, date.fromisoformat(K.CONTRACTS_FROM)), min(ln.end or awards_to, awards_to)
            if start <= end:
                orgs[ln.org]["coverage"].append([start.isoformat(), end.isoformat()])
            orgs[ln.org]["awards"] += [a for a in awards if ln.covers(date.fromisoformat(a["date"]))]
    dropped = sorted({ln.org for u in failed for ln in by_uei[u]})
    for org in dropped:                       # one failed UEI makes the company's award list incomplete
        orgs.pop(org, None)
    for o in orgs.values():
        o["coverage"].sort()
        o["awards"].sort(key=lambda x: (x["date"], x["id"]))
    return {"from": K.CONTRACTS_FROM, "awards_to": awards_to.isoformat(), "min_award": K.CONTRACTS_MIN_AWARD,
            "award_types": list(K.CONTRACTS_AWARD_TYPES), "orgs": dict(sorted(orgs.items())),
            "report": {"links_reviewed": len(links), "ueis": len(by_uei), "companies": len(orgs),
                       "awards": sum(len(o["awards"]) for o in orgs.values()), "failed": failed,
                       "companies_dropped": dropped}}


def run() -> None:
    rows = crosswalk.read()
    links = crosswalk.links(rows, date.fromisoformat(K.CONTRACTS_FROM))
    doc = build(links, date.today())
    write_json(OUT, doc)
    rep = {**doc["report"], "rows_in_file": len(rows), "rows_unreviewed": sum(not r["reviewed_by"] for r in rows)}
    write_source_meta("contracts", {SOURCE_ID: {
        "name": "USAspending.gov contract awards", "url": "https://www.usaspending.gov/", "revision": doc["awards_to"],
        "retrieved": utc_now(), "licence": "Public domain (U.S. government work)"}}, rep)
    print(f"  contracts: {rep['companies']} companies from {rep['links_reviewed']} reviewed links "
          f"({rep['rows_unreviewed']} rows awaiting review); {rep['awards']} awards; {len(rep['failed'])} UEIs failed")
