"""Validate web/public/data against docs/data-dictionary.md: python -m pipeline.validate.

Reads the published tree and pipeline/build/trades*.parquet. Checks (a) the schema of every output file, (b)
invariants: row counts across joins, evidence and endpoints, by_year sums and order, owner never defaulted, ledger
completeness and caps, the Case rule re-derived from published edges, cross-file counts (members, wall, wall-years, org
index, meta), 8-K events and contracts (validate_org_context), review flags (validate_flags), no minor's name in trade text; and
writes (c) a reproducible sample of 25 trades for hand checking (pipeline/build/validation_sample.csv). Exits non-zero on any failure.
"""
from __future__ import annotations

import csv
import random
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Callable

import pyarrow.parquet as pq

from .assemble import case_ok, shard
from .config import BOARD_EDGES, FORMER_MEMBER_LEDGER_ROWS, LATE_DAYS, LEDGER_ONLY_TYPES, MAX_EVIDENCE, MONEY_EDGES_PER_MEMBER, ORG_INDEX_TOP, SAMPLE_SEED, SAMPLE_SIZE
from .contract import FAMILY, MEMBER_LEDGER_COLS, ORG_INDEX_COLS, ORG_TIE_COLS, PARTIES, SPLIT_MEASURES, TRADE_COLUMNS, WALL_COLS, WALL_YEARS_COLS
from .assemble.orgs import year_party
from .edges import edge_id, sum_amounts
from .holdings.rules import redact_beneficiary
from .util import BUILD, OUT, read_json
from .validate_delays import check_delays
from .validate_fec_conduits import check_conduits
from .validate_flags import check_flags
from .validate_fec_spending import check_campaign_finance, load_links
from .validate_org_context import ORG_CONTEXT_KEYS, check_context_file, check_org_context
from .validate_trade_amendments import check_folding, check_trade_file, counted_rows, lag_null_is_valid

OWNERS = {"self", "spouse", "joint", "dependent", "unspecified"}
ACTIONS = {"buy", "sell", "exchange", "other"}
CLASSES = {"stock", "option", "fund", "bond", "crypto", "private", "other", "unknown"}
ORG_KINDS = {"company", "pac", "party", "super_pac", "committee", "lobby", "other"}
TICKER_SOURCES = {"printed", "resolved", None}


class Checker:
    def __init__(self) -> None:
        self.errors: dict[str, list[str]] = defaultdict(list)
        self.checks = 0

    def check(self, ok: bool, rule: str, detail: str) -> None:
        self.checks += 1
        if not ok:
            self.errors[rule].append(detail)

    def report(self) -> int:
        for rule, items in sorted(self.errors.items()):
            print(f"FAIL {rule}: {len(items)} problems, e.g. {items[:3]}")
        print(f"{self.checks} checks, {sum(len(v) for v in self.errors.values())} failures")
        return 1 if self.errors else 0


def is_date(v: Any) -> bool:
    return isinstance(v, str) and len(v) == 10 and v[4] == "-" and v[7] == "-"


def is_num(v: Any) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def opt(pred: Callable[[Any], bool]) -> Callable[[Any], bool]:
    return lambda v: v is None or pred(v)


def shape(c: Checker, obj: Any, spec: dict[str, Callable[[Any], bool]], where: str) -> None:
    if not isinstance(obj, dict):
        c.check(False, "schema", f"{where}: not an object")
        return
    c.check(set(obj) == set(spec), "schema", f"{where}: keys {sorted(set(obj) ^ set(spec))}")
    for k, pred in spec.items():
        if k in obj:
            c.check(pred(obj[k]), "schema", f"{where}.{k}={str(obj[k])[:60]}")


