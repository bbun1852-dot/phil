#!/usr/bin/env python3
"""Prior forecast rows for given gamma market ids (read-only lookup).

Usage: python3 strategy/tools/fc.py <market_id> [<market_id> ...]

Why (cycle 2026-12-01 15Z): before researching a screener escalation, check
whether a recent cycle already recorded it (supersede hygiene, playbook
2026-09-30 18:15Z). The sandbox blocks ad-hoc python one-liners and
journal/forecasts.jsonl lines are too long for grep output. Moves no
probability.
"""
import json
import os
import sys

PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..",
                    "journal", "forecasts.jsonl")


def main(ids):
    want = set(ids)
    with open(PATH) as f:
        for line in f:
            try:
                r = json.loads(line)
            except ValueError:
                continue
            if str(r.get("market_id")) not in want:
                continue
            print(r.get("id"), r.get("ts", "")[:16], r.get("market_id"),
                  r.get("outcome"), "est", r.get("est_prob"),
                  "mkt", r.get("market_prob_at_record"), r.get("skip_reason"),
                  r.get("status", "open"))
            print("   ", (r.get("question") or "")[:90])
            print("   ", (r.get("note") or "")[:400])


if __name__ == "__main__":
    main(sys.argv[1:])
