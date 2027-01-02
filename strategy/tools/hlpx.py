#!/usr/bin/env python3
"""Weekend prices from Hyperliquid's public info API (read-only, moves no probability).

Usage: python3 strategy/tools/hlpx.py <dex> <COIN> [<COIN> ...]
  e.g. hlpx.py xyz CL BRENTOIL SP500

Why (cycle 2027-01-02 05Z): CME oil and index futures are shut at weekends while
"how will it open" and touch markets keep trading. Prints the mid, then hourly closes
for the last 36 hours and the standard deviation of hourly log changes. A perpetual is
not the CME contract: write the basis against the last CME price in the note.
"""
import json
import math
import sys
import time
import urllib.request

URL = "https://api.hyperliquid.xyz/info"


def post(body):
    req = urllib.request.Request(URL, data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=15) as r:
        return json.load(r)


def main(dex, coins):
    mids = post({"type": "allMids", "dex": dex})
    now = int(time.time() * 1000)
    for coin in coins:
        name = f"{dex}:{coin}"
        if name not in mids:
            near = [k for k in mids if coin[:2] in k.split(":")[-1]]
            print(f"{name} not listed; similar: {near[:12]}")
            continue
        print(f"{name} mid {mids[name]}")
        bars = post({"type": "candleSnapshot", "req": {
            "coin": name, "interval": "1h", "startTime": now - 36 * 3600 * 1000, "endTime": now}})
        closes = [float(b["c"]) for b in bars]
        for b in bars:
            print("  ", time.strftime("%m-%d %HZ", time.gmtime(b["t"] / 1000)),
                  "o", b["o"], "h", b["h"], "l", b["l"], "c", b["c"], "v", b["v"])
        chg = [math.log(b / a) for a, b in zip(closes, closes[1:])]
        if len(chg) > 2:
            m = sum(chg) / len(chg)
            sd = math.sqrt(sum((x - m) ** 2 for x in chg) / (len(chg) - 1))
            print(f"  hourly log-change sd {sd:.4f} over {len(chg)} hours")


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2:])
