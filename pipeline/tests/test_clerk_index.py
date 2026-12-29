"""House Clerk index check (pipeline/clerk_index.py): parsing the yearly XML index and reconciling it by DocID.

The XML below copies the shape of the Clerk's 2025FD.xml (fetched 2026-12-06), with made-up names and DocIDs. No
network: main() runs with util.fetch replaced and a dataset snapshot written as parquet in tmp_path.
"""
from __future__ import annotations

import json
import zipfile
from datetime import date

import pyarrow as pa
import pyarrow.parquet as pq
import pytest

from pipeline import clerk_index
from pipeline.clerk_index import dataset_filings, dataset_identity, latest_hf_root, parse_index, read_zip, reconcile

XML = b"""\xef\xbb\xbf<?xml version="1.0" encoding="utf-8"?>
<FinancialDisclosure>
  <Member><Prefix /><Last>Doe</Last><First>Jan</First><Suffix /><FilingType>P</FilingType>
    <StateDst>AL04</StateDst><Year>2025</Year><FilingDate>9/10/2025</FilingDate><DocID>20000001</DocID></Member>
  <Member><Prefix /><Last>Roe</Last><First>Kim</First><Suffix /><FilingType>P</FilingType>
    <StateDst>GA12</StateDst><Year>2025</Year><FilingDate>1/16/2025</FilingDate><DocID>8000001</DocID></Member>
  <Member><Prefix /><Last>Poe</Last><First>Lee</First><Suffix /><FilingType>C</FilingType>
    <StateDst>TX31</StateDst><Year>2025</Year><FilingDate>10/12/2025</FilingDate><DocID>10000001</DocID></Member>
  <Member><Prefix /><Last>Moe</Last><First>Sam</First><Suffix /><FilingType>P</FilingType>
    <StateDst>NC06</StateDst><Year>2025</Year><FilingDate>12/1/2025</FilingDate><DocID>20000002</DocID></Member>
  <Member><Prefix /><Last>Lo</Last><First>Ann</First><Suffix /><FilingType>P</FilingType>
    <StateDst>MD06</StateDst><Year>2025</Year><FilingDate>1/6/2026</FilingDate><DocID>20000003</DocID></Member>
</FinancialDisclosure>"""
XML_2024 = b"""<?xml version="1.0" encoding="utf-8"?>
<FinancialDisclosure>
  <Member><Prefix /><Last>Ko</Last><First>Ray</First><Suffix /><FilingType>P</FilingType>
    <StateDst>OH01</StateDst><Year>2024</Year><FilingDate>2/3/2025</FilingDate><DocID>8000099</DocID></Member>
</FinancialDisclosure>"""
Y = {2025}
D25, D26, D19 = date(2025, 2, 1), date(2026, 1, 6), date(2019, 5, 1)


def test_parse_index_reads_every_filing():
    rows = parse_index(XML, 2025)
    assert [r["doc_id"] for r in rows] == ["20000001", "8000001", "10000001", "20000002", "20000003"]
    assert rows[0] == {"doc_id": "20000001", "type": "P", "state_district": "AL04", "filed": date(2025, 9, 10),
                       "index": 2025}


def test_read_zip_takes_the_xml_member(tmp_path):
    z = tmp_path / "2025FD.zip"
    with zipfile.ZipFile(z, "w") as out:
        out.writestr("2025FD.txt", "tab separated copy")
        out.writestr("2025FD.xml", XML)
    assert read_zip(z) == XML


def test_read_zip_refuses_an_unexpected_layout(tmp_path):
    z = tmp_path / "bad.zip"
    with zipfile.ZipFile(z, "w") as out:
        out.writestr("a.txt", "x")
    with pytest.raises(ValueError):
        read_zip(z)


