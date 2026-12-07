#!/usr/bin/env python3
"""Weekly USGS earthquake counts for "<=N / >=N quakes of M>=X this week" markets.

Usage: python3 strategy/tools/usgs_week.py --minmag 5.5 --start 2026-12-07 [--weeks 104]

Prints the count so far in the target week (start 00:00Z, 7 days), then the
empirical distribution of counts over the prior N aligned 7-day windows
(same weekday start), and P(count <= k) for small k. Public USGS FDSN API,
stdlib only. Source of truth for these markets is the same USGS catalogue,
but late magnitude revisions can move a borderline event in or out.
"""
import argparse
import csv
import io
import urllib.request
from collections import Counter
from datetime import datetime, timedelta, timezone

API = "https://earthquake.usgs.gov/fdsnws/event/1/query"


def fetch(start, end, minmag):
    url = (f"{API}?format=csv&starttime={start:%Y-%m-%dT%H:%M:%S}"
           f"&endtime={end:%Y-%m-%dT%H:%M:%S}&minmagnitude={minmag}&orderby=time-asc")
    with urllib.request.urlopen(url, timeout=60) as r:
        text = r.read().decode()
    rows = list(csv.DictReader(io.StringIO(text)))
    return [(datetime.fromisoformat(x["time"].replace("Z", "+00:00")), float(x["mag"]), x["place"])
            for x in rows]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--minmag", type=float, default=5.5)
    ap.add_argument("--start", required=True, help="target week start, YYYY-MM-DD (00:00Z)")
    ap.add_argument("--weeks", type=int, default=104)
    a = ap.parse_args()
    t0 = datetime.strptime(a.start, "%Y-%m-%d").replace(tzinfo=timezone.utc)
    now = datetime.now(timezone.utc)
    hist_start = t0 - timedelta(weeks=a.weeks)
    ev = fetch(hist_start, min(now, t0 + timedelta(days=7)), a.minmag)
    cur = [e for e in ev if e[0] >= t0]
    elapsed_h = (min(now, t0 + timedelta(days=7)) - t0).total_seconds() / 3600
    print(f"target week {t0:%Y-%m-%d} +7d, elapsed {elapsed_h:.1f}h, count so far {len(cur)}")
    for e in cur:
        print(f"  {e[0]:%m-%d %H:%MZ} M{e[1]:.1f} {e[2]}")
    counts = []
    for w in range(a.weeks):
        s = hist_start + timedelta(weeks=w)
        counts.append(sum(1 for e in ev if s <= e[0] < s + timedelta(days=7)))
    n = len(counts)
    c = Counter(counts)
    mean = sum(counts) / n
    print(f"prior {n} weeks: mean {mean:.2f}, min {min(counts)}, max {max(counts)}")
    print("dist: " + " ".join(f"{k}:{c[k]}" for k in sorted(c)))
    cum = 0
    for k in range(0, max(counts) + 1):
        cum += c.get(k, 0)
        if k <= 14:
            print(f"  P(<= {k}) = {cum / n:.3f}")
    # rest-of-week conditional: windows with the same elapsed share
    if 0 < elapsed_h < 168:
        rem = []
        for w in range(a.weeks):
            s = hist_start + timedelta(weeks=w) + timedelta(hours=elapsed_h)
            rem.append(sum(1 for e in ev if s <= e[0] < hist_start + timedelta(weeks=w + 1)))
        cr = Counter(rem)
        print(f"remaining {168 - elapsed_h:.1f}h: mean {sum(rem) / n:.2f}; dist "
              + " ".join(f"{k}:{cr[k]}" for k in sorted(cr)))


if __name__ == "__main__":
    main()
