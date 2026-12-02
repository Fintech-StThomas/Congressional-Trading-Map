"""The reviewed recipient-to-company crosswalk: pipeline/crosswalk/contract_recipients.csv (docs/federal-contracts.md).

One row links one USAspending recipient UEI to one SEC company (`co:<CIK>`) for a dated span. Only rows with
`reviewed_by` count; a proposed row nobody checked is never applied. `valid_from` / `valid_to` (inclusive ISO dates,
blank = open) date the link, because parent ownership changes: a subsidiary's awards belong to the company only while
it owned it. Reads the CSV; `write` (used by candidates.py) rewrites it, keeping every existing row as it is.
"""
from __future__ import annotations

import csv
import re
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from ..util import CROSSWALK

PATH = CROSSWALK / "contract_recipients.csv"
COLUMNS = ["uei", "recipient_name", "org_id", "relation", "listed_parent", "valid_from", "valid_to", "evidence",
           "note", "reviewed_by", "reviewed_on"]
RELATIONS = ("recipient", "subsidiary")   # the company itself, or an entity USAspending lists under it as parent
UEI = re.compile(r"^[A-Z0-9]{12}$")


@dataclass(frozen=True)
class Link:
    uei: str
    org: str
    start: date
    end: date | None        # None: still linked

    def covers(self, day: date) -> bool:
        return self.start <= day and (self.end is None or day <= self.end)


def read(path: Path = PATH) -> list[dict[str, str]]:
    if not path.exists():
        return []
    with open(path, newline="", encoding="utf-8") as f:
        return [{k: (r.get(k) or "").strip() for k in COLUMNS} for r in csv.DictReader(f)]


def links(rows: list[dict[str, str]], earliest: date) -> list[Link]:
    """The reviewed rows as dated links. Raises ValueError on a malformed reviewed row or on one UEI linked to two
    companies on the same day (unreviewed rows are not checked: they are proposals)."""
    out: list[Link] = []
    for i, r in enumerate(rows, start=2):
        if not r["reviewed_by"]:
            continue
        try:
            start = date.fromisoformat(r["valid_from"]) if r["valid_from"] else earliest
            end = date.fromisoformat(r["valid_to"]) if r["valid_to"] else None
        except ValueError as e:
            raise ValueError(f"contract_recipients.csv line {i}: bad date ({e})") from e
        if (not UEI.match(r["uei"]) or not re.match(r"^co:[1-9][0-9]*$", r["org_id"]) or r["relation"] not in RELATIONS
                or not r["reviewed_on"] or (end is not None and end < start)):
            raise ValueError(f"contract_recipients.csv line {i}: reviewed row is malformed: {r}")
        out.append(Link(r["uei"], r["org_id"], start, end))
    for a in out:
        for b in out:
            if a is not b and a.uei == b.uei and a.org != b.org and a.start <= (b.end or date.max) and b.start <= (a.end or date.max):
                raise ValueError(f"contract_recipients.csv: UEI {a.uei} is linked to {a.org} and {b.org} on overlapping dates")
    return sorted(out, key=lambda x: (x.org, x.uei, x.start))


def write(rows: list[dict[str, str]], path: Path = PATH) -> None:
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLUMNS, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
