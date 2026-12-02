"""The window rule for OrgFile.contract_awards (docs/federal-contracts.md): a company's federal contract awards signed
within CONTRACT_WINDOW_DAYS days either side of the transaction date of any counted trade in it. Context only, never
a review flag. Pure functions plus `load`; used by the assembler and by validate_contracts.py.

A company gets `contract_awards` and `contract_coverage` only when contract_awards.json lists it (the stage ran with
PT_ENABLE_CONTRACTS=1 and the company has reviewed crosswalk rows with no failed lookup). Without them the site says
nothing about contracts for that company, never "no contracts".
"""
from __future__ import annotations

from typing import Any, Iterable
from datetime import date

from ..config import CONTRACT_WINDOW_DAYS
from ..sec_events.window import in_window
from ..util import BUILD, read_json

PATH = BUILD / "contract_awards.json"
AWARD_KEYS = ("id", "piid", "date", "amount", "agency", "subagency", "description", "recipient")


def load() -> dict[str, Any] | None:
    """contract_awards.json, or None when the stage did not write it (off, failed, or not run)."""
    return read_json(PATH) if PATH.exists() else None


def org_fields(doc: dict[str, Any] | None, org_id: str, trade_dates: Iterable[date]) -> dict[str, Any]:
    """{"contract_coverage", "contract_awards"} for one org file, or {} when the company is not in the award data.
    Awards keep only the published keys (the recipient UEI stays in the build file)."""
    org = (doc or {}).get("orgs", {}).get(org_id)
    if org is None:
        return {}
    near = in_window(org["awards"], trade_dates, CONTRACT_WINDOW_DAYS)
    return {"contract_coverage": org["coverage"], "contract_awards": [{k: a[k] for k in AWARD_KEYS} for a in near]}
