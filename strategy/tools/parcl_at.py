"""Print the keyless Parcl feed value at two dates, per parcl id, to grade a
settled ladder against the feed (RETRO-20270101).

Usage: python3 strategy/tools/parcl_at.py <YYYY-MM-DD> <YYYY-MM-DD> <parcl_id>...
"""
import json
import sys
import urllib.request


def main(d0, d1, ids):
    for pid in ids:
        req = urllib.request.Request(
            "https://api-app-service.parcllabs.com/v1/price-feeds/history",
            data=json.dumps({"parcl_ids": [pid], "start_date": d0}).encode(),
            headers={"User-Agent": "Mozilla/5.0", "Content-Type": "application/json"})
        rows = json.load(urllib.request.urlopen(req, timeout=30))["series"][str(pid)]["data"]
        pts = {}
        for r in rows:
            d = r.get("date") or r.get("price_date")
            v = r.get("price") or r.get("value") or r.get("price_feed")
            if d and v:
                pts[d[:10]] = float(v)
        a, b = pts.get(d0), pts.get(d1)
        print(pid, d0, a, d1, b, "ratio %.4f" % (b / a) if a and b else "")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], [int(a) for a in sys.argv[3:]])
