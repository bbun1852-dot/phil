"""Print the latest forecast row(s) per market id: python3 strategy/tools/lastfc.py ID [ID ...]"""
import json
import sys

ids = set(sys.argv[1:])
rows = {}
with open("journal/forecasts.jsonl") as fh:
    for line in fh:
        r = json.loads(line)
        if r.get("market_id") in ids:
            rows.setdefault(r["market_id"], []).append(r)
for mid in sys.argv[1:]:
    v = rows.get(mid)
    if not v:
        print(mid, "no forecast")
        continue
    r = v[-1]
    print(mid, f"n={len(v)}", r["ts"], r["outcome"], r["est_prob"],
          r.get("market_prob_at_record"), r["skip_reason"], r.get("status"),
          "|", (r.get("note") or "")[:260])
