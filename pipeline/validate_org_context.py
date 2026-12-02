"""The optional context fields of org files, checked together for validate.py: SEC 8-K events
(validate_sec_events.py) and federal contract awards (validate_contracts.py). Neither is a review flag.
"""
from __future__ import annotations

from datetime import date
from typing import Any, NamedTuple

import pyarrow.parquet as pq

from .util import BUILD
from .validate_contracts import ORG_CONTRACT_KEYS, check_contract_file, check_org_contracts
from .validate_sec_events import ORG_SEC_KEYS, check_org_sec, check_sec_file, counted_trade_days

ORG_CONTEXT_KEYS = ORG_SEC_KEYS | ORG_CONTRACT_KEYS


class Context(NamedTuple):
    sec: dict[str, Any] | None
    sec_days: dict[str, list[date]]
    awards: dict[str, Any] | None
    days: dict[str, list[date]]


def check_context_file(c: Any) -> Context:
    sec, sec_days = check_sec_file(c)
    awards = check_contract_file(c)
    days = sec_days if sec is not None else (counted_trade_days(pq.read_table(
        BUILD / "trades_resolved.parquet", columns=["org", "date", "deleted"]).to_pylist()) if awards is not None else {})
    return Context(sec, sec_days, awards, days)


def check_org_context(c: Any, ctx: Context, oid: str, of: dict[str, Any]) -> None:
    check_org_sec(c, ctx.sec, ctx.sec_days, oid, of)
    check_org_contracts(c, ctx.awards, ctx.days, oid, of)
