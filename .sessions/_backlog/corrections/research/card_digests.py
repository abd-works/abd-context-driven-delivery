"""Every card since a date, with its text, steps, runs and the person's interruptions, written as markdown digests in
batches for the evaluator to tag (Phase 0 of MVP 1). Signals only flag; the reading decides.

    python card_digests.py --since 2026-12-11 --out reading/ [--batch 40]
"""
from __future__ import annotations
import argparse, glob, json, random
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]


def cards_archived() -> dict[str, dict]:
    cards: dict[str, dict] = {}
    for file in sorted(glob.glob(str(ROOT / ".sessions/**/queue-archive/2*.json"), recursive=True)):
        try:
            archive = json.load(open(file, encoding="utf-8"))
        except (json.JSONDecodeError, UnicodeDecodeError) as error:
            raise SystemExit(f"{file}: {error}")
        for prompt in archive.get("prompts", []):
            cards[prompt["id"]] = {**prompt, "taken_off": archive.get("taken_off", ""), "archive": Path(file).name}
    return cards


def runs_by_card(since: str) -> dict[str, list[dict]]:
    found: dict[str, list[dict]] = defaultdict(list)
    for file in glob.glob(str(ROOT / ".sessions/**/queue-archive/runs.jsonl"), recursive=True):
        for line in open(file, encoding="utf-8"):
            run = json.loads(line)
            if run["started"] >= since:
                for card in run["cards"]:
                    found[card].append(run)
    return found


# Signals that carry the person's own words or act: every such card is read; the rest are sampled.
PERSON = {"interruption_filed", "interrupted", "reopened", "answered"}


def signals(runs: list[dict]) -> list[str]:
    names = [score["name"] for run in runs for score in run["scores"]]
    flagged = [name for name in ("interruption_filed", "interrupted", "reopened", "answered") if name in names]
    robot = [run for run in runs if run["kind"] == "robot"]
    if len(robot) > 1:
        flagged.append(f"{len(robot)} robot runs")
    if any(run["why_stopped"] not in ("done",) for run in robot):
        flagged.append("robot run stopped not done")
    if any(run["kind"] == "review" for run in runs):
        flagged.append("reviewed")
    return flagged


def short(text: str, limit: int) -> str:
    text = " ".join(str(text).split())
    return text if len(text) <= limit else text[:limit] + " …"


def digest(card_id: str, card: dict, runs: list[dict]) -> str:
    out = [f"## Card {card_id}: {short(card.get('title') or card.get('text', ''), 120)}",
           f"Signals: {', '.join(signals(runs)) or 'none'}", "", "**Text:** " + short(card.get("text", "(not archived)"), 900)]
    steps = card.get("steps") or []
    if steps:
        out.append("**Steps:**")
        out += [f"- [{step.get('state', '')}] {short(step.get('text', ''), 220)}" for step in steps]
    for run in sorted(runs, key=lambda run: run["started"]):
        digest_ = run.get("digest", {})
        out.append(f"**Run** {run['kind']} {run['robot']} {run['started'][:16]} {run['working_seconds']} s working, "
                   f"stopped: {run['why_stopped']}, tool errors {digest_.get('tool_errors', 0)}, commits {len(run['commits'])}, "
                   f"compactions {digest_.get('compactions', 0)}")
        for sample in (digest_.get("error_samples") or [])[:1]:
            out.append(f"  - error: {short(sample, 200)}")
        for score in run["scores"]:
            out.append(f"  - {score['name']} {score['value']} by {score['by']}: {short(score['note'], 500)}")
        if run["kind"] != "lead" and digest_.get("final_report"):
            out.append("  - report: " + short(digest_["final_report"], 500))
    return "\n".join(out) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--since", default="2026-12-11")
    parser.add_argument("--out", default=str(Path(__file__).parent / "reading"))
    parser.add_argument("--batch", type=int, default=40)
    args = parser.parse_args()
    cards, runs = cards_archived(), runs_by_card(args.since)
    person = [card for card in runs if set(signals(runs[card])) & PERSON]
    other = [card for card in runs if card not in person and signals(runs[card]) and card in cards]
    clean = [card for card in runs if not signals(runs[card]) and card in cards and any(r["kind"] != "lead" for r in runs[card])]
    shuffle = random.Random(11).shuffle
    shuffle(other), shuffle(clean)
    chosen = person + other[:60] + clean[:40]
    flagged = person + other
    out = Path(args.out)
    out.mkdir(exist_ok=True)
    for index in range(0, len(chosen), args.batch):
        text = "".join(digest(card, cards.get(card, {}), runs[card]) + "\n" for card in chosen[index:index + args.batch])
        (out / f"batch-{index // args.batch + 1:02}.md").write_text(text, encoding="utf-8")
    print(f"{len(runs)} cards with runs since {args.since}; {len(flagged)} flagged, {len(clean)} clean with a robot or review run, "
          f"{len(chosen)} chosen into {(len(chosen) + args.batch - 1) // args.batch} batches; archived text for {sum(c in cards for c in chosen)}")


if __name__ == "__main__":
    main()
