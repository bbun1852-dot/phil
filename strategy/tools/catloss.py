#!/usr/bin/env python3
"""Summed Brier loss against the mid per category over the last N days.

Usage: python3 strategy/tools/catloss.py [days=30] [top=12] [category]

Why (DEEP-2026-12-25): the deep-retro procedure asks for the one category
with the largest summed Brier loss against the mid over 30 days. score.py
prints all-time means per category and edge_board.py maps families, so the
30-day sum was being hand-added from fc.py rows. Read-only and descriptive:
it moves no probability and score.py remains the grader.

Per row: (est-y)^2 - (mid-y)^2, y=1 iff the row's own outcome won; POSITIVE
= lost to the mid (same sign as fc.py). Placeholder books (spread > 0.5, as
fc.py flags them) are left out. `markets` counts distinct market ids, an
upper bound on independent events.
"""
import datetime
import json
import os
import sys

PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..",
                    "journal", "forecasts.jsonl")


def main(argv):
    days = int(argv[0]) if argv else 30
    top = int(argv[1]) if len(argv) > 1 else 12
    # optional third argument: a category name, to list its rows worst-first
    detail = argv[2] if len(argv) > 2 else None
    detail_rows = []
    now = datetime.datetime.now(datetime.timezone.utc)
    since = (now - datetime.timedelta(days=days)).strftime("%Y-%m-%dT%H:%M:%SZ")
    cats = {}
    with open(PATH) as f:
        for line in f:
            try:
                r = json.loads(line)
            except ValueError:
                continue
            if r.get("status") not in ("won", "lost"):
                continue
            if (r.get("settled_ts") or "") < since:
                continue
            est, mid = r.get("est_prob"), r.get("market_prob_at_record")
            if not isinstance(est, (int, float)) or not isinstance(mid, (int, float)):
                continue
            ask, bid = r.get("best_ask_at_record") or 0, r.get("best_bid_at_record") or 0
            if ask and ask - bid > 0.5:
                continue
            y = 1.0 if r["status"] == "won" else 0.0
            d = (est - y) ** 2 - (mid - y) ** 2
            if detail is not None and (r.get("category") or "?") == detail:
                detail_rows.append((d, r))
            c = cats.setdefault(r.get("category") or "?", {"n": 0, "sum": 0.0, "mk": {}})
            c["n"] += 1
            c["sum"] += d
            m = str(r.get("market_id"))
            c["mk"][m] = c["mk"].get(m, 0.0) + d
    if detail is not None:
        for d, r in sorted(detail_rows, key=lambda t: -t[0]):
            print("%+.4f %s %s %s est %s mkt %s %s %s rule=%s | %s"
                  % (d, r.get("id"), (r.get("ts") or "")[:10], r.get("market_id"),
                     r.get("est_prob"), r.get("market_prob_at_record"),
                     r.get("skip_reason"), r.get("status"), r.get("rule"),
                     (r.get("question") or "")[:70]))
        return
    rows = sorted(cats.items(), key=lambda kv: -kv[1]["sum"])
    total_n = sum(c["n"] for c in cats.values())
    total = sum(c["sum"] for c in cats.values())
    print("settled since %s: rows=%d summed_delta=%+.4f (positive = lost to the mid)"
          % (since, total_n, total))
    for name, c in rows[:top]:
        worst = sorted(c["mk"].items(), key=lambda kv: -kv[1])[:3]
        print("%-26s rows=%3d markets=%3d sum=%+.4f mean=%+.4f worst: %s"
              % (name, c["n"], len(c["mk"]), c["sum"], c["sum"] / c["n"],
                 ", ".join("%s %+.3f" % w for w in worst)))
    print("...")
    for name, c in rows[-5:]:
        print("%-26s rows=%3d markets=%3d sum=%+.4f mean=%+.4f"
              % (name, c["n"], len(c["mk"]), c["sum"], c["sum"] / c["n"]))


if __name__ == "__main__":
    main(sys.argv[1:])
