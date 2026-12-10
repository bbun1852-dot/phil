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
    # `--settled-since <ISO prefix>` lists rows settled at or after that time
    # (cycle 2026-12-01 17Z: retro input for a 22-forecast settlement batch).
    since = None
    if len(ids) == 2 and ids[0] == "--settled-since":
        since = ids[1]
    want = set(ids)
    with open(PATH) as f:
        for line in f:
            try:
                r = json.loads(line)
            except ValueError:
                continue
            if since is not None:
                if (r.get("settled_ts") or "") < since:
                    continue
                # DEEP-2026-12-10: print the per-row delta so retros copy it
                # instead of hand-signing it (4 of 9 retros on 2026-12-10
                # flipped the sign). (est-y)^2 - (mid-y)^2, y=1 iff the row's
                # own outcome won; POSITIVE = lost to the mid. Descriptive
                # only; score.py remains the grader.
                est, mid = r.get("est_prob"), r.get("market_prob_at_record")
                delta = ""
                if r.get("status") in ("won", "lost") and isinstance(est, (int, float)) \
                        and isinstance(mid, (int, float)):
                    y = 1.0 if r.get("status") == "won" else 0.0
                    delta = "row_delta %+.4f" % ((est - y) ** 2 - (mid - y) ** 2)
                print(r.get("status"), "pbook" if r.get("best_ask_at_record", 0) and
                      (r.get("best_ask_at_record") - (r.get("best_bid_at_record") or 0)) > 0.5
                      else "", "raw", r.get("raw_prob"), "rule", r.get("rule"), delta)
            elif str(r.get("market_id")) not in want:
                continue
            print(r.get("id"), r.get("ts", "")[:16], r.get("market_id"),
                  r.get("outcome"), r.get("category"), "est", r.get("est_prob"),
                  "mkt", r.get("market_prob_at_record"), r.get("skip_reason"),
                  r.get("status", "open"))
            print("   ", (r.get("question") or "")[:90])
            print("   ", (r.get("note") or "")[:400])


if __name__ == "__main__":
    main(sys.argv[1:])
