"""Check the trades dataset against the House Clerk's own filing index: python -m pipeline.clerk_index [--years ...].

Report only: it writes pipeline/build/clerk_index.json (not published) and prints a summary, so a person can see
whether every House periodic transaction report (PTR) the Clerk lists is in the dataset the site is built from. The
daily job runs it as the `clerk_index` stage (pipeline/run.py), which adds a summary of that report to meta.json
(`meta_line`; contract in docs/house-clerk-direct.md) for /status. The counts in that document are report fields.
The Clerk publishes one ZIP a year (`<year>FD.zip`) holding an XML index of the disclosures it lists under that year
(some rows carry a filing date in another year); PTRs carry
FilingType "P". Filings are joined by the Clerk's DocID only, an exact key the dataset also stores (`docId`).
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

from .util import BUILD, CACHE, SOURCES_DIR, dumps, fetch, read_json

INDEX_URL = "https://disclosures-clerk.house.gov/public_disc/financial-pdfs/{year}FD.zip"
PTR = "P"
FIRST_YEAR = 2014          # House PTRs in the dataset are mostly 2014 on (STATUS.md, data sources)
GRACE_DAYS = 7             # a PTR filed this recently and not yet in the dataset is "pending", not "missing"
REPORT = BUILD / "clerk_index.json"
LINE_DOC_IDS = 100         # missing DocIDs carried in meta.json's line; missing_count gives the total


def parse_index(xml: bytes, index_year: int | None = None) -> list[dict[str, Any]]:
    """Every filing in one year's XML index: doc_id, filing type, state-district as printed, filing date, index year."""
    rows = []
    for m in ET.fromstring(xml).iter("Member"):
        parts = (m.findtext("FilingDate") or "").strip().split("/")
        filed = date(int(parts[2]), int(parts[0]), int(parts[1])) if len(parts) == 3 else None   # some rows are blank
        rows.append({"doc_id": (m.findtext("DocID") or "").strip(), "type": (m.findtext("FilingType") or "").strip(),
                     "state_district": (m.findtext("StateDst") or "").strip(), "filed": filed, "index": index_year})
    return rows


def read_zip(path: Path) -> bytes:
    """The XML member of a Clerk year ZIP (the ZIP also holds a tab-separated copy, which is ignored)."""
    with zipfile.ZipFile(path) as z:
        names = [n for n in z.namelist() if n.lower().endswith(".xml")]
        if len(names) != 1:
            raise ValueError(f"{path.name}: expected one XML index, found {names}")
        return z.read(names[0])