def test_reconcile_counts_by_docid_only():
    dataset = {"20000001": ("ok", D25), "20000003": ("ok", D26), "99": ("ok", D25)}
    rep = reconcile(parse_index(XML, 2025), dataset, as_of=date(2025, 12, 4), years=Y, grace_days=7)
    assert rep["clerk_rows"] == 5 and rep["clerk_ptrs"] == 4      # the candidate report (C) is not a PTR
    assert rep["in_dataset"] == 2 and rep["dataset_status"] == {"ok": 2}
    assert [m["doc_id"] for m in rep["missing"]] == ["8000001"]
    assert [m["doc_id"] for m in rep["pending"]] == ["20000002"]
    assert rep["missing_by_year"] == {"2025": 1}
    assert rep["not_in_index"] == ["99"] and rep["not_in_index_by_year"] == {"2025": 1}


def test_reconcile_reports_each_index_and_the_latest_filing_on_each_side():
    one = (b"<FinancialDisclosure><Member><FilingType>P</FilingType><StateDst>OH01</StateDst>"
           b"<FilingDate>3/2/2026</FilingDate><DocID>20000009</DocID></Member></FinancialDisclosure>")
    rows = parse_index(XML, 2025) + parse_index(one, 2026)
    rep = reconcile(rows, {"20000001": ("ok", D25), "5": ("ok", None)}, as_of=date(2026, 2, 1), years={2025, 2026})
    assert rep["index_years"] == {"2025": {"rows": 5, "ptrs": 4}, "2026": {"rows": 1, "ptrs": 1}}
    assert rep["latest_filed"] == {"clerk_ptrs": "2026-03-02", "dataset_house": "2025-02-01"}
    assert reconcile([], {}, as_of=D26, years=Y)["latest_filed"] == {"clerk_ptrs": None, "dataset_house": None}


def test_the_report_serialises_when_a_missing_ptr_is_undated():
    rows = parse_index(XML.replace(b"<FilingDate>9/10/2025</FilingDate>", b"<FilingDate />"), 2025)
    rep = reconcile(rows, {}, as_of=date(2026, 2, 1), years=Y)
    assert rep["missing_by_year"] == {"2025": 2, "2026": 1, "undated": 1}
    assert json.loads(clerk_index.dumps(rep))["missing_by_year"] == rep["missing_by_year"]


def test_a_ptr_filed_in_another_year_than_its_index_is_not_missing():
    # 20000003 sits in the 2025 index but was filed in January 2026 (the Clerk's 2025FD.xml has such rows)
    dataset = {d: ("ok", D25) for d in ("20000001", "8000001", "20000002")} | {"20000003": ("ok", D26)}
    rep = reconcile(parse_index(XML), dataset, as_of=date(2026, 2, 1), years=Y)
    assert rep["missing"] == [] and rep["in_dataset"] == 4


def test_not_in_index_counts_any_listed_row_and_only_years_read():
    dataset = {"10000001": ("ok", D25), "77": ("ok", D19), "78": ("ok", D25), "79": ("ok", None)}
    rep = reconcile(parse_index(XML), dataset, as_of=date(2025, 12, 31), years=Y)
    assert rep["not_in_index"] == ["78"]        # 10000001 is listed (as a C row); 77 is from a year not read; 79 undated


def test_a_lookup_index_only_clears_not_in_index():
    # 8000099 sits in the 2024 index but was filed in 2025: read for the lookup it is listed, never a compared PTR
    dataset = {"8000099": ("ok", D25), "78": ("ok", D25)}
    rep = reconcile(parse_index(XML), dataset, as_of=date(2025, 12, 31), years=Y, lookup=parse_index(XML_2024, 2024))
    assert rep["not_in_index"] == ["78"]
    assert rep["clerk_ptrs"] == 4 and rep["in_dataset"] == 0 and "2024" not in rep["index_years"]
    assert "8000099" not in {r["doc_id"] for r in rep["missing"] + rep["pending"]}


