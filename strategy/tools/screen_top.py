import json, sys, glob
ts = sys.argv[1]
rows = []
for f in glob.glob('journal/screener/2026-11.jsonl'):
    for l in open(f):
        if ts in l[:40]:
            rows.append(json.loads(l))
rows = [r for r in rows if r.get('divergence') is not None]
rows.sort(key=lambda r: -r['divergence'])
for r in rows[:int(sys.argv[2]) if len(sys.argv) > 2 else 25]:
    print(r['market_id'], round(r['divergence'], 2), r.get('escalated'), r['question'][:85],
          r['probs'], r.get('mids'), r.get('confidence'), r.get('end_date', '') or r.get('ends', ''))
