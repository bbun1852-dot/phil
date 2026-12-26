#!/usr/bin/env python3
"""Post-count window read from xtracker's public API (read-only, moves no probability).

Usage: python3 strategy/tools/xtrack.py <handle> <platform> <start ISO Z> <end ISO Z> <lo-hi> [...]
  e.g. xtrack.py realDonaldTrump TRUTH_SOCIAL 2026-12-22T17:00Z 2026-12-29T17:00Z 60-79 80-99

Prints the count so far, then the bootstrap the playbook asks for (RETRO-20260925-1812):
how many posts the last 8 weeks had in a stretch of the same length as the time left,
once for all start hours and once for starts on the same weekday and hour ("aligned").
Bracket shares are raw frequencies. The two history fetches run in parallel.
"""
import bisect
import json
import sys
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone

API = "https://xtracker.polymarket.com/api/users/{}/posts?{}"
UA = {"User-Agent": "Mozilla/5.0 (compatible; paper-trader-quote)"}
WEEKS = 8


def parse(s):
    return datetime.fromisoformat(s.replace("Z", "+00:00")).astimezone(timezone.utc)


def fetch(handle, platform, a, b):
    q = urllib.parse.urlencode({"platform": platform,
                                "startDate": a.strftime("%Y-%m-%dT%H:%M:%S.000Z"),
                                "endDate": b.strftime("%Y-%m-%dT%H:%M:%S.000Z")})
    req = urllib.request.Request(API.format(handle, q), headers=UA)
    with urllib.request.urlopen(req, timeout=25) as r:
        d = json.load(r)
    rows = d.get("data", d) if isinstance(d, dict) else d
    return {p["id"]: parse(p["createdAt"]) for p in rows}


def main(argv):
    if len(argv) < 5:
        sys.exit(__doc__)
    handle, platform, start, end = argv[0], argv[1], parse(argv[2]), parse(argv[3])
    brackets = [tuple(int(x) for x in b.split("-")) for b in argv[4:]]
    now = datetime.now(timezone.utc)
    t0 = now - timedelta(weeks=WEEKS)
    mid = t0 + (now - t0) / 2
    with ThreadPoolExecutor(2) as ex:
        parts = list(ex.map(lambda ab: fetch(handle, platform, *ab), [(t0, mid), (mid, now)]))
    posts = sorted({**parts[0], **parts[1]}.values())
    if not posts:
        sys.exit("no posts returned")

    def count(a, b):
        return bisect.bisect_left(posts, b) - bisect.bisect_left(posts, a)

    have = count(start, now)
    left = end - max(now, start)
    print(json.dumps({"now": now.isoformat()[:16], "history_posts": len(posts),
                      "history_from": posts[0].isoformat()[:16], "last_post": posts[-1].isoformat()[:16],
                      "count": have, "hours_left": round(left.total_seconds() / 3600, 1)}))
    allw, aligned, t, base = [], [], max(now, start) - timedelta(weeks=WEEKS), max(now, start)
    t = max(t, posts[0])
    while t + left <= now:
        n = count(t, t + left)
        allw.append(n)
        t += timedelta(hours=1)
    for k in range(1, WEEKS + 1):
        a = base - timedelta(weeks=k)
        if a >= posts[0] and a + left <= now:
            aligned.append(count(a, a + left))
    for name, v in (("all", allw), ("aligned", aligned)):
        if not v:
            print(name, "no windows")
            continue
        s = sorted(v)
        shares = {f"{lo}-{hi}": round(sum(lo <= have + x <= hi for x in v) / len(v), 3) for lo, hi in brackets}
        print(json.dumps({"windows": name, "n": len(v), "remaining_p10_50_90":
                          [s[int(q * (len(s) - 1))] for q in (.1, .5, .9)], "shares": shares}))
        if name == "aligned":
            print("aligned remaining counts, newest first:", v)


if __name__ == "__main__":
    main(sys.argv[1:])