def test_build_report_skips_a_lookup_year_already_compared(tmp_path, monkeypatch):
    cache, snap = tmp_path / "cache", tmp_path / "snap" / "rev"
    (cache / "clerk").mkdir(parents=True)
    for y, xml in ((2025, XML), (2024, XML_2024)):
        with zipfile.ZipFile(cache / "clerk" / f"{y}FD.zip", "w") as out:
            out.writestr(f"{y}FD.xml", xml)
    write_snapshot(snap, [{"chamber": "house", "docId": "8000099", "extractionStatus": "ok", "filingDate": D25}])
    monkeypatch.setattr(clerk_index, "CACHE", cache)
    monkeypatch.setattr(clerk_index, "REPORT", tmp_path / "out" / "clerk_index.json")
    monkeypatch.setattr(clerk_index, "fetch", lambda url, dest, max_age: {"url": url, "retrieved": "t", "sha256": "s"})
    rep = clerk_index.build_report([2024, 2025], snap, date(2026, 1, 8), lookup_years=[2024])
    assert rep["lookup_years"] == [] and len(rep["sources"]) == 2 and rep["clerk_ptrs"] == 5


def test_an_unreadable_lookup_index_is_named_and_the_report_still_written(tmp_path, monkeypatch):
    cache, snap = tmp_path / "cache", tmp_path / "snap" / "rev"
    (cache / "clerk").mkdir(parents=True)
    with zipfile.ZipFile(cache / "clerk" / "2025FD.zip", "w") as out:
        out.writestr("2025FD.xml", XML)
    write_snapshot(snap, [{"chamber": "house", "docId": "8000099", "extractionStatus": "ok", "filingDate": D25}])
    monkeypatch.setattr(clerk_index, "CACHE", cache)
    monkeypatch.setattr(clerk_index, "REPORT", tmp_path / "out" / "clerk_index.json")
    monkeypatch.setattr(clerk_index, "fetch", lambda url, dest, max_age: {"url": url, "retrieved": "t", "sha256": "s"})
    rep = clerk_index.build_report([2025], snap, date(2026, 1, 8))   # no 2024FD.zip in the cache: unreadable
    assert rep["lookup_years"] == [] and [f["year"] for f in rep["lookup_failed"]] == [2024]
    assert rep["not_in_index"] == ["8000099"] and len(rep["sources"]) == 1


def test_no_years_means_no_lookup(tmp_path, monkeypatch):
    snap = tmp_path / "snap" / "rev"
    write_snapshot(snap, [{"chamber": "house", "docId": "1", "extractionStatus": "ok", "filingDate": D25}])
    monkeypatch.setattr(clerk_index, "REPORT", tmp_path / "out" / "clerk_index.json")
    rep = clerk_index.build_report([], snap, date(2026, 1, 8))
    assert rep["lookup_years"] == [] and rep["clerk_ptrs"] == 0 and rep["sources"] == []


def test_reconcile_lists_failed_extractions():
    dataset = {"20000001": ("failed", D25), "8000001": ("ok", D25), "20000002": ("ok", D25), "20000003": ("ok", D26)}
    rep = reconcile(parse_index(XML), dataset, as_of=date(2025, 12, 31), years=Y)
    assert rep["failed"] == ["20000001"] and rep["missing"] == [] and rep["pending"] == []
    assert rep["dataset_status"] == {"failed": 1, "ok": 3}


def test_blank_filing_date_is_kept_and_never_pending():
    rows = parse_index(XML.replace(b"<FilingDate>1/16/2025</FilingDate>", b"<FilingDate />"))
    assert rows[1]["filed"] is None
    dataset = {d: ("ok", D25) for d in ("20000001", "20000002", "20000003")}
    rep = reconcile(rows, dataset, as_of=date(2025, 12, 4), years=Y)
    assert rep["undated_ptrs"] == 1 and rep["pending"] == []
    assert rep["missing"] == [{"doc_id": "8000001", "filed": None, "state_district": "GA12"}]
    assert rep["missing_by_year"] == {"undated": 1}


def write_snapshot(root, rows):
    d = root / "data" / "political_filings"
    d.mkdir(parents=True)
    pq.write_table(pa.Table.from_pylist(rows, schema=pa.schema(
        [("chamber", pa.string()), ("docId", pa.string()), ("extractionStatus", pa.string()), ("filingDate", pa.date32()),
         ("identitySource", pa.string()), ("memberId", pa.string())])),
        d / "2025-00000-of-00001.parquet")


