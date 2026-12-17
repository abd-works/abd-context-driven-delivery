"""The MVP 1 run measures, computed from every session's queue-archive/runs.jsonl.

    python baseline.py <.sessions folder>
"""
import collections
import glob
import json
import statistics
import sys


def percentile(values, share):
    ordered = sorted(values)
    return ordered[min(int(share * len(ordered)), len(ordered) - 1)] if ordered else 0


def load(sessions):
    return [json.loads(line) for path in glob.glob(f"{sessions}/**/queue-archive/runs.jsonl", recursive=True) for line in open(path, encoding="utf-8")]


def by_card(runs, kind):
    cards = collections.defaultdict(list)
    for run in runs:
        if run["kind"] == kind:
            for card in run["cards"]:
                cards[card].append(run)
    return cards


def rework(cards, single_card_only):
    done = reworked = 0
    examples = []
    for card, runs in cards.items():
        runs = sorted(runs, key=lambda run: run["started"])
        if single_card_only and any(len(run["cards"]) > 1 for run in runs):
            continue
        finished = [place for place, run in enumerate(runs) if run["why_stopped"] == "done"]
        if not finished:
            continue
        done += 1
        if finished[0] < len(runs) - 1:
            reworked += 1
            examples.append(card)
    return done, reworked, examples


def main(sessions):
    runs = load(sessions)
    robots, reviews = by_card(runs, "robot"), by_card(runs, "review")
    robot_runs = [run for run in runs if run["kind"] == "robot"]
    print(f"runs: {len(runs)} ({collections.Counter(run['kind'] for run in runs)}), from {min(r['started'] for r in runs)[:10]} to {max(r['started'] for r in runs)[:10]}")
    per_card = [len(v) for v in robots.values()]
    print(f"robot cards: {len(robots)}; runs per card median {statistics.median(per_card)}, 90th percentile {percentile(per_card, .9)}, most {max(per_card)}; more than one run {sum(n > 1 for n in per_card) / len(per_card):.1%}")
    for strict in (False, True):
        done, reworked, examples = rework(robots, strict)
        print(f"rework after done ({'cards whose runs name only that card' if strict else 'all robot cards'}): {reworked} of {done} = {reworked / done:.1%}; e.g. {examples[:5]}")
    print(f"why robot runs stopped: {collections.Counter(run['why_stopped'] for run in robot_runs).most_common()}")
    working = [sum(r["working_seconds"] for r in v) for v in robots.values()]
    waiting = [sum(r["waiting_seconds"] for r in v) for v in robots.values()]
    print(f"working seconds per card: median {statistics.median(working):.0f}, 90th percentile {percentile(working, .9)}; waiting median {statistics.median(waiting):.0f}, 90th percentile {percentile(waiting, .9)}")
    output = [sum(r["output_tokens"] for r in v) for v in robots.values()]
    peak = [r["peak_context_tokens"] for r in robot_runs]
    print(f"output tokens per card: median {statistics.median(output):.0f}; context at its fullest per run: median {statistics.median(peak):.0f}, 90th percentile {percentile(peak, .9)}")
    print(f"robot runs with a summary after the context filled: {sum(1 for r in robot_runs if r['digest']['compactions']) / len(robot_runs):.1%}")
    errors = [r["digest"]["tool_errors"] for r in robot_runs]
    print(f"tool errors per robot run: median {statistics.median(errors)}, 90th percentile {percentile(errors, .9)}")
    corrected = {card for run in runs for score in run["scores"] for card in run["cards"]
                 if (score["name"] == "interrupted" and score["value"] == "correction") or score["name"] == "interruption_filed"}
    all_cards = {card for run in runs for card in run["cards"]}
    print(f"cards with a correction (interruption labelled a correction, or filed by the lead): {len(corrected)} of {len(all_cards)} = {len(corrected) / len(all_cards):.1%}")
    print(f"reviews: {sum(len(v) for v in reviews.values())} runs over {len(reviews)} cards; robot cards reviewed {len(set(reviews) & set(robots)) / len(robots):.1%}")
    print(f"scores: {collections.Counter((s['name'], str(s['value'])) for r in runs for s in r['scores'])}")
    with_commits = [r for r in robot_runs if r["commits"]]
    print(f"robot runs with commits: {len(with_commits)}; commits touching specs {sum(1 for r in with_commits for c in r['commits'] if c['specs']) / max(1, sum(len(r['commits']) for r in with_commits)):.1%}")


if __name__ == "__main__":
    main(sys.argv[1])
