"""The delta pass's second half: what each card's commits left in the graph, joined to the card's runs, so error analysis
reads a card's outcome beside its transcript (the person, 2026-12-16: the graph history plus the run log tied to it is
our log).

For each card named in the graph history's commits it reads:
- what its commits changed: nodes added, removed and changed, violations added and removed by rule, measures made worse;
- what came after: nodes of its own that another card changed within the window (reworked, and by which cards), and
  nodes it added that any later commit removed within the window (torn out);
- its runs from every session's queue-archive/runs.jsonl: how many, why each stopped, the person's interruptions,
  answers and reopens, working seconds and tokens, and the transcripts they point at.

    python card_outcomes.py --deltas graph-deltas.jsonl --sessions <repo>/.sessions --out card-outcomes.jsonl
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import subprocess
from collections import Counter, defaultdict
from datetime import datetime, timedelta

# Measures where a larger figure is worse: paths, nesting, size of the classes a node depends on and is reached by.
WORSE_WHEN_HIGHER = ("paths_through", "total_complexity", "max_control_flow_depth", "methods_set_off",
                     "classes_depended_on", "unshared_method_groups", "unresolved_calls_on_outside_objects",
                     "unresolved_calls_otherwise")
WINDOW = timedelta(days=14)


def commit_dates(repo: str) -> dict[str, datetime]:
    out = subprocess.run(["git", "-C", repo, "log", "--format=%H %cI", "main"], capture_output=True, text=True,
                         check=True).stdout
    return {sha: datetime.fromisoformat(when) for sha, when in (line.split(" ", 1) for line in out.splitlines())}


def runs_by_card(sessions: str) -> dict[str, list[dict]]:
    found: dict[str, list[dict]] = defaultdict(list)
    for path in glob.glob(os.path.join(sessions, "**", "queue-archive", "runs.jsonl"), recursive=True):
        for line in open(path, encoding="utf-8"):
            run = json.loads(line)
            for card in run.get("cards", []):
                found[card].append(run)
    return found


# Measures of a node's own body. A change to one means the node itself was edited; the other measures (methods one call
# sets off, classes depended on) also move when something the node calls changes, so they say nothing of who edited it.
OWN_BODY = ("line_count", "paths_through", "readability_score", "expect_count", "method_count")


def touched(detail: dict) -> set[str]:
    """The nodes a commit edited itself: added, removed, or with a measure of their own body changed."""
    edited = {node for node, changed in detail["measures"].items() if any(name in changed for name in OWN_BODY)}
    return set(detail["nodes_added"]) | set(detail["nodes_removed"]) | edited


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--deltas", required=True)
    parser.add_argument("--sessions", required=True)
    parser.add_argument("--repo", default=".")
    parser.add_argument("--out", required=True)
    args = parser.parse_args()
    dates = commit_dates(args.repo)
    commits = []
    for line in open(args.deltas, encoding="utf-8"):
        delta = json.loads(line)
        delta["when"] = dates.get(delta["source"])
        if delta["when"]:
            commits.append(delta)
    commits.sort(key=lambda delta: delta["when"])
    runs = runs_by_card(args.sessions)

    cards: dict[str, dict] = defaultdict(lambda: {"commits": [], "nodes": set(), "added": set(), "violations": Counter(),
                                                  "worse": Counter(), "renumbered": 0})
    for delta in commits:
        for card in delta["cards"]:
            mine = cards[card]
            mine["commits"].append(delta)
            mine["nodes"] |= touched(delta["detail"])
            mine["added"] |= set(delta["detail"]["nodes_added"])
            mine["violations"].update(delta["violations_by_rule"])
            mine["renumbered"] += delta.get("renumbered", 0)
            for changed in delta["detail"]["measures"].values():
                for name in WORSE_WHEN_HIGHER:
                    if changed.get(name, 0) > 0:
                        mine["worse"][name] += changed[name]

    with open(args.out, "w", encoding="utf-8") as out:
        for card, mine in cards.items():
            last = mine["commits"][-1]["when"]
            reworked: Counter = Counter()
            reworked_nodes: set[str] = set()
            torn_out: set[str] = set()
            for later in commits:
                if later["when"] <= last or later["when"] > last + WINDOW:
                    continue
                if card not in later["cards"]:
                    hit = mine["nodes"] & touched(later["detail"])
                    if hit:
                        reworked_nodes |= hit
                        for other in later["cards"] or ["(no card)"]:
                            reworked[other] += len(hit)
                torn_out |= mine["added"] & set(later["detail"]["nodes_removed"])
            card_runs = runs.get(card, [])
            scores = Counter(score.get("name") for run in card_runs for score in run.get("scores", []))
            out.write(json.dumps({
                "card": card, "first": mine["commits"][0]["when"].isoformat(), "last": last.isoformat(),
                "commits": [delta["source"][:9] for delta in mine["commits"]],
                "subjects": [delta["subject"][:120] for delta in mine["commits"][:5]],
                "nodes_touched": len(mine["nodes"]), "nodes_added": len(mine["added"]),
                "violations_net": sum(mine["violations"].values()),
                "violations_by_rule": {rule: n for rule, n in mine["violations"].most_common() if n},
                "measures_worse": dict(mine["worse"]), "renumbered": mine["renumbered"],
                "reworked_nodes": len(reworked_nodes), "reworked_by": dict(reworked.most_common(5)),
                "torn_out": len(torn_out),
                "runs": len(card_runs), "why_stopped": dict(Counter(run.get("why_stopped") for run in card_runs)),
                "scores": dict(scores),
                "working_seconds": sum(run.get("working_seconds", 0) for run in card_runs),
                "output_tokens": sum(run.get("output_tokens", 0) for run in card_runs),
                "transcripts": sorted({run.get("transcript", "") for run in card_runs} - {""}),
            }, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