def test_dataset_filings_keeps_every_house_filing(tmp_path):
    write_snapshot(tmp_path, [
        {"chamber": "house", "docId": "20000003", "extractionStatus": "ok", "filingDate": date(2026, 1, 6)},
        {"chamber": "house", "docId": "8000001", "extractionStatus": "failed", "filingDate": date(2025, 1, 16)},
        {"chamber": "senate", "docId": "abc", "extractionStatus": "ok", "filingDate": date(2025, 3, 1)}])
    assert dataset_filings(tmp_path) == {"20000003": ("ok", date(2026, 1, 6)), "8000001": ("failed", date(2025, 1, 16))}


def test_dataset_identity_counts_sources_and_lists_filings_without_a_member(tmp_path):
    row = {"chamber": "house", "extractionStatus": "ok", "filingDate": D25}
    write_snapshot(tmp_path, [
        row | {"docId": "1", "identitySource": "legislators", "memberId": "X000001"},
        row | {"docId": "2", "identitySource": "non_member", "memberId": None},
        row | {"docId": "3", "identitySource": "override", "memberId": "X000002"},
        row | {"chamber": "senate", "docId": "4", "identitySource": "legislators", "memberId": "X000003"}])
    assert dataset_identity(tmp_path) == {"filings": 3, "without_member_id": ["2"],
                                          "by_identity_source": {"legislators": 1, "non_member": 1, "override": 1}}


def test_latest_hf_root_needs_a_cached_snapshot(tmp_path, monkeypatch):
    monkeypatch.setattr(clerk_index, "CACHE", tmp_path)
    with pytest.raises(SystemExit):
        latest_hf_root()
    (tmp_path / "hf" / "rev1" / "data" / "political_filings").mkdir(parents=True)
    assert latest_hf_root().name == "rev1"


def test_main_writes_the_report(tmp_path, monkeypatch):
    cache, snap = tmp_path / "cache", tmp_path / "snap" / "b8cf257b"
    (cache / "clerk").mkdir(parents=True)
    with zipfile.ZipFile(cache / "clerk" / "2025FD.zip", "w") as out:
        out.writestr("2025FD.xml", XML)
    with zipfile.ZipFile(cache / "clerk" / "2024FD.zip", "w") as out:
        out.writestr("2024FD.xml", XML_2024)
    write_snapshot(snap, [{"chamber": "house", "docId": d, "extractionStatus": "ok", "filingDate": date(2025, 2, 1)}
                          for d in ("20000001", "8000001", "20000002", "20000003", "8000099")])
    asked = []
    monkeypatch.setattr(clerk_index, "CACHE", cache)
    monkeypatch.setattr(clerk_index, "REPORT", tmp_path / "out" / "clerk_index.json")
    monkeypatch.setattr(clerk_index, "fetch", lambda url, dest, max_age: asked.append((url, dest.name, max_age))
                        or {"url": url, "retrieved": "t", "sha256": "s"})
    assert clerk_index.main(["--years", "2025", "--hf-root", str(snap)]) == 0
    rep = json.loads((tmp_path / "out" / "clerk_index.json").read_text())
    assert asked == [(clerk_index.INDEX_URL.format(year=y), f"{y}FD.zip", 7 * 86_400) for y in (2025, 2024)]
    assert rep["clerk_ptrs"] == 4 and rep["in_dataset"] == 4 and rep["missing"] == []
    # 8000099, filed in 2025, is listed only in the 2024 index: read for the lookup, never compared
    assert rep["not_in_index"] == [] and rep["lookup_years"] == [2024] and len(rep["sources"]) == 2
    assert rep["dataset_snapshot"] == "b8cf257b" and rep["years"] == [2025]
    assert rep["index_years"] == {"2025": {"rows": 5, "ptrs": 4}} and rep["dataset_house"]["filings"] == 5


