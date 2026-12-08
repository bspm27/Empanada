#!/usr/bin/env python3
"""Print a compact summary of site/data.json so the Actions log shows whether the numbers look right."""
import json
from pathlib import Path

d = json.loads((Path(__file__).resolve().parent / "site" / "data.json").read_text())
M = d["managers"]
print("League:", d["league"])
print("Managers:", ", ".join(m["name"] for m in M.values()))
for t in d["trophies"]:
    g = lambda k: (t.get(k) or {}).get("team")
    print(f"{t['season']}: champ={g('champion')} 2nd={g('runner_up')} 3rd={g('third')} last={g('last')} {(t.get('last') or {}).get('record')}")
for s in d["seasons"]:
    print(f"-- {s['season']} standings ({s['status']})")
    for r in s["standings"]:
        print(f"   {r['team']:<28} {r['w']}-{r['l']}-{r['t']}  PF {r['pf']:>8}  Max {r['maxpf']:>8}  Eff {r['eff']}  fin {r['finish']}  po {r['playoffs']}")
sim = d.get("sim")
if sim:
    print(f"Sim: weeks {sim['first_week']}-{sim['playoff_week_start'] - 1}, playoff teams {sim['playoff_teams']}, num teams {sim['num_teams']}")
    for w in sim["weeks"]:
        proj = {M.get(k, {}).get("name", k): v for k, v in w["proj"].items()}
        print(f"   wk {w['week']}: {len(w['games'])} games; proj {proj}")
print("Trades:", len(d["trades"]), "pairs:", d["trade_pairs"])
print("Deposits:", [(x["season"], x["owes_team"], x["holder_team"]) for x in d["deposits"]])
print("Top waivers:", [(w["player"], w["team"], w["pts"]) for w in d["waivers"][:5]])
print("Winnings:", [(M[r["owner"]]["name"], r["winnings"]) for r in d["alltime"] if r["winnings"]])
print("High week:", [(x["team"], x["pts"], x["season"], x["week"]) for x in d["records"]["high_week"][:3]])
k = d.get("ktc")
if k:
    print("KTC date", k["date"])
    for r in k["rankings"]:
        print(f"   {r['team']:<28} total {r['total']:>7} starters {r['starters']:>6} picks {r['picks_value']:>6} ({len(r['picks'])}) proj {r['proj']}  top {[t[0] for t in r['top'][:3]]}")
    print("Scorecard:", [(M[x["owner"]]["name"], x["trades"], x["then"], x["now"]) for x in k["scorecard"]])
    for t in d["trades"][:6]:
        print("  trade", t["date"], [(s["team"], s["then"], s["now"], [(p["name"], p.get("then"), p.get("now")) for p in s["players"]], [(p["label"], p.get("then"), p.get("est"), p.get("now"), p.get("became")) for p in s["picks"]]) for s in t["sides"]])
    unmatched = sum(1 for t in d["trades"] for s in t["sides"] for p in s["players"] if not p.get("now"))
    print("Traded players with no current KTC value:", unmatched)
else:
    print("No KTC data")
if k:
    for t in d["trades"]:
        for s in t["sides"]:
            for p in s["players"]:
                if p["name"] in ("Joe Mixon", "Amari Cooper") or not p.get("then"):
                    print(f"  player {t['date']} {p['name']}: then {p.get('then')} now {p.get('now')}")
            for p in s["picks"]:
                if t["date"] < "2024-09-01":
                    print(f"  pick {t['date']} {p['label']}: then {p.get('then')} est {p.get('est')} now {p.get('now')} became {p.get('became')}")
if k:
    r = max(k["rankings"], key=lambda x: x["starters"])
    print("Best starting lineup:", r["team"], r["starters"], [(a, b, v) for a, b, _, v in r["lineup"]])
h = d["h2h"]
print("H2H games:", {k: sum(c["w"] + c["l"] + c["t"] for c in v.values()) // 2 for k, v in h.items()})
if k:
    rows = []
    for t in d["trades"]:
        if len(t["sides"]) < 2:
            continue
        ss = sorted(t["sides"], key=lambda s: s["net_now"])
        rows.append((-ss[0]["net_now"], t["date"], ss[0]["team"], [p["name"] for p in ss[0]["players"]] + [p["label"] for p in ss[0]["picks"]], ss[-1]["team"], [p["name"] for p in ss[-1]["players"]] + [(p["label"], p.get("became")) for p in ss[-1]["picks"]]))
    for r in sorted(rows, reverse=True)[:5]:
        print("Worst trade:", r)
for dr in d.get("drafts") or []:
    print(f"Draft {dr['season']}: {len(dr['picks'])} picks, {dr['rounds']} rounds, scale {dr.get('scale')}")
    for p in dr["picks"][:12]:
        print(f"   {p['pick']} {p['player']} {p['pos']} val {p['value']} slot {p['slot_value']} diff {p['diff']} {p['grade']} picker={M.get(p['picker'],{}).get('name')} orig={M.get(p['orig'],{}).get('name')}")
    print("   report:", [(M.get(r["owner"], {}).get("name"), r["value"], r["diff"]) for r in dr["report"][:4]])
for s in d.get("luck") or []:
    print(f"Schedule luck {s['season']} through wk {s['through_week']}: " + ", ".join(f"{M.get(t['owner'], {}).get('name', t['owner'])} {t['actual']} vs {t['proj']}" for t in s["teams"]))