def reconcile(clerk: Iterable[dict[str, Any]], dataset: dict[str, tuple[str, date | None]], as_of: date,
              years: set[int], grace_days: int = GRACE_DAYS,
              lookup: Iterable[dict[str, Any]] = ()) -> dict[str, Any]:
    """Compare the Clerk's PTRs with the dataset's House filings (doc_id -> (extraction status, filing date)).

    clerk holds every row of the indexes read (all filing types); dataset holds every House filing of the snapshot.
    missing: a Clerk PTR filed grace_days or more before as_of (or with no filing date) that is absent from the dataset.
    pending: absent and filed fewer than grace_days before as_of. failed: present, but the dataset could not extract it.
    not_in_index: dataset House filings with a filing year in `years` whose DocID is in no row, of any type, of the
    indexes read, nor in `lookup` (a lead to check, not an error). lookup holds rows of indexes read only for this
    test, never compared: the year before the first one compared lists filings made early in that first year.
    index_years: rows and PTR rows per index read. latest_filed: the newest filing date on each side.
    """
    rows = list(clerk)
    listed = {r["doc_id"] for r in rows} | {r["doc_id"] for r in lookup}
    ptrs = {r["doc_id"]: r for r in rows if r["type"] == PTR}
    cutoff = as_of - timedelta(days=grace_days)
    absent = [ptrs[d] for d in sorted(ptrs) if d not in dataset]
    missing = [r for r in absent if r["filed"] is None or r["filed"] <= cutoff]
    status = Counter(dataset[d][0] for d in ptrs if d in dataset)
    only = sorted(d for d, (_, f) in dataset.items() if f and f.year in years and d not in listed)
    iso = lambda ds: max(ds).isoformat() if ds else None  # noqa: E731
    by_year = lambda ys: dict(sorted(Counter(str(y) for y in ys).items()))  # noqa: E731  (string keys: JSON-safe)
    row = lambda r: {"doc_id": r["doc_id"], "filed": r["filed"] and r["filed"].isoformat(),  # noqa: E731
                     "state_district": r["state_district"]}
    return {
        "as_of": as_of.isoformat(), "grace_days": grace_days, "clerk_rows": len(rows), "clerk_ptrs": len(ptrs),
        "in_dataset": sum(status.values()), "dataset_status": dict(sorted(status.items())),
        "missing": [row(r) for r in missing], "pending": [row(r) for r in absent if r["filed"] and r["filed"] > cutoff],
        "undated_ptrs": sum(r["filed"] is None for r in ptrs.values()),
        "failed": sorted(d for d in ptrs if dataset.get(d, ("",))[0] == "failed"),
        "missing_by_year": by_year(r["filed"].year if r["filed"] else "undated" for r in missing),
        "not_in_index": only, "not_in_index_by_year": by_year(dataset[d][1].year for d in only),
        "index_years": {y: {"rows": n, "ptrs": sum(str(r["index"]) == y and r["type"] == PTR for r in rows)}
                        for y, n in by_year(r["index"] for r in rows).items()},
        "latest_filed": {"clerk_ptrs": iso([r["filed"] for r in ptrs.values() if r["filed"]]),
                         "dataset_house": iso([f for _, f in dataset.values() if f])},
    }


def house_rows(hf_root: Path) -> list[tuple]:
    """Every House filing of the dataset snapshot: (docId, extractionStatus, filingDate, identitySource, memberId)."""
    import duckdb
    glob = (hf_root / "data" / "political_filings" / "*.parquet").as_posix().replace("'", "''")
    return duckdb.connect().execute(f"""select docId, extractionStatus, filingDate, identitySource, memberId
                                        from read_parquet('{glob}') where chamber = 'house'""").fetchall()


def dataset_filings(hf_root: Path) -> dict[str, tuple[str, date | None]]:
    """Every House filing of the dataset snapshot under hf_root: docId -> (extractionStatus, filing date)."""
    return {str(d): (s, f) for d, s, f, _, _ in house_rows(hf_root)}


def dataset_identity(hf_root: Path) -> dict[str, Any]:
    """How the dataset attributes its House filings: counts by identitySource, and the DocIDs with no memberId."""
    rows = house_rows(hf_root)
    return {"filings": len(rows), "by_identity_source": dict(sorted(Counter(str(i) for *_, i, _ in rows).items())),
            "without_member_id": sorted(str(d) for d, *_, m in rows if not m)}


def latest_hf_root() -> Path:
    """The newest dataset snapshot the trades stage cached (pipeline/.cache/hf/<revision>)."""
    roots = sorted((p for p in (CACHE / "hf").glob("*") if (p / "data" / "political_filings").is_dir()),
                   key=lambda p: p.stat().st_mtime)
    if not roots:
        raise SystemExit("no cached dataset snapshot: run `python -m pipeline.run --stage trades` first, or pass --hf-root")
    return roots[-1]


def build_snapshot_root() -> Path:
    """The dataset snapshot this build's trades stage read: the cached directory of the revision it recorded."""
    revision = read_json(SOURCES_DIR / "hf_trades.json")["sources"]["hf_trades"]["revision"]
    root = CACHE / "hf" / str(revision)
    if not (root / "data" / "political_filings").is_dir():
        raise FileNotFoundError(f"dataset snapshot {revision} is not in the download cache")
    return root