def test_meta_line_follows_the_contract():
    rows = parse_index(XML, 2025)
    rep = reconcile(rows, {"20000001": ("failed", D25)}, as_of=date(2026, 1, 8), years=Y)
    rep |= {"years": [2025], "lookup_years": [2024], "dataset_snapshot": "rev",
            "dataset_house": {"filings": 1, "without_member_id": ["9"]},
            "sources": [{"url": "u", "retrieved": "t", "sha256": "s"}]}
    line = clerk_index.meta_line(rep)
    assert set(line) == {"as_of", "grace_days", "years", "lookup_years", "dataset_snapshot", "clerk_ptrs", "in_dataset",
                         "dataset_status", "failed", "missing_count", "missing_doc_ids", "missing_by_year",
                         "pending_count", "undated_ptrs", "not_in_index_count", "not_in_index_by_year",
                         "latest_filed", "sources"}
    assert line["failed"] == ["20000001"] and line["missing_count"] == 2 and line["pending_count"] == 1
    assert line["missing_doc_ids"] == ["20000002", "8000001"]   # report order: DocIDs sorted as text
    assert "AL04" not in json.dumps(line) and "NC06" not in json.dumps(line) and "without_member_id" not in line


def test_meta_line_caps_the_docid_list():
    rep = {k: None for k in ("as_of", "grace_days", "years", "lookup_years", "dataset_snapshot", "clerk_ptrs",
                             "in_dataset", "dataset_status", "failed", "missing_by_year", "undated_ptrs",
                             "not_in_index_by_year", "latest_filed", "sources")}
    rep |= {"missing": [{"doc_id": f"{i:08d}"} for i in range(150)], "pending": [], "not_in_index": ["1", "2"]}
    line = clerk_index.meta_line(rep)
    assert line["missing_count"] == 150 and line["missing_doc_ids"] == [f"{i:08d}" for i in range(100)]
    assert line["not_in_index_count"] == 2


def test_build_snapshot_root_uses_the_revision_the_trades_stage_recorded(tmp_path, monkeypatch):
    monkeypatch.setattr(clerk_index, "CACHE", tmp_path / "cache")
    monkeypatch.setattr(clerk_index, "SOURCES_DIR", tmp_path / "sources")
    (tmp_path / "sources").mkdir()
    (tmp_path / "sources" / "hf_trades.json").write_text(json.dumps({"sources": {"hf_trades": {"revision": "abc"}}}))
    (tmp_path / "cache" / "hf" / "newer" / "data" / "political_filings").mkdir(parents=True)
    with pytest.raises(FileNotFoundError):   # never falls back to another cached snapshot
        clerk_index.build_snapshot_root()
    (tmp_path / "cache" / "hf" / "abc" / "data" / "political_filings").mkdir(parents=True)
    assert clerk_index.build_snapshot_root() == tmp_path / "cache" / "hf" / "abc"


def test_the_stage_adds_the_line_and_never_fails_the_build(tmp_path, monkeypatch):
    from pipeline import run as pipeline_run
    monkeypatch.setattr(pipeline_run, "OUT", tmp_path)
    (tmp_path / "meta.json").write_text(json.dumps({"reports": {"hf_trades": {}, "clerk_index": {"stale": 1}}}))
    monkeypatch.setattr(clerk_index, "run", lambda: (_ for _ in ()).throw(OSError("index unreachable")))
    pipeline_run.clerk_index()   # no exception: a failed check leaves the key out ("not checked")
    assert json.loads((tmp_path / "meta.json").read_text())["reports"] == {"hf_trades": {}}
    line = {"clerk_ptrs": 2, "in_dataset": 2, "failed": [], "missing_count": 0, "pending_count": 0}
    monkeypatch.setattr(clerk_index, "run", lambda: line)
    pipeline_run.clerk_index()
    assert json.loads((tmp_path / "meta.json").read_text())["reports"] == {"hf_trades": {}, "clerk_index": line}
    (tmp_path / "meta.json").unlink()
    pipeline_run.clerk_index()   # run alone with no published tree: skipped, no exception, nothing written
    assert not (tmp_path / "meta.json").exists()