AMOUNT = {"low": opt(is_num), "high": opt(is_num), "exact": opt(is_num)}
NODE = {"kind": lambda v: v in ("member", "org"), "id": lambda v: isinstance(v, str) and bool(v)}
MEMBER_SUMMARY = {
    "id": lambda v: isinstance(v, str), "name": lambda v: isinstance(v, str), "first": lambda v: isinstance(v, str),
    "last": lambda v: isinstance(v, str), "party": lambda v: v in ("D", "R", "I"), "state": lambda v: isinstance(v, str) and len(v) == 2,
    "chamber": lambda v: v in ("sen", "rep"), "district": opt(lambda v: isinstance(v, int)), "current": lambda v: isinstance(v, bool),
    "served": lambda v: isinstance(v, list) and len(v) == 2 and is_date(v[0]) and opt(is_date)(v[1]),
    "photo": lambda v: isinstance(v, bool), "counts": lambda v: isinstance(v, dict) and set(v) == {"trades", "orgs", "members", "cases"},
}
ORG_SUMMARY = {"id": lambda v: isinstance(v, str), "name": lambda v: isinstance(v, str), "kind": lambda v: v in ORG_KINDS,
               "ticker": opt(lambda v: isinstance(v, str)), "cik": opt(lambda v: isinstance(v, int)),
               "sector": opt(lambda v: isinstance(v, str)), "degree": lambda v: isinstance(v, int) and v >= 1,
               "split": lambda v: isinstance(v, dict) and set(v) <= set(SPLIT_MEASURES) and all(
                   set(x) == set(PARTIES) and all(isinstance(c, list) and len(c) == 2 and isinstance(c[0], int)
                                                  and (c[1] is None if m == "traded" else is_num(c[1])) for c in x.values())
                   for m, x in v.items())}
SPLIT_TYPE = {"given": "pac_money", "support": "outside_spending", "oppose": "outside_spending", "traded": "traded"}


def tie_party_bounds(r: dict[str, Any], terms: list[dict[str, Any]], latest: str) -> set[str]:
    """Parties the member held (party at the time, `assemble.year_party`) in any year from the tie's first to last
    year. A tie's split parties must be a non-empty subset of this; when it has one element the tie is forced."""
    a, b = int(str(r["first"])[:4]), int(str(r["last"])[:4])
    return {year_party(terms, y, latest)[0] for y in range(a, b + 1)}


def check_split(c: Checker, of: dict[str, Any], ties: list[dict[str, Any]], party: dict[str, str],
                terms: dict[str, list[dict[str, Any]]], where: str) -> None:
    """Split totals equal the sum of the org's ties (listed ties plus ledger_totals for the rest), and the party
    figures are consistent with the member's party at the time of each listed tie."""
    split, lt = of["org"].get("split", {}), of["ledger_totals"]
    for t in ("pac_money", "outside_spending", "traded"):
        listed = [r for r in ties if r["type"] == t]
        measures = [m for m in SPLIT_MEASURES if SPLIT_TYPE[m] == t]
        n_split = sum(n for m in measures for n, _ in split.get(m, {}).values())
        n_edges = len(listed) + lt.get(t, {}).get("edges", 0)
        # a tie counts its member under each party held during it: at most len(PARTIES) per tie
        c.check((n_split == 0) == (n_edges == 0) and n_split <= n_edges * len(PARTIES), "split members bounded by ties",
                f"{where}:{t}")
        if t != "traded":
            total = sum(r["exact"] or r["high"] or r["low"] or 0 for r in listed) + (lt.get(t, {}).get("exact") or 0)
            got = sum(d for m in measures for _, d in split.get(m, {}).values())
            c.check(abs(total - got) < 0.5, "split dollars equal the sum of ties", f"{where}:{t} {got} vs {total}")
        if listed and t not in lt:
            # every tie of this type is listed: re-derive bounds per party (support/oppose pooled for outside money)
            forced: dict[str, set[str]] = {p: set() for p in PARTIES}
            possible: dict[str, set[str]] = {p: set() for p in PARTIES}
            forced_d: Counter[str] = Counter()
            possible_d: Counter[str] = Counter()
            for r in listed:
                ps = tie_party_bounds(r, terms[r["member"]], party[r["member"]])
                for p in ps:
                    possible[p].add(r["member"])
                    possible_d[p] += r["exact"] or r["high"] or r["low"] or 0
                if len(ps) == 1:
                    (p,) = ps
                    forced[p].add(r["member"])
                    forced_d[p] += r["exact"] or r["high"] or r["low"] or 0
            for p in PARTIES:
                n = sum(split.get(m, {}).get(p, [0, 0])[0] for m in measures)
                d = sum(split.get(m, {}).get(p, [0, 0])[1] or 0 for m in measures)
                lo = len(forced[p]) if len(measures) == 1 else 0
                c.check(lo <= n <= len(possible[p]) * len(measures), "split member counts within the party at the time of listed ties",
                        f"{where}:{t}:{p}")
                if t != "traded":
                    c.check(forced_d[p] - 0.5 <= d <= possible_d[p] + 0.5, "split dollars within the party at the time of listed ties",
                            f"{where}:{t}:{p} {d}")


