#!/usr/bin/env python3
"""P(team finishes a window in the bottom k) by exact enumeration of the fixtures.

Usage: python3 strategy/tools/tablesim.py <spec.json>

spec: {"team": "MUN", "bottom": 3,
       "table": {"MUN": [points, goal_difference], ...},      # every team that matters
       "fixtures": [["MUN", "NFO", p_home, p_draw, p_away], ...]}

Match probabilities are inputs (devigged odds or market mids); write their source in
the forecast note. Each win is split over margins 1/2/3 at .55/.28/.17 (assumed), which
matters only for ties on points. Teams level on points AND goal difference count half.
(The half count is exact for a two-way tie and an approximation for three or more level
teams; a zero-probability result is skipped. Both checked DEEP-2026-12-26.)
No sampling error: outcomes are enumerated team by team. A fixture between two listed
teams is handled jointly. Moves no recorded probability by itself.
Why (cycle 2026-12-26 16Z): the Man United relegation-zone market was priced by a
hand-waved base rate on Dec 18 (e.g. "stays there ~.55-.6") when the table and two
fixtures per team decide it.
"""
import json
import sys
from collections import defaultdict

MARGINS = ((1, 0.55), (2, 0.28), (3, 0.17))


def outcomes(ph, pd, pa):
    total = ph + pd + pa
    yield pd / total, 1, 1, 0
    for margin, w in MARGINS:
        yield ph / total * w, 3, 0, margin
        yield pa / total * w, 0, 3, -margin


def main(path):
    with open(path) as fh:
        spec = json.load(fh)
    teams = list(spec["table"])
    idx = {t: i for i, t in enumerate(teams)}
    start = tuple(tuple(spec["table"][t]) for t in teams)
    # Teams sharing no fixture are independent, so enumerate per connected group.
    parent = list(range(len(teams)))

    def root(i):
        while parent[i] != i:
            i = parent[i]
        return i

    for h, a, *_ in spec["fixtures"]:
        if h in idx and a in idx:
            parent[root(idx[h])] = root(idx[a])
    groups = defaultdict(list)
    for i in range(len(teams)):
        groups[root(i)].append(i)
    dists = []
    for members in groups.values():
        dist = {tuple(start[i] for i in members): 1.0}
        pos = {teams[i]: k for k, i in enumerate(members)}
        for h, a, ph, pd, pa in spec["fixtures"]:
            if h not in pos and a not in pos:
                continue
            nxt = defaultdict(float)
            for state, p in dist.items():
                for q, hp, ap, gd in outcomes(ph, pd, pa):
                    if q <= 0:  # a zero-probability result would divide by zero in the summary
                        continue
                    s = list(state)
                    if h in pos:
                        s[pos[h]] = (s[pos[h]][0] + hp, s[pos[h]][1] + gd)
                    if a in pos:
                        s[pos[a]] = (s[pos[a]][0] + ap, s[pos[a]][1] - gd)
                    nxt[tuple(s)] += p * q
            dist = nxt
        dists.append((members, dist))

    me = idx[spec["team"]]
    mine = next(d for m, d in dists if me in m)
    my_members = next(m for m, _ in dists if me in m)
    n_safe_slots = len(teams) - spec["bottom"]  # listed teams that finish above the zone
    result, by_points = 0.0, defaultdict(lambda: [0.0, 0.0])
    for state, p in mine.items():
        key = state[my_members.index(me)]
        # distribution of the number of listed teams above me; ties count half
        above = {0.0: 1.0}
        for members, dist in dists:
            if members is my_members:
                n = sum(1.0 if s > key else 0.5 if s == key else 0.0
                        for i, s in zip(members, state) if i != me)
                above = {k + n: v for k, v in above.items()}
                continue
            local = defaultdict(float)
            for s2, q in dist.items():
                local[sum(1.0 if s > key else 0.5 if s == key else 0.0 for s in s2)] += q
            merged = defaultdict(float)
            for k, v in above.items():
                for n, q in local.items():
                    merged[k + n] += v * q
            above = merged
        p_in = sum(v * min(1.0, max(0.0, k - n_safe_slots + 1)) for k, v in above.items())
        result += p * p_in
        by_points[key[0]][0] += p
        by_points[key[0]][1] += p * p_in
    print(json.dumps({"team": spec["team"], "p_bottom": round(result, 4),
                      "by_final_points": {k: {"p": round(v[0], 3), "p_bottom_given": round(v[1] / v[0], 3)}
                                          for k, v in sorted(by_points.items())}}))


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
