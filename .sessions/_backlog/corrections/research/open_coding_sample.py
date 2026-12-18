"""A sample of the cards the delta pass flagged with no signal from anyone, each with its digest, what it did to the
graph, and the cards that reworked its nodes, for open coding.

    python open_coding_sample.py --outcomes card-outcomes.jsonl --count 20 --out reading/open-coding-sample.md
"""
from __future__ import annotations
import argparse, json, random
from card_digests import cards_archived, runs_by_card, digest, short


def flagged(card: dict) -> bool:
    return (card["reworked_nodes"] >= 5 or card["torn_out"] > 0 or card["violations_net"] >= 10) and not card["scores"]


def dossier(card: dict, archived: dict, runs: dict, outcomes: dict) -> str:
    out = [digest(card["card"], archived.get(card["card"], {}), runs.get(card["card"], []))]
    out.append(f"**Graph:** {card['nodes_touched']} nodes touched, {card['nodes_added']} added, {card['torn_out']} torn out "
               f"later, violations net {card['violations_net']:+} "
               f"({', '.join(f'{rule} {n:+}' for rule, n in sorted(card['violations_by_rule'].items(), key=lambda kv: -abs(kv[1]))[:5])})")
    for other, count in sorted(card["reworked_by"].items(), key=lambda kv: -kv[1])[:4]:
        if other == "(no card)":
            out.append(f"- reworked {count} nodes in commits with no card id")
            continue
        title = archived.get(other, {}).get("title") or archived.get(other, {}).get("text", "")
        subject = (outcomes.get(other, {}).get("subjects") or [""])[0]
        out.append(f"- reworked {count} nodes by card {other}: {short(title, 160)} | commit: {short(subject, 220)}")
    return "\n".join(out) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--outcomes", default="card-outcomes.jsonl")
    parser.add_argument("--count", type=int, default=20)
    parser.add_argument("--seed", type=int, default=7)
    parser.add_argument("--out", default="reading/open-coding-sample.md")
    args = parser.parse_args()
    outcomes = {c["card"]: c for c in map(json.loads, open(args.outcomes, encoding="utf-8"))}
    archived, runs = cards_archived(), runs_by_card("2026-11-01")
    chosen = [c for c in outcomes.values() if flagged(c) and c["card"] in archived]
    random.Random(args.seed).shuffle(chosen)
    text = "\n".join(dossier(c, archived, runs, outcomes) for c in chosen[:args.count])
    open(args.out, "w", encoding="utf-8").write(text)
    print(f"{len(chosen)} flagged cards with archived text; {min(args.count, len(chosen))} written to {args.out}")


if __name__ == "__main__":
    main()
