"""Join each history commit to the chat that made it, by the `[branch hash] subject` line git prints into the chat's
transcript when it commits; the chat's runs then give its cards and session. Reads moved transcripts from their
compressed copies.

    python commit_chats.py --deltas graph-deltas.jsonl --sessions <repo>/.sessions --out commit-chats.jsonl
"""
from __future__ import annotations
import argparse, glob, gzip, json, os, re, subprocess
from datetime import datetime
from collections import defaultdict

PRINTED = re.compile(r"\[([\w./-]+)(?: \(root-commit\))? ([0-9a-f]{7,12})\]")
COPIES = os.path.expanduser("~/.cdd/transcripts")


def opened(path: str):
    if os.path.exists(path):
        return open(path, encoding="utf-8", errors="replace")
    for line in open(os.path.join(COPIES, "manifest.jsonl"), encoding="utf-8"):
        entry = json.loads(line)
        if os.path.normcase(entry["source"]) == os.path.normcase(path):
            return gzip.open(os.path.join(COPIES, entry["copy"]), "rt", encoding="utf-8", errors="replace")
    return None


def commit_times(sessions: str) -> dict[str, float]:
    repo = os.path.dirname(os.path.abspath(sessions))
    log = subprocess.run(["git", "-C", repo, "log", "--format=%H %cI", "--since=2026-11-10", "main"],
                         capture_output=True, text=True, check=True).stdout
    return {sha: datetime.fromisoformat(time).timestamp() for sha, time in (line.split() for line in log.splitlines())}


def at(run: dict, time: float | None) -> bool:
    """The run the commit was made in: its window, with two minutes after for the commit's own output."""
    if time is None:
        return False
    start = datetime.fromisoformat(run["started"].replace("Z", "+00:00")).timestamp()
    end = datetime.fromisoformat(run["ended"].replace("Z", "+00:00")).timestamp()
    return start <= time <= end + 120


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--deltas", default="graph-deltas.jsonl")
    parser.add_argument("--sessions", required=True)
    parser.add_argument("--out", default="commit-chats.jsonl")
    args = parser.parse_args()
    commits = [json.loads(line)["source"] for line in open(args.deltas, encoding="utf-8")]
    by_prefix = {sha[:7]: sha for sha in commits}
    runs_of_chat: dict[str, list[dict]] = defaultdict(list)
    transcripts: dict[str, str] = {}
    for file in glob.glob(os.path.join(args.sessions, "**/queue-archive/runs.jsonl"), recursive=True):
        for line in open(file, encoding="utf-8"):
            run = json.loads(line)
            runs_of_chat[run["chat"]].append(run)
            if run.get("transcript"):
                transcripts[run["transcript"]] = run["chat"]
    when = commit_times(args.sessions)
    made_by: dict[str, set] = defaultdict(set)
    for number, (path, chat) in enumerate(sorted(transcripts.items())):
        handle = opened(path)
        if handle is None:
            continue
        with handle:
            for line in handle:
                for branch, short in PRINTED.findall(line):
                    sha = by_prefix.get(short[:7])
                    if sha and sha.startswith(short):
                        made_by[sha].add(chat)
        if number % 50 == 0:
            print(number, len(transcripts), len(made_by), flush=True)
    with open(args.out, "w", encoding="utf-8") as out:
        for sha in commits:
            chats = sorted(made_by.get(sha, ()))
            runs = [run for chat in chats for run in runs_of_chat[chat] if at(run, when.get(sha))]
            out.write(json.dumps({"source": sha, "chats": chats,
                                  "sessions": sorted({run["session"] for run in runs}),
                                  "cards": sorted({card for run in runs for card in run["cards"]})}) + "\n")
    print("done", len(made_by), "of", len(commits), "commits found in a transcript")


if __name__ == "__main__":
    main()