def check_wall(c: Checker, wall: Any, members_list: list[dict[str, Any]]) -> None:
    ok = isinstance(wall, dict) and wall.get("cols") == WALL_COLS and isinstance(wall.get("rows"), list)
    c.check(ok, "schema", "wall.json columnar")
    if not ok:
        return
    rows = [dict(zip(WALL_COLS, r)) for r in wall["rows"]]
    c.check([r["id"] for r in rows] == sorted(m["id"] for m in members_list), "wall.json: one row per member, by id", "")
    by_id = {m["id"]: m for m in members_list}
    for r in rows:
        m = by_id.get(r["id"])
        c.check(m is not None and r["party"] == m["party"] and r["chamber"] == m["chamber"] and r["state"] == m["state"]
                and bool(r["current"]) == m["current"] and bool(r["photo"]) == m["photo"]
                and r["cases"] == m["counts"]["cases"] and r["trades"] == m["counts"]["trades"]
                and r["orgs"] == m["counts"]["orgs"], "wall.json rows match members.json", r["id"])
        c.check(all(is_num(r[k]) and r[k] >= 0 for k in ("pac", "support", "oppose")), "schema", f"wall:{r['id']} dollars")


def check_wall_years(c: Checker, wy: Any, wall: Any, cases: list[dict[str, Any]]) -> None:
    """wall-years.json: one row per wall row; per-year sums equal wall.json's all-time totals (trades, PAC dollars,
    outside spending against); cases active in a year never exceed the member's cases, and each case's window is
    counted in every year of it."""
    ok = isinstance(wy, dict) and wy.get("cols") == WALL_YEARS_COLS and isinstance(wy.get("rows"), list)
    c.check(ok, "schema", "wall-years.json columnar")
    if not ok or not isinstance(wall, dict):
        return
    lo, hi = wy["years"]
    walls = {r[0]: dict(zip(WALL_COLS, r)) for r in wall["rows"]}
    c.check([r[0] for r in wy["rows"]] == sorted(walls), "wall-years.json: one row per wall row, by id", "")
    span: Counter[tuple[str, int]] = Counter()
    for k in cases:
        for y in range(k["years"][0], k["years"][1] + 1):
            span[(k["member"], y)] += 1
    for r in wy["rows"]:
        row = dict(zip(WALL_YEARS_COLS, r))
        w = walls.get(row["id"])
        if w is None:
            continue
        where = f"wall-years:{row['id']}"
        c.check(all(isinstance(t, list) and len(t) == 5 and lo <= t[0] <= t[1] and t[2] in ("sen", "rep") and t[3] in PARTIES
                    for t in row["terms"]), "schema", f"{where} terms")
        pairs = {k: list(zip(row[k][::2], row[k][1::2])) for k in ("cases", "trades", "pac", "oppose")}
        c.check(all(len(row[k]) % 2 == 0 and all(v != 0 for _, v in pairs[k]) and [y for y, _ in pairs[k]] == sorted({y for y, _ in pairs[k]})
                    for k in pairs), "schema", f"{where} sparse year arrays")
        c.check(sum(v for _, v in pairs["trades"]) == w["trades"], "wall-years trades by year sum to wall.json", where)
        for k in ("pac", "oppose"):
            got = sum(v for _, v in pairs[k])
            c.check(abs(got - w[k]) <= 0.5 * max(1, len(pairs[k])), f"wall-years {k} by year sum to wall.json", f"{where} {got} vs {w[k]}")
        c.check(all(v <= w["cases"] and v == span[(row["id"], y)] for y, v in pairs["cases"]), "wall-years cases match cases.json windows", where)


