#!/usr/bin/env python3
"""Compact view of a saved scan pool (read-only).

Usage: python3 strategy/tools/pool.py <scan.jsonl> [--all] [--grep SUBSTR] [--groups]

--groups (cycle 2026-12-30 03Z) prints the sibling census the playbook asks for
(events with 2+ markets in the pool): save the scan with
`core/scan.py ... > work/scan.json`, then run this on it. sum_first adds the
first outcome's prices; it covers only the legs in the pool, so a sum below 1
is not a finding by itself.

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
    if "--groups" in argv:
        groups = {}
        for r in rows:
            if r.get("event_id"):
                groups.setdefault(r["event_id"], []).append(r)
        multi = [(sum(float(r.get("liquidity") or 0) for r in g), ev, g)
                 for ev, g in groups.items() if len(g) > 1]
        multi.sort(key=lambda t: -t[0])
        print("sibling_groups:", len(multi))
        for liq, ev, g in multi[:25]:
            yes = sum(float((r.get("outcome_prices") or [0])[0]) for r in g)
            print(ev, f"n={len(g)} liq={liq:.0f} sum_first={yes:.2f}",
                  g[0].get("market_id"), (g[0].get("question") or "")[:90])
        return
    rows.sort(key=lambda r: r.get("end_date") or "")
    for r in rows:
        prices = r.get("outcome_prices") or []
        print(r.get("market_id"), (r.get("end_date") or "")[:16],
              "/".join(str(p) for p in prices[:2]),
              int(r.get("volume_24h") or 0), (r.get("question") or "")[:110])


if __name__ == "__main__":
    main(sys.argv[1:])