def build_report(years: list[int], hf_root: Path, today: date,
                 lookup_years: list[int] | None = None) -> dict[str, Any]:
    """Read the Clerk's index for each year, reconcile it with the snapshot under hf_root, write REPORT, return it.
    lookup_years (default: the year before the first one compared) are read only to look up DocIDs for not_in_index.
    A lookup index that cannot be read is left out and named in lookup_failed; the report's lookup_years lists only
    the ones read. A compared index that cannot be read still fails the report."""
    if lookup_years is None:
        lookup_years = [min(years) - 1] if years else []
    sources: list[dict[str, Any]] = []

    def read(y: int) -> list[dict[str, Any]]:
        # the current year's index grows daily; past years change rarely, refresh weekly
        meta = fetch(INDEX_URL.format(year=y), CACHE / "clerk" / f"{y}FD.zip",
                     max_age=86_400 if y == today.year else 7 * 86_400)
        rows = parse_index(read_zip(CACHE / "clerk" / f"{y}FD.zip"), y)
        sources.append({k: meta[k] for k in ("url", "retrieved", "sha256")})   # only an index actually read
        return rows

    clerk = [r for y in years for r in read(y)]
    lookup: list[dict[str, Any]] = []
    looked, lookup_failed = [], []
    for y in (y for y in lookup_years if y not in years):
        try:
            lookup += read(y)
            looked.append(y)
        except Exception as e:  # noqa: BLE001 - a lookup index only narrows not_in_index; never lose the report for it
            lookup_failed.append({"year": y, "error": f"{type(e).__name__}: {e}"[:200]})
    rep = reconcile(clerk, dataset_filings(hf_root), today, set(years), lookup=lookup)
    rep |= {"years": years, "lookup_years": looked, "lookup_failed": lookup_failed, "dataset_snapshot": hf_root.name,
            "dataset_house": dataset_identity(hf_root), "sources": sources}
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(dumps(rep))
    return rep


def meta_line(rep: dict[str, Any]) -> dict[str, Any]:
    """meta.json.reports.clerk_index: each field is a report field or its length, except missing_doc_ids (the first
    LINE_DOC_IDS DocIDs of missing, in the report's order). No name, state-district or member id."""
    same = ("as_of", "grace_days", "years", "lookup_years", "dataset_snapshot", "clerk_ptrs", "in_dataset",
            "dataset_status", "failed", "missing_by_year", "undated_ptrs", "not_in_index_by_year", "latest_filed",
            "sources")
    return {k: rep[k] for k in same} | {
        "missing_count": len(rep["missing"]), "missing_doc_ids": [r["doc_id"] for r in rep["missing"][:LINE_DOC_IDS]],
        "pending_count": len(rep["pending"]), "not_in_index_count": len(rep["not_in_index"])}


def run() -> dict[str, Any]:
    """The daily-job stage's work: check every index year against this build's snapshot; return the meta.json line."""
    today = date.today()
    hf_root = build_snapshot_root()
    return meta_line(build_report(list(range(FIRST_YEAR, today.year + 1)), hf_root, today))


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    today = date.today()
    p.add_argument("--years", type=int, nargs="+", default=list(range(FIRST_YEAR, today.year + 1)))
    p.add_argument("--lookup-years", type=int, nargs="*", default=None,
                   help="indexes read only to look up not_in_index DocIDs (default: the year before the first --years)")
    p.add_argument("--hf-root", type=Path, help="dataset snapshot directory (default: newest cached one)")
    a = p.parse_args(argv)
    rep = build_report(a.years, a.hf_root or latest_hf_root(), today, a.lookup_years)
    print(f"Clerk PTRs {rep['clerk_ptrs']}, in dataset {rep['in_dataset']} {rep['dataset_status']}, "
          f"missing {len(rep['missing'])} {rep['missing_by_year']}, pending {len(rep['pending'])}, "
          f"dataset-only {len(rep['not_in_index'])} {rep['not_in_index_by_year']} -> {REPORT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
