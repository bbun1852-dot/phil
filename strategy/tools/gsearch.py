#!/usr/bin/env python3
"""Text search over open Polymarket events (read-only, moves no probability).

Usage: python3 strategy/tools/gsearch.py "<query>" ["<query>" ...] [--all]

Why (cycle 2026-12-26 16Z): siblings.py and mkt.py need a market id, and the only
way to find the id of a related event (a match, a y/y ladder beside an m/m one) was
to hope it sat in the scan pool. Prints one line per open market: id, Yes price,
end, question. Without --all each event shows at most 8 markets. Queries run in
parallel.
"""
import json
import os
import sys
import urllib.parse
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from core import pmapi  # noqa: E402


def search(query):
    qs = urllib.parse.urlencode({"q": query, "limit_per_type": 10, "events_status": "active"})
    return pmapi.get_json(f"{pmapi.GAMMA}/public-search?{qs}")


def main(argv):
    cap = None if "--all" in argv else 8
    queries = [a for a in argv if not a.startswith("--")]
    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(search, queries))
    for query, res in zip(queries, results):
        print(f"== {query}")
        for ev in res.get("events") or []:
            mkts = [m for m in ev.get("markets") or [] if not m.get("closed")]
            if not mkts:
                continue
            print(f"  [{ev.get('title')}] {len(mkts)} open, end {(ev.get('endDate') or '')[:16]}")
            for m in mkts[:cap]:
                try:
                    yes = json.loads(m.get("outcomePrices") or "[]")[0]
                except (ValueError, IndexError):
                    yes = None
                print("   ", m.get("id"), yes, (m.get("question") or "")[:110])


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    main(sys.argv[1:])
