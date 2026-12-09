"""Pipeline entry point: python -m pipeline.run [--stage NAME ...]. The stage table is in pipeline/README.md."""
from __future__ import annotations

import argparse
import resource
import time
from typing import Callable

from . import assemble, companies, edges_committees, edges_trades, spine, trades, validate
from .holdings import run as holdings
from .util import EDGES_DIR, ORGS_DIR, OUT, SOURCES_DIR, read_json, write_json


def fec() -> None:
    """The FEC module (pipeline/fec/, maintained separately) writes its plug-in files into pipeline/build."""
    from .fec import run as fec_run
    if fec_run.main([]) != 0:
        raise SystemExit("fec stage failed")


def lda() -> None:
    """The LDA module (pipeline/lda/) writes lobbyist_money and revolving_door plug-in files. It downloads only when
    LDA_API_KEY is set, falls back to cached pages on an outage, and is skipped when there is neither."""
    import os
    if os.environ.get("PT_ENABLE_LDA") != "1":
        # Off by default: lobbying ties are not published until their attribution has been reviewed and the
        # assembler has been run and validated with them. Set PT_ENABLE_LDA=1 to turn the stage on.
        # The assembler merges every plug-in file it finds, so "off" must also mean no lobbying files left over.
        for stale in (EDGES_DIR / "lda.jsonl", ORGS_DIR / "lda.jsonl", SOURCES_DIR / "lda.json"):
            if stale.exists():
                stale.unlink()
                print(f"  lda: removed {stale.name} left by an earlier enabled run")
        print("  lda: skipped (set PT_ENABLE_LDA=1 to enable)")
        return
    from .lda import download as lda_dl, run as lda_run
    if not os.environ.get("LDA_API_KEY") and not lda_dl.windows():
        print("  lda: skipped (no LDA_API_KEY and no cached pages in pipeline/.cache/lda)")
        return
    try:
        # with a key: fetch what is missing plus a new posting window, for at most 45 minutes (resumes next run)
        lda_run.main(["--download", "--new-window", "--max-minutes", "45"] if os.environ.get("LDA_API_KEY") else [])
    except Exception as e:  # noqa: BLE001 - lobbying data is optional; never fail the whole pipeline
        print(f"  lda: failed ({type(e).__name__}: {e}); previous plug-in files left in place")


def congress() -> None:
    """Congress.gov bill sponsorship pilot (pipeline/congress/). Off unless PT_ENABLE_CONGRESS=1. Even then it only
    rebuilds a member -> bill fact table from cached pages under pipeline/build/congress/: it never downloads here
    (use `python -m pipeline.congress.run --download`) and writes no plug-in file, so nothing is published."""
    import os
    if os.environ.get("PT_ENABLE_CONGRESS") != "1":
        print("  congress: skipped (set PT_ENABLE_CONGRESS=1 to enable)")
        return
    from .congress import run as congress_run
    try:
        congress_run.main([])
    except Exception as e:  # noqa: BLE001 - an unpublished pilot must never fail the pipeline
        print(f"  congress: failed ({type(e).__name__}: {e})")


def sec_events() -> None:
    """SEC Form 8-K events for the traded companies (pipeline/sec_events/). Download problems are recorded per company
    inside the stage; anything else that breaks it removes its outputs, so the build goes on without SEC coverage
    (org files then carry no sec_* fields: "not available", never "no events")."""
    from .sec_events import run as sec_run
    try:
        sec_run.run()
    except Exception as e:  # noqa: BLE001 - optional context data; never fail the whole pipeline
        sec_run.clear()
        print(f"  sec_events: failed ({type(e).__name__}: {e}); no SEC coverage in this build")


def holdings_publish() -> None:
    """Rerun the holdings stage once the new tree is in place. Why: its overlaps compare each holding with the
    member's *published* file (contract), and before assemble that file is the previous build's. The plug-in files
    it rewrites are identical to the first pass, so assemble need not run again; meta.json's holdings report is
    updated to this pass."""
    holdings.run()
    meta = read_json(OUT / "meta.json")
    meta["reports"]["holdings"] = read_json(SOURCES_DIR / "holdings.json")["report"]
    write_json(OUT / "meta.json", meta)


def clerk_index() -> None:
    """House Clerk index check (pipeline/clerk_index.py), report only (owner decisions 2026-12-08 and 2026-12-09): the
    Clerk's yearly filing indexes against the dataset snapshot the trades stage read, summarised in
    meta.json.reports.clerk_index for /status. Any failure leaves that key out ("not checked"); it never fails the build."""
    from . import clerk_index as ci
    if not (OUT / "meta.json").exists():   # run alone without a published tree: nothing to annotate
        print("  clerk_index: skipped (no meta.json in the published tree)")
        return
    meta = read_json(OUT / "meta.json")
    meta["reports"].pop("clerk_index", None)
    try:
        line = ci.run()
    except Exception as e:  # noqa: BLE001 - a report-only check must never fail the pipeline
        print(f"  clerk_index: failed ({type(e).__name__}: {e}); meta.json carries no clerk_index line")
    else:
        meta["reports"]["clerk_index"] = line
        print(f"  clerk_index: Clerk PTRs {line['clerk_ptrs']}, in dataset {line['in_dataset']}, "
              f"failed {len(line['failed'])}, missing {line['missing_count']}, pending {line['pending_count']}")
    write_json(OUT / "meta.json", meta)


STAGES: dict[str, Callable[[], None]] = {
    "spine": spine.run,
    "trades": trades.run,
    "companies": companies.run,
    "fec": fec,
    "edges_trades": edges_trades.run,
    "sec_events": sec_events,  # needs trades_resolved.parquet from edges_trades
    "edges_committees": edges_committees.run,
    "lda": lda,
    "congress": congress,      # pilot, off by default, writes no plug-in file
    "holdings": holdings.run,  # before assemble, so its `owns` edges are merged in the same run
    "assemble": assemble.run,  # carries the holdings files over when it swaps web/public/data
    "holdings_publish": holdings_publish,
    "clerk_index": clerk_index,  # report only, after the tree is in place: adds meta.json.reports.clerk_index
}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage", action="append", choices=[*STAGES, "validate"],
                        help="run only these stages (repeatable); default: all stages in order, then validate")
    args = parser.parse_args()
    chosen = args.stage or [*STAGES, "validate"]
    for name in [*STAGES, "validate"]:
        if name not in chosen:
            continue
        t0 = time.monotonic()
        print(f"\n=== {name} ===", flush=True)
        if name == "validate":
            if validate.main() != 0:
                raise SystemExit(1)
        else:
            STAGES[name]()
        peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 2**20  # KiB on Linux -> GiB
        print(f"=== {name} done in {time.monotonic() - t0:.1f}s (peak RSS so far {peak:.2f} GiB) ===", flush=True)


if __name__ == "__main__":
    main()
