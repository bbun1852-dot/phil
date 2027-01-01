#!/usr/bin/env python3
"""Record several forecasts in one call, one after another, via core/forecast.py.

Usage: python3 strategy/tools/fcbatch.py <rows.json>

rows.json is a list of objects whose keys are `core/forecast.py record` option
names without the dashes, e.g. {"market-id": "1", "outcome": "Yes", "est-prob": 0.4,
"category": "x", "skip-reason": "no-edge", "supersede": true, "note": "..."}.

Why (cycle 2026-12-26 12Z): forecast.py takes no file lock, so parallel record
calls could lose a row, and one call per row is slow. This only builds the
command line: core/forecast.py still does every check and every write. Moves no
probability. Stops at the first refusal so nothing is skipped silently.
"""
import json
import os
import subprocess
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")


def main(path):
    with open(path) as fh:
        rows = json.load(fh)
    # Cycle 2027-01-01 00Z: 16 rows were stored with a blank strategy_rev because
    # the file did not name one. Default it to HEAD; a row's own value wins.
    rev = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT,
                         capture_output=True, text=True, timeout=30).stdout.strip()
    rows = [{"strategy-rev": rev or None, **row} for row in rows]
    for i, row in enumerate(rows):
        cmd = [sys.executable, "core/forecast.py", "record"]
        for key, val in row.items():
            if val is True:
                cmd.append(f"--{key}")
            elif val is not None and val is not False:
                cmd += [f"--{key}", str(val)]
        res = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, timeout=90)
        print(f"[{i + 1}/{len(rows)}] {row.get('market-id')} exit={res.returncode}")
        print(res.stdout.strip() or res.stderr.strip())
        if res.returncode != 0:
            print(res.stderr.strip(), file=sys.stderr)
            sys.exit(f"stopped at row {i + 1}; rows after it were not recorded")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
