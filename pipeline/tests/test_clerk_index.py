"""House Clerk index check (pipeline/clerk_index.py): parsing the yearly XML index and reconciling it by DocID.

The XML below copies the shape of the Clerk's 2025FD.xml (fetched 2026-12-06), with made-up names and DocIDs.
"""
from __future__ import annotations

import zipfile
from datetime import date

import pytest

from pipeline.clerk_index import parse_index, read_zip, reconcile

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
</FinancialDisclosure>"""


def test_parse_index_reads_every_filing():
    rows = parse_index(XML)
    assert [r["doc_id"] for r in rows] == ["20000001", "8000001", "10000001", "20000002"]
    assert rows[0] == {"doc_id": "20000001", "type": "P", "state_district": "AL04", "filed": date(2025, 9, 10)}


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
    dataset = {"20000001": "ok", "99": "ok"}            # 8000001 absent, 20000002 absent but recent
    rep = reconcile(parse_index(XML), dataset, as_of=date(2025, 12, 4), grace_days=7)
    assert rep["clerk_ptrs"] == 3                        # the candidate report (C) is not a PTR
    assert rep["in_dataset"] == 1 and rep["dataset_status"] == {"ok": 1}
    assert [m["doc_id"] for m in rep["missing"]] == ["8000001"]
    assert [m["doc_id"] for m in rep["pending"]] == ["20000002"]
    assert rep["missing_by_year"] == {2025: 1}
    assert rep["not_in_index"] == ["99"]


def test_reconcile_lists_failed_extractions():
    dataset = {"20000001": "failed", "8000001": "ok", "20000002": "ok"}
    rep = reconcile(parse_index(XML), dataset, as_of=date(2025, 12, 31))
    assert rep["failed"] == ["20000001"] and rep["missing"] == [] and rep["pending"] == []
    assert rep["dataset_status"] == {"failed": 1, "ok": 2}


def test_blank_filing_date_is_kept_and_never_pending():
    xml = XML.replace(b"<FilingDate>1/16/2025</FilingDate>", b"<FilingDate />")
    rows = parse_index(xml)
    assert rows[1]["filed"] is None
    rep = reconcile(rows, {"20000001": "ok", "20000002": "ok"}, as_of=date(2025, 12, 4))
    assert rep["undated_ptrs"] == 1 and rep["pending"] == []
    assert rep["missing"] == [{"doc_id": "8000001", "filed": None, "state_district": "GA12"}]
    assert rep["missing_by_year"] == {"undated": 1}
