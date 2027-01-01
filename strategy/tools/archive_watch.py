"""Move a settled watch item from schedule.json to watch-archive.jsonl, or
prefix a note on one that stays (DEEP-2026-10-02 rule).

Usage: python3 strategy/tools/archive_watch.py archive <item prefix> <by> <reason>
       python3 strategy/tools/archive_watch.py note <item prefix> <note>
       python3 strategy/tools/archive_watch.py add <new item text>
"""
import json
import sys


def main(mode, prefix, *rest):
    with open("strategy/schedule.json") as f:
        s = json.load(f)
    keep, hit = [], 0
    for w in s["watch_items"]:
        if mode != "add" and w.startswith(prefix):
            hit += 1
            if mode == "archive":
                with open("strategy/watch-archive.jsonl", "a") as a:
                    a.write(json.dumps({"archived_by": rest[0], "reason": rest[1], "item": w}) + "\n")
                continue
            w = rest[0] + " " + w
        keep.append(w)
    if mode == "add":  # cycle 2027-01-01 06Z: prefix = the full text of a new item
        keep.append(prefix)
    s["watch_items"] = keep
    with open("strategy/schedule.json", "w") as f:
        json.dump(s, f, indent=2)
        f.write("\n")
    print("matched", hit)


if __name__ == "__main__":
    main(*sys.argv[1:])
