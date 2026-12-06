"""Check the trades dataset against the House Clerk's own filing index: python -m pipeline.clerk_index [--years ...].

Report only. Nothing here is published: it writes pipeline/build/clerk_index.json and prints a summary, so a person
can see whether every House periodic transaction report (PTR) the Clerk lists is in the dataset the site is built from.
The Clerk publishes one ZIP a year (`<year>FD.zip`) holding an XML index of every disclosure filed that year; PTRs
carry FilingType "P". Filings are joined by the Clerk's DocID only, an exact key the dataset also stores (`docId`).
Names and districts in the index are never used to attribute a filing to a member (docs/house-clerk-direct.md).
"""
from __future__ import annotations

import argparse
import sys
import zipfile
from collections import Counter
from datetime import date, timedelta
from pathlib import Path
from typing import Any, Iterable
from xml.etree import ElementTree as ET

from .util import BUILD, CACHE, dumps, fetch

INDEX_URL = "https://disclosures-clerk.house.gov/public_disc/financial-pdfs/{year}FD.zip"
PTR = "P"
FIRST_YEAR = 2014          # House PTRs in the dataset are mostly 2014 on (STATUS.md, data sources)
GRACE_DAYS = 7             # a PTR filed this recently and not yet in the dataset is "pending", not "missing"
REPORT = BUILD / "clerk_index.json"


def parse_index(xml: bytes) -> list[dict[str, Any]]:
    """Every filing in one year's XML index: doc_id, filing type, state-district as printed, filing date."""
    rows = []
    for m in ET.fromstring(xml).iter("Member"):
        parts = (m.findtext("FilingDate") or "").strip().split("/")
        filed = date(int(parts[2]), int(parts[0]), int(parts[1])) if len(parts) == 3 else None   # some rows are blank
        rows.append({"doc_id": (m.findtext("DocID") or "").strip(), "type": (m.findtext("FilingType") or "").strip(),
                     "state_district": (m.findtext("StateDst") or "").strip(), "filed": filed})
    return rows


def read_zip(path: Path) -> bytes:
    """The XML member of a Clerk year ZIP (the ZIP also holds a tab-separated copy, which is ignored)."""
    with zipfile.ZipFile(path) as z:
        names = [n for n in z.namelist() if n.lower().endswith(".xml")]
        if len(names) != 1:
            raise ValueError(f"{path.name}: expected one XML index, found {names}")
        return z.read(names[0])


def reconcile(clerk: Iterable[dict[str, Any]], dataset: dict[str, str], as_of: date,
              grace_days: int = GRACE_DAYS) -> dict[str, Any]:
    """Compare the Clerk's PTRs with the dataset's House filings (doc_id -> extraction status).

    missing: listed by the Clerk more than grace_days ago (or with no filing date), absent from the dataset. pending:
    absent but filed within grace_days. failed: present, but the dataset could not extract it. not_in_index: dataset House filings whose DocID
    is in none of the indexes read (amendments or filings the Clerk has since removed; a lead to check, not an error).
    """
    ptrs = {r["doc_id"]: r for r in clerk if r["type"] == PTR}
    cutoff = as_of - timedelta(days=grace_days)
    absent = [ptrs[d] for d in sorted(ptrs) if d not in dataset]
    missing = [r for r in absent if r["filed"] is None or r["filed"] <= cutoff]
    status = Counter(dataset[d] for d in ptrs if d in dataset)
    row = lambda r: {"doc_id": r["doc_id"], "filed": r["filed"] and r["filed"].isoformat(),  # noqa: E731
                     "state_district": r["state_district"]}
    return {
        "as_of": as_of.isoformat(), "grace_days": grace_days, "clerk_ptrs": len(ptrs),
        "in_dataset": sum(status.values()), "dataset_status": dict(sorted(status.items())),
        "missing": [row(r) for r in missing], "pending": [row(r) for r in absent if r["filed"] and r["filed"] > cutoff],
        "undated_ptrs": sum(r["filed"] is None for r in ptrs.values()),
        "failed": sorted(d for d in ptrs if dataset.get(d) == "failed"),
        "not_in_index": sorted(d for d in dataset if d not in ptrs),
        "missing_by_year": dict(sorted(Counter(r["filed"].year if r["filed"] else "undated" for r in missing).items(),
                                       key=str)),
    }


def dataset_filings(hf_root: Path, years: set[int]) -> dict[str, str]:
    """House filings of the dataset snapshot under hf_root: docId -> extractionStatus, for the years asked."""
    import duckdb
    glob = str(hf_root / "data" / "political_filings" / "*.parquet")
    rows = duckdb.connect().execute(f"""select docId, extractionStatus, year(filingDate) from read_parquet('{glob}')
                                        where chamber = 'house'""").fetchall()
    return {str(d): s for d, s, y in rows if y in years}


def latest_hf_root() -> Path:
    """The newest dataset snapshot the trades stage cached (pipeline/.cache/hf/<revision>)."""
    roots = sorted((p for p in (CACHE / "hf").glob("*") if (p / "data" / "political_filings").is_dir()),
                   key=lambda p: p.stat().st_mtime)
    if not roots:
        raise SystemExit("no cached dataset snapshot: run `python -m pipeline.run --stage trades` first, or pass --hf-root")
    return roots[-1]


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    today = date.today()
    p.add_argument("--years", type=int, nargs="+", default=list(range(FIRST_YEAR, today.year + 1)))
    p.add_argument("--hf-root", type=Path, help="dataset snapshot directory (default: newest cached one)")
    a = p.parse_args(argv)
    clerk: list[dict[str, Any]] = []
    sources = []
    for y in a.years:
        # the current year's index grows daily; past years change rarely, refresh weekly
        meta = fetch(INDEX_URL.format(year=y), CACHE / "clerk" / f"{y}FD.zip",
                     max_age=86_400 if y == today.year else 7 * 86_400)
        clerk += parse_index(read_zip(CACHE / "clerk" / f"{y}FD.zip"))
        sources.append({k: meta[k] for k in ("url", "retrieved", "sha256")})
    hf_root = a.hf_root or latest_hf_root()
    rep = reconcile(clerk, dataset_filings(hf_root, set(a.years)), today)
    rep |= {"years": a.years, "dataset_snapshot": hf_root.name, "sources": sources}
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(dumps(rep))
    print(f"Clerk PTRs {rep['clerk_ptrs']}, in dataset {rep['in_dataset']} {rep['dataset_status']}, "
          f"missing {len(rep['missing'])} {rep['missing_by_year']}, pending {len(rep['pending'])}, "
          f"dataset-only {len(rep['not_in_index'])} -> {REPORT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
