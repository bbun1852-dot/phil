#!/usr/bin/env python3
"""IMF PortWatch daily chokepoint transits (keyless ArcGIS layer).

Validated-feed family (playbook: "Validated-feed list addition: IMF PortWatch
chokepoint 7-day MA"). Prints one line per (chokepoint, day) with n_total,
then per-chokepoint sums over an optional window.

usage: python3 strategy/tools/portwatch.py --names Suez,Panama,Malacca \
           --since 2026-11-20 [--window 2026-11-30:2026-12-06]
"""
import argparse
import datetime as dt
import json
import urllib.parse
import urllib.request

URL = ("https://services9.arcgis.com/weJ1QsnbMYJlCHdG/arcgis/rest/services/"
       "Daily_Chokepoints_Data/FeatureServer/0/query")


def fetch(names, since):
    like = " OR ".join(f"portname like '%{n}%'" for n in names)
    params = {
        "where": f"({like}) AND date >= TIMESTAMP '{since} 00:00:00'",
        "outFields": "portname,date,n_total",
        "orderByFields": "portname,date",
        "resultRecordCount": "2000",
        "f": "json",
    }
    req = urllib.request.Request(URL + "?" + urllib.parse.urlencode(params),
                                 headers={"User-Agent": "phil-portwatch/1.0"})
    with urllib.request.urlopen(req, timeout=40) as r:
        data = json.load(r)
    if "error" in data:
        raise SystemExit(f"portwatch error: {data['error']}")
    rows = []
    for f in data.get("features", []):
        a = f["attributes"]
        raw = a["date"]
        if isinstance(raw, (int, float)):
            day = dt.datetime.fromtimestamp(raw / 1000, dt.timezone.utc).date()
        else:
            day = dt.date.fromisoformat(str(raw)[:10].replace("/", "-"))
        rows.append((a["portname"], day, a["n_total"]))
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--names", required=True)
    ap.add_argument("--since", required=True)
    ap.add_argument("--window", help="YYYY-MM-DD:YYYY-MM-DD inclusive")
    ap.add_argument("--weekly", action="store_true",
                    help="print Monday-Sunday weekly sums (complete weeks only) instead of daily rows")
    args = ap.parse_args()
    rows = fetch([n.strip() for n in args.names.split(",") if n.strip()], args.since)
    if args.weekly:
        weeks = {}
        for p, d, n in rows:
            mon = d - dt.timedelta(days=d.weekday())
            s = weeks.setdefault(p, {}).setdefault(mon, [0, 0])
            s[0] += n
            s[1] += 1
        for p, ws in weeks.items():
            full = [(m, s) for m, (s, k) in sorted(ws.items()) if k == 7]
            vals = [s for _, s in full]
            mean = sum(vals) / len(vals) if vals else 0
            sd = (sum((v - mean) ** 2 for v in vals) / (len(vals) - 1)) ** 0.5 if len(vals) > 1 else 0
            print(f"{p}: " + " ".join(f"{m:%m%d}:{s}" for m, s in full)
                  + f" | n={len(vals)} mean={mean:.1f} sd={sd:.1f}")
    else:
        for p, d, n in rows:
            print(f"{p}\t{d}\t{n}")
    if args.window:
        lo, hi = (dt.date.fromisoformat(x) for x in args.window.split(":"))
        sums = {}
        for p, d, n in rows:
            if lo <= d <= hi:
                s = sums.setdefault(p, [0, 0])
                s[0] += n
                s[1] += 1
        for p, (s, k) in sums.items():
            print(f"WINDOW {p}: sum={s} over {k} published day(s) of {(hi - lo).days + 1}")


if __name__ == "__main__":
    main()