def check_org_index(c: Checker, idx: Any, orgs_by_id: dict[str, dict[str, Any]]) -> None:
    ok = isinstance(idx, dict) and idx.get("cols") == ORG_INDEX_COLS and set(idx) == {"cols", "rows", "by_members", "by_dollars"}
    c.check(ok, "schema", "org-index.json")
    if not ok:
        return
    rows = [dict(zip(ORG_INDEX_COLS, r)) for r in idx["rows"]]
    c.check([r["id"] for r in rows] == sorted({r["id"] for r in rows}), "org-index rows unique, by id", "")
    for key, val in (("by_members", lambda r: sum(r[f"members_{p}"] for p in PARTIES)),
                     ("by_dollars", lambda r: sum(r[f"dollars_{p}"] for p in PARTIES))):
        order = [val(rows[i]) for i in idx[key]]
        c.check(len(idx[key]) <= ORG_INDEX_TOP and order == sorted(order, reverse=True), f"org-index {key} ranked", key)
    for r in rows:
        o = orgs_by_id.get(r["id"])
        c.check(o is not None and o["name"] == r["name"] and o["degree"] == r["degree"], "org-index rows match orgs.json", r["id"])
        if o is not None:
            given = o["split"].get("given", {})
            c.check(all(r[f"dollars_{p}"] <= given.get(p, [0, 0])[1] + 0.5 for p in PARTIES)
                    and all(r[f"members_{p}"] <= o["degree"] for p in PARTIES),
                    "org-index current figures within all-time split", r["id"])
CASE = {"id": lambda v: isinstance(v, str), "member": lambda v: isinstance(v, str), "org": lambda v: isinstance(v, str),
        "types": lambda v: isinstance(v, list) and len(v) >= 2, "edges": lambda v: isinstance(v, list) and len(v) >= 2,
        "years": lambda v: isinstance(v, list) and len(v) == 2 and v[0] <= v[1], "score": is_num, "money": is_num, "trades": lambda v: isinstance(v, int)}


def check_edge(c: Checker, e: dict[str, Any], where: str, sources: set[str], members: set[str], orgs: set[str]) -> None:
    shape(c, e, {
        "id": lambda v: isinstance(v, str) and len(v) == 12, "type": lambda v: v in FAMILY,
        "family": lambda v: v in ("money", "holding", "people", "context"), "basis": lambda v: v in ("filed", "derived"),
        "from": lambda v: isinstance(v, dict), "to": lambda v: isinstance(v, dict), "directed": lambda v: isinstance(v, bool),
        "via": opt(lambda v: isinstance(v, dict) and isinstance(v.get("id"), str) and isinstance(v.get("name"), str)),
        "amount": lambda v: isinstance(v, dict), "count": lambda v: isinstance(v, int) and v >= 1,
        "first": is_date, "last": is_date, "by_year": lambda v: isinstance(v, list) and bool(v),
        "evidence": lambda v: isinstance(v, list) and 1 <= len(v) <= MAX_EVIDENCE, "evidence_total": lambda v: isinstance(v, int),
        "stat": opt(lambda v: isinstance(v, dict)), "weak": lambda v: isinstance(v, bool), "note": opt(lambda v: isinstance(v, str)),
    }, where)
    if set(e) < {"id", "type", "from", "to", "evidence", "by_year", "amount", "count"}:
        return
    eid = e["id"]
    shape(c, e["from"], NODE, f"{where}.from")
    shape(c, e["to"], NODE, f"{where}.to")
    shape(c, e["amount"], AMOUNT, f"{where}.amount")
    c.check(FAMILY.get(e["type"]) == e["family"], "edge family matches type", eid)
    c.check(e["id"] == edge_id(e["type"], e["from"], e["to"], e["via"]), "edge id is sha1(type|from|to[|via])", eid)
    c.check((e["basis"] == "derived") == (e["stat"] is not None), "derived edges carry stat, filed do not", eid)
    if e["stat"] is not None:
        c.check({"observed", "expected", "lift", "method"} <= set(e["stat"]), "schema", f"{eid}.stat")
    c.check(e["directed"] or e["from"]["id"] <= e["to"]["id"], "undirected edges ordered", eid)
    c.check(e["first"] <= e["last"], "first <= last", eid)
    c.check(e["evidence_total"] >= len(e["evidence"]), "evidence_total >= evidence", eid)
    for i, ev in enumerate(e["evidence"]):
        shape(c, ev, {"label": lambda v: isinstance(v, str) and bool(v), "date": opt(is_date),
                      "url": opt(lambda v: isinstance(v, str) and v.startswith("http")), "source": lambda v: isinstance(v, str),
                      "record": opt(lambda v: isinstance(v, str))}, f"{eid}.evidence[{i}]")
        c.check(ev.get("source") in sources, "evidence source listed in meta.json", f"{eid}:{ev.get('source')}")
    for end in (e["from"], e["to"]):
        known = end.get("id") in (members if end.get("kind") == "member" else orgs)
        c.check(known, "edge endpoint exists", f"{eid}:{end.get('id')}")
    for i, y in enumerate(e["by_year"]):
        shape(c, y, {"y": lambda v: isinstance(v, int), "n": lambda v: isinstance(v, int) and v >= 1, **AMOUNT}, f"{eid}.by_year[{i}]")
    c.check(sum(y.get("n", 0) for y in e["by_year"]) == e["count"], "by_year n sums to count", eid)
    ys = [y.get("y") for y in e["by_year"]]
    c.check(ys == sorted(set(ys)), "by_year years unique and ascending", eid)
    c.check(sum_amounts(e["by_year"]) == {k: e["amount"][k] for k in ("low", "high", "exact")}, "by_year amounts sum to totals", eid)


