"""Propose rows for pipeline/crosswalk/contract_recipients.csv, for a person to review (docs/federal-contracts.md).

`python -m pipeline.contracts.candidates [--org co:N ...]`. For each traded SEC company (trades_resolved.parquet, else
every `co:` company in companies.json) it searches USAspending for $10M+ contract awards since CONTRACTS_FROM and
proposes each recipient UEI that is either named exactly like the company (normalised) or listed by USAspending
with the company as parent. That name test only chooses what a reviewer looks at: proposed rows have no `reviewed_by`
and the pipeline ignores them until a person checks the entity and its dates of ownership and signs the row.
Existing rows are never changed; a (UEI, company) pair already in the file is not proposed again.
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from typing import Any

from .. import config as K
from ..util import BUILD, clean_sec_name, normalise_name, read_json
from . import api, crosswalk

MIN_NAME_CHARS = 3        # shorter normalised names match too much to be worth a reviewer's time
MAX_PROFILES = 300        # recipient profiles read per company


def targets(only: list[str]) -> dict[str, str]:
    """org id -> normalised SEC name; names shared by two companies are dropped (ambiguous)."""
    companies = read_json(BUILD / "companies.json")
    traded: set[str] | None = None
    if (BUILD / "trades_resolved.parquet").exists():
        import pyarrow.parquet as pq
        traded = {o for o in pq.read_table(BUILD / "trades_resolved.parquet", columns=["org"]).column("org").to_pylist() if o}
    names = {o: normalise_name(clean_sec_name(c["name"])) for o, c in companies.items()
             if o.startswith("co:") and (traded is None or o in traded) and (not only or o in only)}
    count = Counter(names.values())
    return {o: n for o, n in sorted(names.items()) if len(n) >= MIN_NAME_CHARS and count[n] == 1}


def propose(org: str, name: str, today: date) -> tuple[list[dict[str, str]], bool]:
    rows, truncated = api.award_search(name, K.CONTRACTS_FROM, today.isoformat(), K.CONTRACTS_HISTORY_MAX_AGE)
    by_uei: dict[str, dict[str, Any]] = defaultdict(lambda: {"names": Counter(), "n": 0, "total": 0.0, "dates": []})
    for a in rows:
        uei = (a.get("Recipient UEI") or "").strip().upper()
        if not crosswalk.UEI.match(uei):
            continue
        g = by_uei[uei]
        g["names"][a.get("Recipient Name") or ""] += 1
        g["rid"] = a.get("recipient_id") or g.get("rid")
        g["n"] += 1
        g["total"] += a.get("Award Amount") or 0
        g["dates"].append((a.get("Base Obligation Date") or "")[:10])
    out, profiles = [], 0
    for uei, g in sorted(by_uei.items(), key=lambda kv: -kv[1]["total"]):
        rname = g["names"].most_common(1)[0][0]
        relation, parent = None, ""
        if normalise_name(rname) == name:
            relation = "recipient"
        elif g.get("rid") and profiles < MAX_PROFILES:
            profiles += 1
            prof = api.recipient_profile(g["rid"])
            listed = [prof.get("parent_name")] + [p.get("parent_name") for p in prof.get("parents") or []]
            parent = next((p for p in listed if p and normalise_name(p) == name), "")
            relation = "subsidiary" if parent else None
        if relation is None:
            continue
        dates = sorted(d for d in g["dates"] if d)
        how = "exact normalised name" if relation == "recipient" else f"USAspending lists parent '{parent}'"
        out.append({"uei": uei, "recipient_name": rname, "org_id": org, "relation": relation, "listed_parent": parent,
                    "valid_from": "", "valid_to": "",
                    "evidence": api.RECIPIENT_PAGE.format(g["rid"]) if g.get("rid") else "",
                    "note": (f"Proposed {today}: {how}; {g['n']} awards of $10M+ totalling ${g['total'] / 1e6:,.1f}M signed "
                             f"{dates[0] if dates else '?'} to {dates[-1] if dates else '?'}. Check the entity and the dates "
                             "the company owned it before signing."),
                    "reviewed_by": "", "reviewed_on": ""})
    return out, truncated


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--org", action="append", default=[], help="only these org ids (repeatable)")
    args = ap.parse_args(argv)
    today = date.today()
    want = targets(args.org)
    existing = crosswalk.read()
    have = {(r["uei"], r["org_id"]) for r in existing}
    print(f"contracts candidates: {len(want)} companies to search", flush=True)
    new: list[dict[str, str]] = []
    truncated: list[str] = []
    with ThreadPoolExecutor(K.CONTRACTS_WORKERS) as pool:
        for i, ((org, _), (rows, trunc)) in enumerate(zip(want.items(), pool.map(lambda kv: propose(kv[0], kv[1], today), want.items())), 1):
            new += [r for r in rows if (r["uei"], r["org_id"]) not in have]
            truncated += [org] if trunc else []
            if i % 200 == 0:
                print(f"  {i}/{len(want)} companies, {len(new)} proposed rows", flush=True)
    crosswalk.write(existing + sorted(new, key=lambda r: (r["org_id"], r["relation"], r["uei"])))
    print(f"contracts candidates: {len(new)} new rows proposed for {len({r['org_id'] for r in new})} companies "
          f"(unreviewed, ignored until signed); search truncated for {len(truncated)}: {truncated[:10]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
