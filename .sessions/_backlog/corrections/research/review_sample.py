"""Choose 20 tagged cards across the top categories for the person to check, the person's own words first.

    python review_sample.py   -> reading/review-sample.md
"""
from __future__ import annotations
import glob, json, random
from pathlib import Path
import card_digests
from category_counts import category_of, person_spoke

HERE = Path(__file__).parent
QUOTA = {"Work treated as fine when it is not": 4, "Context not carried across practices, fidelities and formats": 3,
         "What was asked did not reach the work": 2, "Lost edits and stale content": 2, "Slowness and memory": 2,
         "Tool refuses or raises": 2, "Tool writes wrong content": 1, "Tests that cannot catch the fault": 1,
         "Queue and hand-out errors": 1, "Identity breaks on rename or join": 1}


def main() -> None:
    tags = [json.loads(line) for file in sorted(glob.glob(str(HERE / "reading/tags-0*.jsonl"))) for line in open(file, encoding="utf-8") if line.strip()]
    cards, runs = card_digests.cards_archived(), card_digests.runs_by_card("2026-12-11")
    random.seed(5)
    random.shuffle(tags)
    tags.sort(key=lambda tag: not person_spoke(runs.get(tag["card"], [])))
    chosen, taken = [], set()
    for category, wanted in QUOTA.items():
        for tag in tags:
            symptoms = tag.get("symptom") or []
            symptoms = symptoms if isinstance(symptoms, list) else [symptoms]
            if tag["card"] in taken or not tag.get("failure") or category not in {category_of(s) for s in symptoms}:
                continue
            chosen.append((category, tag)); taken.add(tag["card"]); wanted -= 1
            if not wanted:
                break
    lines = ["# Tags to check: 20 cards", "", "For each, say right, or what is wrong: the symptom (what went wrong), the cause (why), or whether it was a failure at all.", ""]
    for number, (category, tag) in enumerate(chosen, 1):
        card = cards.get(tag["card"], {})
        voice = "your words" if person_spoke(runs.get(tag["card"], [])) else "robot or lead"
        title = card.get("title") or card_digests.short(card.get("text", ""), 120)
        lines += [f"## {number}. {category} — card {tag['card']} ({voice})", f"**Card:** {card_digests.short(title, 160)}",
                  f"**Symptom:** {', '.join(tag['symptom']) if isinstance(tag['symptom'], list) else tag['symptom']}", f"**Cause:** {tag.get('cause')}",
                  f"**Evidence:** {card_digests.short(tag.get('evidence', ''), 300)}", f"**Reader's confidence:** {tag.get('confidence')}", ""]
    (HERE / "reading/review-sample.md").write_text("\n".join(lines), encoding="utf-8")
    print(len(chosen))


if __name__ == "__main__":
    main()
