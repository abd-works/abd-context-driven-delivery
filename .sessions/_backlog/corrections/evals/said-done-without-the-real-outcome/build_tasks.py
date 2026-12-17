"""Theme 1 test set from one day of a session's cards: every card a review sent back after it was called done, and
every defect the person raised, each with the commits it was called done at and the commits that fixed it.

    python build_tasks.py --session ../../../../graph-fixes --bodies <git log --format='%x01%h %cI%n%B' dump> --day 2026-12-16
"""
from __future__ import annotations
import argparse, glob, json, re
from collections import defaultdict
from pathlib import Path

REVIEW = re.compile(r"[Ff]rom the review of card (\w{12})(?: \(([^)]*)\))?")
SHA = re.compile(r"\b[0-9a-f]{9}\b")
PERSON = re.compile(r"The person,? (?:\d{4}-\d\d-\d\d)?[^\"“]{0,120}([\"“][^\"”]{5,400}[\"”])")


QUOTED = re.compile(r"[\"“']([^\"”']{12,400})[\"”']")


def said(text: str) -> str:
    """The person's own words on the card: the first quotation after 'The person', else the sentence that follows."""
    after = text[re.search("the person", text, re.I).start():]
    quoted = QUOTED.search(after)
    return quoted.group(1) if quoted else after[:300]


def cards_of(session: Path, day: str) -> dict[str, dict]:
    cards: dict[str, dict] = {}
    stamp = day.replace("-", "")
    files = sorted(glob.glob(str(session / "queue-archive" / f"prompt-queue-{stamp}T*.json"))) + [str(session / "latest-prompt-queue.json")]
    for file in files:
        held = json.load(open(file, encoding="utf-8"))
        for card in held.get("prompts", []) if isinstance(held, dict) else held:
            cards.setdefault(card["id"], card)
    return cards


def commits_by_card(bodies: str) -> dict[str, list[str]]:
    found: dict[str, list[str]] = defaultdict(list)
    for part in open(bodies, encoding="utf-8", errors="replace").read().split("\x01")[1:]:
        head, _, body = part.partition("\n")
        sha = head.split()[0]
        for card in set(re.findall(r"\b[0-9a-f]{12}\b", body)):
            found[card].append(sha)
    return {card: list(reversed(shas)) for card, shas in found.items()}


def tasks(cards: dict[str, dict], commits: dict[str, list[str]]) -> list[dict]:
    out = []
    for card_id, card in cards.items():
        review = REVIEW.search(card["text"])
        person = PERSON.search(card["text"])
        if review:
            done_card = review.group(1)
            out.append({"task": card_id, "kind": "sent back by review", "done_card": done_card,
                        "done_title": cards.get(done_card, {}).get("title", ""),
                        "done_commits": SHA.findall(review.group(2) or "") or commits.get(done_card, []),
                        "found": card.get("title", ""), "found_text": card["text"][:1200],
                        "fix_card": card_id, "fix_commits": commits.get(card_id, []),
                        "check": "Each defect the review names is a failing example on done_commits and passes on fix_commits.",
                        "grader": "code; a walk where the defect is on screen"})
        elif re.search("the person", card["text"], re.I) and ("bug-fix" in card["text"] or "URGENT" in card["text"]) \
                and "no code changes" not in card["text"]:
            out.append({"task": card_id, "kind": "raised by the person", "person_said": said(card["text"]),
                        "found": card.get("title", ""), "found_text": card["text"][:1200],
                        "fix_card": card_id, "fix_commits": commits.get(card_id, []),
                        "check": "What the person did reproduces the defect before fix_commits and works after them.",
                        "grader": "e2e walk, then the person"})
    return out


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--session", required=True)
    parser.add_argument("--bodies", required=True)
    parser.add_argument("--day", default="2026-12-16")
    parser.add_argument("--out", default="tasks.jsonl")
    args = parser.parse_args()
    found = tasks(cards_of(Path(args.session), args.day), commits_by_card(args.bodies))
    with open(args.out, "w", encoding="utf-8") as out:
        for task in found:
            out.write(json.dumps(task, ensure_ascii=False) + "\n")
    kinds = defaultdict(int)
    for task in found:
        kinds[task["kind"]] += 1
    no_commits = sum(1 for t in found if not t["fix_commits"]) 
    print(dict(kinds), "tasks;", no_commits, "with no fix commit found yet")


if __name__ == "__main__":
    main()