def check_table(c: Checker, table: Any, cols: list[str], where: str) -> list[dict[str, Any]]:
    ok = isinstance(table, dict) and table.get("cols") == cols and isinstance(table.get("rows"), list)
    c.check(ok, "schema", f"{where} columnar table")
    if not ok:
        return []
    for r in table["rows"]:
        c.check(isinstance(r, list) and len(r) == len(cols), "schema", f"{where} row width")
    return [dict(zip(cols, r)) for r in table["rows"]]


def check_member_ledger(c: Checker, mf: dict[str, Any], where: str, orgs: set[str], members: set[str]) -> None:
    rows = check_table(c, mf["ledger"], MEMBER_LEDGER_COLS, f"{where}.ledger")
    for row in rows:
        c.check(FAMILY.get(row["type"]) == "money" or row["type"] in LEDGER_ONLY_TYPES, "ledger rows are money or ledger-only ties", f"{where}:{row['type']}")
        c.check(row["other"] in (members if row["kind"] == "member" else orgs), "ledger endpoint exists", f"{where}:{row['other']}")
        c.check(row["dir"] in ("in", "out", "both") and row["count"] >= 1, "schema", f"{where} ledger dir/count")
    per_type = Counter(r["type"] for r in rows)
    totals = {t: v["edges"] for t, v in mf["ledger_totals"].items()}
    if mf["member"]["current"]:
        c.check(dict(per_type) == totals, "current members: ledger is complete (matches ledger_totals)", where)
    else:
        money_total = sum(n for t, n in totals.items() if t not in LEDGER_ONLY_TYPES)
        c.check(sum(1 for r in rows if r["type"] not in LEDGER_ONLY_TYPES) == min(money_total, FORMER_MEMBER_LEDGER_ROWS)
                and all(per_type[t] <= n for t, n in totals.items()), "former members: ledger is the largest rows", where)
    sizes = [r["exact"] or r["high"] or r["low"] or 0 for r in rows if r["type"] not in LEDGER_ONLY_TYPES]
    c.check(sizes == sorted(sizes, reverse=True), "ledger rows largest first", where)


