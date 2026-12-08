"""Schedule luck: how each team's record could have looked under other schedules.

For each season, the head-to-head weeks are re-drawn as a random round robin
(every team plays every other team once across the non-Palooza regular-season
weeks), using the real weekly scores. Points Palooza weeks keep their actual
results. Only completed weeks count. Standard library only.
"""
import random
from collections import defaultdict


def _matching(avail, left, rng):
    """Random perfect matching of `left` using edges in `avail`, by backtracking."""
    if not left:
        return []
    a = min(left, key=lambda x: len(avail[x] & left))
    cands = list(avail[a] & left)
    rng.shuffle(cands)
    for b in cands:
        rest = _matching(avail, left - {a, b}, rng)
        if rest is not None:
            return [(a, b)] + rest
    return None


def _factorization(n, rng):
    """A random round robin for n teams (n even): n-1 rounds of n/2 games."""
    while True:
        avail = {i: set(range(n)) - {i} for i in range(n)}
        rounds = []
        for _ in range(n - 1):
            m = _matching(avail, frozenset(range(n)), rng)
            if m is None:
                break
            for a, b in m:
                avail[a].discard(b)
                avail[b].discard(a)
            rounds.append(m)
        if len(rounds) == n - 1:
            return rounds


def season_luck(load, so, palooza_weeks, sims=50000, pool=400):
    s, r2o, ps, last_done = so["season"], so["r2o"], so["playoff_week_start"], so["last_done"]
    owners = sorted(set(r2o.values()))
    n = len(owners)
    if n < 4 or n % 2:
        return None
    idx = {o: i for i, o in enumerate(owners)}

    scores = {}      # week -> [pts by idx]
    palooza_w = [0] * n
    actual_w = [0] * n
    weeks_done = []
    for w in range(1, ps):
        rows = load(f"{s}/matchups_{w}.json", []) or []
        if w > last_done or not rows:
            continue
        pts = [0.0] * n
        by_mid = defaultdict(list)
        for m in rows:
            o = r2o.get(m["roster_id"])
            if o is None:
                continue
            pts[idx[o]] = m.get("points") or 0
            if m.get("matchup_id") is not None:
                by_mid[m["matchup_id"]].append(idx[o])
        weeks_done.append(w)
        for pair in by_mid.values():
            if len(pair) == 2:
                a, b = pair
                if pts[a] != pts[b]:
                    win = a if pts[a] > pts[b] else b
                    actual_w[win] += 1
                    if w in palooza_weeks:
                        palooza_w[win] += 1
        if w not in palooza_weeks:
            scores[w] = pts
    if not weeks_done:
        return None

    slots = [w for w in range(1, ps) if w not in palooza_weeks]  # all H2H weeks, played or not
    if len(slots) > n - 1:
        slots = slots[: n - 1]
    played = [w for w in slots if w in scores]
    if not played:
        return None
    beat = {w: [[scores[w][i] > scores[w][j] for j in range(n)] for i in range(n)] for w in played}

    rng = random.Random(f"{s}-{last_done}")
    base = [_factorization(n, rng) for _ in range(pool)]
    games = len(weeks_done)
    dist = [[0] * (games + 1) for _ in range(n)]
    perm = list(range(n))
    for _ in range(sims):
        rounds = list(rng.choice(base))
        rng.shuffle(rounds)
        rng.shuffle(perm)
        wins = palooza_w[:]
        for w, rnd in zip(slots, rounds):
            if w not in beat:
                continue
            bw = beat[w]
            for a, b in rnd:
                a, b = perm[a], perm[b]
                if bw[a][b]:
                    wins[a] += 1
                elif bw[b][a]:
                    wins[b] += 1
        for i in range(n):
            dist[i][wins[i]] += 1

    teams = []
    for o, i in idx.items():
        p = [round(c / sims * 100, 1) for c in dist[i]]
        ev = sum(k * c for k, c in enumerate(dist[i])) / sims
        a = actual_w[i]
        teams.append({
            "owner": o, "team": so["teams"][o]["team"], "actual": a, "games": games,
            "proj": round(ev, 2), "luck": round(a - ev, 2), "dist": p,
            "better": round(sum(dist[i][a + 1:]) / sims * 100, 1),
            "worse": round(sum(dist[i][:a]) / sims * 100, 1),
        })
    teams.sort(key=lambda t: -t["proj"])
    return {"season": s, "through_week": max(weeks_done), "games": games, "sims": sims,
            "h2h_weeks": len(played), "h2h_slots": len(slots), "teams": teams}
