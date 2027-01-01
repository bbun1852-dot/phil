"""Sum fc.py row_delta by category for rows settled since an ISO time, and
list the non-Parcl rows (RETRO-20270101). fc.py prints each row's result line
BEFORE its header and question.

Usage: python3 strategy/tools/fc_sum.py <ISO ts>
"""
import collections
import os
import re
import subprocess
import sys


def main(since):
    fc = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fc.py")
    out = subprocess.run([sys.executable, fc, "--settled-since", since],
                         capture_output=True, text=True, check=True).stdout
    sums, counts = collections.Counter(), collections.Counter()
    result = head = None
    for line in out.split("== row_delta")[0].splitlines():
        if "row_delta " in line:
            result, head = line, None
        elif result and re.match(r"[0-9a-f]{12} ", line):
            head = line
        elif head:
            d = float(result.split()[-1])
            key = "parcl" if "median home value" in line else head.split()[4]
            sums[key] += d
            counts[key] += 1
            if key != "parcl":
                print(head, "|", line.strip(), "|", result.strip())
            result = head = None
    for k in sorted(sums, key=sums.get):
        print("TOTAL %s n=%d sum=%+.4f" % (k, counts[k], sums[k]))


if __name__ == "__main__":
    main(sys.argv[1])
