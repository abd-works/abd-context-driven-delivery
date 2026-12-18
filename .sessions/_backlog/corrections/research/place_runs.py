"""Move the converter's output into each session's queue-archive/runs.jsonl, matching the cut-short worktree folder names
to the session folders under .sessions and .sessions/_complete, and counting an unclear interruption as a correction.

    python place_runs.py <converter output folder> <.sessions folder>
"""
import collections
import glob
import json
import os
import sys
from pathlib import Path


def session_folders(sessions: Path) -> dict[str, Path]:
    known = {p.name: p for p in sessions.iterdir() if p.is_dir() and not p.name.startswith("_")}
    known.update({p.name: p for p in (sessions / "_complete").iterdir() if p.is_dir()})
    return known


def target(name: str, known: dict[str, Path], sessions: Path) -> Path:
    if name in ("abd-context-driven-delivery-worktrees", "unknown"):
        return sessions / "main"
    if name in known:
        return known[name]
    matches = [path for folder, path in known.items() if folder.startswith(name)]
    return matches[0] if len(matches) == 1 else sessions / name


def main(source: Path, sessions: Path) -> None:
    known = session_folders(sessions)
    buckets = collections.defaultdict(list)
    for kept in source.glob("*/queue-archive/runs.jsonl"):
        folder = target(kept.parent.parent.name, known, sessions)
        for line in open(kept, encoding="utf-8"):
            run = json.loads(line)
            run["session"] = folder.name
            for score in run["scores"]:
                if score["name"] == "interrupted" and score["value"] == "unclear":
                    score["value"], score["note"] = "correction", score["note"] + " [label: unclear, counted as correction]"
            buckets[folder].append(run)
    for old in glob.glob(str(sessions / "**" / "queue-archive" / "runs.jsonl"), recursive=True):
        os.remove(old)
    for folder, runs in buckets.items():
        (folder / "queue-archive").mkdir(parents=True, exist_ok=True)
        with open(folder / "queue-archive" / "runs.jsonl", "w", encoding="utf-8") as kept:
            for run in sorted(runs, key=lambda run: run["started"]):
                kept.write(json.dumps(run, ensure_ascii=False) + "\n")
        print(folder, len(runs))


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