def check_trades(c: Checker, mf: dict[str, Any], where: str, orgs: set[str]) -> int:
    t = mf
    check_trade_file(c, t, where)
    c.check(t.get("cols") == TRADE_COLUMNS, "schema", f"{where}.trades.cols")
    prev = None
    for r in t.get("rows", []):
        row = dict(zip(TRADE_COLUMNS, r))
        c.check(len(r) == len(TRADE_COLUMNS), "schema", f"{where}.trade width")
        c.check(not redact_beneficiary(row["asset"], row["owner"])[1], "no minor's name in trade asset text", row["id"])
        c.check(row["owner"] in OWNERS and row["action"] in ACTIONS and row["asset_class"] in CLASSES
                and row["ticker_source"] in TICKER_SOURCES, "trade enums", f"{where}:{row['id']}")
        c.check(opt(is_date)(row["date"]) and opt(is_date)(row["available"]), "schema", f"{where}:{row['id']} dates")
        c.check(row["low"] is None or row["high"] is None or row["low"] <= row["high"], "trade low <= high", row["id"])
        c.check(lag_null_is_valid(row, t), "lag null iff a date is missing or the lag is withheld (TradeFile.lag_withheld)", row["id"])
        c.check(row["late"] is None if row["lag_days"] is None else row["late"] == (row["lag_days"] > LATE_DAYS), "late = lag_days > 45", row["id"])
        c.check(row["doc"] in mf["filings"], "trade doc has a filing URL", row["id"])
        c.check(row["org"] is None or row["org"] in orgs, "trade org exists", f"{row['id']}:{row['org']}")
        c.check((row["org"] is None) == (row["ticker"] is None) or (row["org"] is None and row["id"] in (t.get("not_counted") or {})), "org resolved iff ticker present (a not-counted trade may have none)", row["id"])
        key = (row["date"] or "", row["id"])
        c.check(prev is None or key <= prev, "trades newest first", row["id"])
        prev = key
    return len(counted_rows(t))


def check_cases(c: Checker, cases: list[dict[str, Any]], edges: dict[str, dict[str, Any]],
                case_counts: dict[str, int]) -> None:
    """Re-derive the Case rule from the published edges: every case edge joins the case's member and org, is filed,
    has one of the case's types and covers the case window; the types satisfy the rule; counts match members.json."""
    per_member: Counter[str] = Counter()
    for k in cases:
        per_member[k["member"]] += 1
        es = [edges[i] for i in k["edges"] if i in edges]
        ok = len(es) == len(k["edges"]) and all(
            {e["from"]["id"], e["to"]["id"]} == {k["member"], k["org"]} and e["basis"] == "filed" and e["type"] in k["types"]
            for e in es)
        c.check(ok, "case edges join the case's member and org", k["id"])
        c.check(ok and {e["type"] for e in es} == set(k["types"]) and case_ok(k["types"]), "case types satisfy the case rule", k["id"])
        for t in k["types"]:
            span = [e for e in es if e["type"] == t]
            c.check(bool(span) and min(int(e["first"][:4]) for e in span) <= k["years"][0]
                    and max(int(e["last"][:4]) for e in span) >= k["years"][1], "case window inside every type's span", k["id"])
        c.check(k["score"] == len(k["types"]), "case score = number of types", k["id"])
    c.check(dict(per_member) == {m: n for m, n in case_counts.items() if n}, "cases per member match members.json counts", "")


def check_owner_never_defaulted(c: Checker) -> None:
    t = pq.read_table(BUILD / "trades_resolved.parquet", columns=["id", "owner", "owner_raw"]).to_pylist()
    for r in t:
        c.check((r["owner"] == "self") == (r["owner_raw"] == "self"), "owner self only when filed as self", r["id"])
        c.check(r["owner_raw"] is not None or r["owner"] == "unspecified", "unlabelled owner is unspecified", r["id"])


def write_sample() -> Path:
    rows = pq.read_table(BUILD / "trades_resolved.parquet").to_pylist()
    rows.sort(key=lambda r: r["id"])
    sample = random.Random(SAMPLE_SEED).sample(rows, SAMPLE_SIZE)
    path = BUILD / "validation_sample.csv"
    cols = ["id", "member", "chamber", "date", "available", "owner", "owner_raw", "action", "partial", "ticker",
            "ticker_source", "asset", "asset_class", "asset_type_raw", "low", "high", "org", "url"]
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(cols + ["checked_by", "matches_filing", "comment"])
        for r in sorted(sample, key=lambda r: r["id"]):
            w.writerow([r[k] for k in cols] + ["", "", ""])
    return path


