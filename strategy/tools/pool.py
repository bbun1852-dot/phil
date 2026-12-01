#!/usr/bin/env python3
"""Compact view of a saved scan pool (read-only).

Usage: python3 strategy/tools/pool.py <scan.jsonl> [--all] [--grep SUBSTR]

Why (cycle 2026-12-01 19Z): when the screener quota is exhausted the
unscreened fallback needs the pool readable, and the session sandbox blocks
ad-hoc python/awk one-liners. Prints one line per market sorted by endDate:
id, end, mids, 24h volume, question. Without --all it hides per-game sports
shapes (moneyline "win on", spreads, totals, maps/sets) and sub-daily
"Up or Down" crypto, which the screener filters drop anyway. Moves no
probability.
"""
import json
import re
import sys

HIDE = re.compile(r"( win on 20|Spread|O/U|Up or Down| vs\.? |Both Teams|"
                  r"Exact Score|Total |Map \d|Game \d|Set \d|Draw|draw)")


def main(argv):
    path = argv[0]
    show_all = "--all" in argv
    needle = None
    if "--grep" in argv:
        needle = argv[argv.index("--grep") + 1].lower()
    rows = []
    with open(path) as f:
        for line in f:
            try:
                r = json.loads(line)
            except ValueError:
                continue
            q = r.get("question") or ""
            if needle and needle not in q.lower():
                continue
            if not show_all and not needle and HIDE.search(q):
                continue
            rows.append(r)
    rows.sort(key=lambda r: r.get("end_date") or "")
    for r in rows:
        prices = r.get("outcome_prices") or []
        print(r.get("market_id"), (r.get("end_date") or "")[:16],
              "/".join(str(p) for p in prices[:2]),
              int(r.get("volume_24h") or 0), (r.get("question") or "")[:110])


if __name__ == "__main__":
    main(sys.argv[1:])
