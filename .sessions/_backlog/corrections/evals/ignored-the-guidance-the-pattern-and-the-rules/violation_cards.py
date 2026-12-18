"""Cards whose own commits added rule violations they did not remove, from research/card-outcomes.jsonl, each split
by the practice, pattern overlay or practice overlay the rule belongs to (rule-homes.json).

    python violation_cards.py <out.jsonl>
"""
from __future__ import annotations
import json, os, sys
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
RESEARCH = os.path.join(HERE, "..", "..", "research")
ACCEPTED = r"C:\dev\abd-cdd-graph-fixes\.context\violations-accepted.json"


def main():
    homes = json.load(open(os.path.join(HERE, "rule-homes.json")))["rules_in_violation_data"]
    try:
        accepted = json.load(open(ACCEPTED, encoding="utf-8"))
        n_accepted = len(accepted) if isinstance(accepted, (list, dict)) else 0
    except Exception:
        n_accepted = 0
    out = open(sys.argv[1], "w", encoding="utf-8")
    by_home, by_kind, cards_by_home = Counter(), Counter(), defaultdict(set)
    total = kept = 0
    for line in open(os.path.join(RESEARCH, "card-outcomes.jsonl"), encoding="utf-8"):
        c = json.loads(line)
        if not c["last"] or c["last"][:10] < "2026-12-09":
            continue
        total += 1
        added = {r: n for r, n in c["violations_by_rule"].items() if n > 0}
        if not added or c["violations_net"] <= 0:
            continue
        kept += 1
        split = defaultdict(dict)
        for r, n in added.items():
            h = homes.get(r, {"home": "(not found)", "kind": "unknown"})
            split[f'{h["kind"]}: {h["home"]}'][r] = n
            by_home[h["home"]] += n
            by_kind[h["kind"]] += n
            cards_by_home[h["home"]].add(c["card"])
        out.write(json.dumps({"card": c["card"], "first": c["first"], "last": c["last"], "commits": c["commits"],
                              "subject": (c.get("subjects") or [""])[0], "violations_net": c["violations_net"],
                              "added_by_home": split, "reworked_nodes": c.get("reworked_nodes"), "torn_out": c.get("torn_out")},
                             ensure_ascii=False) + "\n")
    print(f"{total} cards in the window with graph outcomes (data ends {max(json.loads(l)['last'] for l in open(os.path.join(RESEARCH, 'card-outcomes.jsonl')))}); "
          f"{kept} added violations they did not remove; violations-accepted.json holds {n_accepted} acceptances")
    print("violations added by kind:", dict(by_kind))
    print("by home (violations, cards):", {h: (n, len(cards_by_home[h])) for h, n in by_home.most_common()})


main()