def main() -> int:
    c = Checker()
    meta = read_json(OUT / "meta.json")
    sources = set(meta["sources"])
    members_list = read_json(OUT / "members.json")
    orgs_list = read_json(OUT / "orgs.json")
    members, orgs = {m["id"] for m in members_list}, {o["id"] for o in orgs_list}
    for m in members_list:
        shape(c, m, MEMBER_SUMMARY, f"members.json:{m.get('id')}")
    for o in orgs_list:
        shape(c, o, ORG_SUMMARY, f"orgs.json:{o.get('id')}")
    c.check(len(orgs) == len(orgs_list) and len(members) == len(members_list), "ids unique in summaries", "")
    orgs_by_id = {o["id"]: o for o in orgs_list}
    party = {m["id"]: m["party"] for m in members_list}
    check_wall(c, read_json(OUT / "wall.json"), members_list)
    check_org_index(c, read_json(OUT / "org-index.json"), orgs_by_id)
    cases = read_json(OUT / "cases.json")
    check_wall_years(c, read_json(OUT / "wall-years.json"), read_json(OUT / "wall.json"), cases)
    for k in cases:
        shape(c, k, CASE, f"cases.json:{k.get('id')}")

    links = load_links()
    seen_edges: dict[str, dict[str, Any]] = {}
    full_pairs: set[tuple[str, str]] = set()
    terms: dict[str, list[dict[str, Any]]] = {}
    trade_rows = 0
    published_trades: dict[str, dict[str, Any]] = {}
    trade_summaries: dict[str, dict[str, Any]] = {}
    for mid in sorted(members):
        mf = read_json(OUT / "members" / f"{mid}.json")
        where = f"members/{mid}"
        c.check(set(mf) == {"member", "edges", "board", "nodes", "ledger", "ledger_totals", "trade_summary", "cases", "campaign_finance", "coverage"}, "schema", f"{where} keys")
        c.check(mf["member"]["id"] == mid, "member file id", where)
        check_campaign_finance(c, mf.get("campaign_finance"), where, mid, mf["member"]["fec_ids"], links)
        terms[mid] = mf["member"]["terms"]
        for e in mf["edges"]:
            check_edge(c, e, where, sources, members, orgs)
            c.check(mid in (e["from"]["id"], e["to"]["id"]), "member file edges touch the member", f"{where}:{e['id']}")
            seen_edges[e["id"]] = e
            full_pairs.add((mid, e["id"]))
            c.check(e["type"] not in LEDGER_ONLY_TYPES, "ledger-only types are not full edges", e["id"])
            for end in (e["from"], e["to"]):
                c.check(end["id"] == mid or end["id"] in mf["nodes"], "member nodes cover full edges", f"{where}:{end['id']}")
        ids = {e["id"] for e in mf["edges"]}
        case_ids = {i for k in mf["cases"] for i in k["edges"]}
        n_money = sum(1 for e in mf["edges"] if e["family"] == "money" and e["id"] not in case_ids)
        c.check(n_money <= MONEY_EDGES_PER_MEMBER, "money full edges within the per-member cap (plus Case edges)", where)
        c.check(len(mf["cases"]) == mf["member"]["counts"]["cases"], "member file cases match counts", where)
        c.check(len(mf["board"]) <= BOARD_EDGES and set(mf["board"]) <= ids, "board: <= 12 ids of full edges", where)
        check_member_ledger(c, mf, where, orgs, members)
        tf = read_json(OUT / "trades" / f"{mid}.json") if (OUT / "trades" / f"{mid}.json").exists() else None
        n = check_trades(c, tf, f"trades/{mid}", orgs) if tf is not None else 0
        published_trades[mid] = tf if tf is not None and "rows" in tf else {"rows": []}
        trade_summaries[mid] = mf["trade_summary"]
        trade_rows += n
        c.check(mf["member"]["counts"]["trades"] == n == mf["trade_summary"]["count"] and mf["trade_summary"].get("listed") == len(published_trades[mid]["rows"]) >= n, "trade counts match trades file (count = counted rows, listed = all rows >= count)", where)
        for cov in mf["coverage"]:
            c.check(cov["trades"] in ("full", "partial", "none", "n/a") and cov["money"] in ("full", "partial", "none"), "schema", f"{where} coverage")

    ctx = check_context_file(c)   # SEC 8-K events and federal contracts: optional org fields, re-derived from their files
    for k in sorted({shard(o) for o in orgs}):
        doc = read_json(OUT / "orgs" / f"{k}.json")
        for oid, of in doc.items():
            c.check(shard(oid) == k, "org in the right shard", oid)
            c.check(set(of) - ORG_CONTEXT_KEYS == {"org", "ties", "ledger_totals", "chambers", "years"}, "schema", f"orgs/{k}:{oid} keys")
            check_org_context(c, ctx, oid, of)
            shape(c, of["org"], ORG_SUMMARY, f"orgs/{k}:{oid}")
            c.check(of["org"] == orgs_by_id.get(oid), "org file summary equals orgs.json", oid)
            c.check(set(of["chambers"]) == {"rep", "sen"} and sum(of["chambers"].values()) == of["org"]["degree"], "org chambers sum to degree", oid)
            c.check(isinstance(of["years"], list) and len(of["years"]) == 2 and of["years"][0] <= of["years"][1], "schema", f"{oid} years")
            ties = check_table(c, of["ties"], ORG_TIE_COLS, f"orgs/{k}:{oid}.ties")
            check_split(c, of, ties, party, terms, oid)
            for t in ties:
                c.check(t["member"] in members and t["type"] in FAMILY, "org tie endpoint exists", f"{oid}:{t['member']}")
                c.check(t["edge"] is None or (t["member"], t["edge"]) in full_pairs, "org tie edge id is in that member's file",
                        f"{oid}:{t['edge']}")
            c.check(len(ties) + sum(v["edges"] for v in of["ledger_totals"].values()) >= 1, "org has at least one tie", oid)
    sharded = {oid for k in {shard(o) for o in orgs} for oid in read_json(OUT / "orgs" / f"{k}.json")}
    c.check(sharded == orgs, "every org in orgs.json has an org file", str(len(sharded ^ orgs)))

    for e in read_json(OUT / "member-ties.json"):
        check_edge(c, e, "member-ties", sources, members, orgs)
        c.check(e["from"]["kind"] == e["to"]["kind"] == "member" and e["family"] != "context" and e["id"] in seen_edges,
                "member-ties: non-context member pairs published as full edges", e["id"])
    board = read_json(OUT / "board.json")
    c.check(set(board) == {"states"}, "schema", "board keys")
    c.check({m for ids in board["states"].values() for m in ids} == {m["id"] for m in members_list if m["current"]},
            "board states list every current member", "")
    for k in cases:
        c.check(all(eid in seen_edges for eid in k["edges"]), "case edges are published", k["id"])
    check_cases(c, cases, seen_edges, {m["id"]: m["counts"]["cases"] for m in members_list})
    counts = meta["counts"]
    c.check(counts["members"] == len(members_list) and counts["orgs"] == len(orgs_list) and counts["cases"] == len(cases)
            and counts["edges"] == sum(counts["edges_by_type"].values()), "meta.json counts match the files", "")

    check_delays(c, read_json(OUT / "delays.json"), members, published_trades, trade_summaries, is_date)
    check_folding(c, published_trades, meta, OUT)
    check_conduits(c, meta)   # listed conduit PACs: exclusion counted, review of kept rows printed
    check_flags(c, OUT, published_trades, trade_summaries, meta)   # review flags re-derived (validate_flags.py)

    # Row counts across stages: no join may have multiplied or lost trades.
    resolved = pq.read_metadata(BUILD / "trades_resolved.parquet").num_rows
    parsed = pq.read_metadata(BUILD / "trades.parquet").num_rows
    expected, gone = meta["reports"]["hf_trades"]["trades_written"], meta["counts"]["trades_deleted_by_later_filing"]
    for label, n in (("trades.parquet", parsed), ("trades_resolved.parquet", resolved), ("counted in member files", trade_rows + gone),
                     ("meta.counts.trades", meta["counts"]["trades"] + gone)):
        c.check(n == expected, "trade row counts stable across joins", f"{label}={n} expected {expected}")
    check_owner_never_defaulted(c)
    print(f"validation sample written to {write_sample()}")
    return c.report()


if __name__ == "__main__":
    sys.exit(main())
