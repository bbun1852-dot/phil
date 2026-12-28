#!/usr/bin/env python3
"""Horizon-matched move odds for a Parcl index bracket (keyless public feed).

Usage: python3 strategy/tools/parcl_move.py <parcl_id> <multiplier> <lo_usd> <hi_usd> <target YYYY-MM-DD>

Prints the last 12 prints, then the share of past h-day relative moves (h = target
minus the last print) that leave the value below lo, in [lo, hi), or at/above hi:
over all days since 2020, the last 365 and 90 days, and the days whose trailing
h-day move is close to today's (the momentum-conditioned sample).

Why (cycle 2026-12-28 10Z): the playbook's Parcl method was recomputed by hand each
time. Estimator input only; overlapping windows, so the samples are not independent.
"""
import datetime as dt
import json
import sys
import urllib.request


def main(pid, mult, lo, hi, target):
    req = urllib.request.Request(
        "https://api-app-service.parcllabs.com/v1/price-feeds/history",
        data=json.dumps({"parcl_ids": [pid], "start_date": "2020-01-01"}).encode(),
        headers={"User-Agent": "Mozilla/5.0", "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as res:
        rows = json.load(res)["series"][str(pid)]["data"]
    pts = {}
    for r in rows:
        d = r.get("date") or r.get("price_date")
        v = r.get("price") or r.get("value") or r.get("price_feed")
        if d and v:
            pts[dt.date.fromisoformat(d[:10])] = float(v)
    days = sorted(pts)
    last = days[-1]
    h = (target - last).days
    for d in days[-12:]:
        print(d, pts[d], "$%.0f" % (pts[d] * mult))
    if h <= 0:
        sys.exit("target date already printed")
    step = dt.timedelta(days=h)
    trail = pts[last] / pts[last - step] - 1
    print(f"horizon {h}d, trailing move {100 * trail:+.3f}%, "
          f"to lo {100 * (lo / mult / pts[last] - 1):+.3f}%, "
          f"to hi {100 * (hi / mult / pts[last] - 1):+.3f}%")
    moves = [(d, pts[d + step] / pts[d] - 1,
              pts[d] / pts[d - step] - 1 if d - step in pts else None)
             for d in days if d + step in pts]
    tol = max(0.0015, abs(trail) * 0.35)
    samples = {
        "all": [m for _, m, _ in moves],
        "last365": [m for d, m, _ in moves if (last - d).days <= 365],
        "last90": [m for d, m, _ in moves if (last - d).days <= 90],
        "similar-trend": [m for _, m, t in moves if t is not None and abs(t - trail) <= tol],
    }
    for name, ms in samples.items():
        if not ms:
            print(name, "n=0")
            continue
        vals = [pts[last] * (1 + m) * mult for m in ms]
        n = len(vals)
        below = sum(v < lo for v in vals) / n
        above = sum(v >= hi for v in vals) / n
        print(f"{name:14s} n={n:5d} below {below:.3f} in {1 - below - above:.3f} above {above:.3f}")


if __name__ == "__main__":
    if len(sys.argv) != 6:
        sys.exit(__doc__)
    main(int(sys.argv[1]), float(sys.argv[2]), float(sys.argv[3]), float(sys.argv[4]),
         dt.date.fromisoformat(sys.argv[5]))
