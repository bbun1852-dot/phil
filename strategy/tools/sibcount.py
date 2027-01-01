"""Count sibling groups (2+ markets on one event) in a saved core/scan.py output.
Usage: python3 strategy/tools/sibcount.py <scan.json>"""
import collections
import json
import sys

raw = open(sys.argv[1]).read()
try:
    d = json.loads(raw)
except ValueError:
    d = [json.loads(x) for x in raw.splitlines() if x.strip()]
if isinstance(d, dict):
    d = d.get("candidates") or d.get("markets")
print(len(d), sorted(d[0]))
g = collections.defaultdict(list)
for m in d:
    g[m.get("event_id")].append(m)
g = {k: v for k, v in g.items() if k and len(v) > 1}
liq = lambda m: float(m.get("liquidity") or m.get("liquidityNum") or 0)
print("sibling_groups", len(g))
for k, v in sorted(g.items(), key=lambda kv: -sum(map(liq, kv[1])))[:20]:
    print(k, len(v), round(sum(map(liq, v))), v[0].get("question"))
