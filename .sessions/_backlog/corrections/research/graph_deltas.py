"""What each commit of the graph's history changed: its measures and its violations, read from git's diff of two saves of
the graph, so nothing is kept beside the history (the person, 2026-12-16: "read metrics of the base, track deltas by
reading the changed facts and measures and violations").

A node's line in graph.json holds its facts, a code measure among them; a violation's line names its rule and node.
Where a node is in its file (its lines, and the lines its edges name it on) moves whenever an edit above it adds or takes
out lines, so those are left out of the measures.

    python graph_deltas.py [--repo .] [--ref refs/graph-history/main] [--since <history commit>] [--out <file.jsonl>]
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from collections import Counter, defaultdict

# Where a node sits in its file, which any edit above it moves: never a measure of the node.
PLACE = frozenset({"line", "end_line", "return_line", "named_on", "body_text", "body_fingerprint"})
SOURCE = re.compile(r"^Source: ([0-9a-f]{40})$", re.MULTILINE)
CARDS = re.compile(r"^Cards: (.+)$", re.MULTILINE)
DECODER = json.JSONDecoder()
# A BDD node's id carries its line (card 6e1e48157140), so an edit above it changes the id; the delta pairs such ids by
# the id with its line taken out, and counts them as renumbered, not as a node removed and one added.
LINE_IN_ID = re.compile(r":\d+:")


def same_node(node_id: str) -> str:
    return LINE_IN_ID.sub(":#:", node_id)


def git(repo: str, *args: str) -> str:
    return subprocess.run(["git", "-C", repo, *args], capture_output=True, text=True, encoding="utf-8", errors="replace", check=True).stdout


def record_of(line: str) -> dict | None:
    """The record a line of graph.json holds: a node, an edge or a violation, read as the first value on the line, since
    the last record of a list is followed on its line by the list's end; none for the file's other lines."""
    try:
        value, _end = DECODER.raw_decode(line.lstrip(","))
    except json.JSONDecodeError:
        return None
    return value if isinstance(value, dict) else None


def measures_of(node: dict) -> dict[str, float]:
    """The figures among a node's facts, its place in its file left out."""
    return {name: value for name, value in (node.get("facts") or {}).items()
            if name not in PLACE and isinstance(value, (int, float)) and not isinstance(value, bool)}


def violation_key(record: dict) -> tuple[str, str]:
    return record.get("rule", ""), record.get("node_id", "")


def delta(diff_lines: list[str]) -> dict:
    """The measures and violations one commit changed, by node, read from its diff of graph.json."""
    removed: dict[str, dict] = {}
    added: dict[str, dict] = {}
    violations_gone: Counter = Counter()
    violations_new: Counter = Counter()
    for line in diff_lines:
        if not line or line[0] not in "+-" or line.startswith(("+++", "---")):
            continue
        record = record_of(line[1:])
        if record is None:
            continue
        if "rule" in record and "node_id" in record and "message" in record:
            (violations_new if line[0] == "+" else violations_gone)[violation_key(record)] += 1
        elif "node_id" in record:
            (added if line[0] == "+" else removed)[record["node_id"]] = record
    renumbered = 0
    for key in (set(map(same_node, removed)) & set(map(same_node, added))) - (set(removed) & set(added)):
        renumbered += 1
    removed = {same_node(node_id): record for node_id, record in removed.items()}
    added = {same_node(node_id): record for node_id, record in added.items()}
    measures: dict[str, dict[str, float]] = {}
    for node_id in set(removed) | set(added):
        old, new = measures_of(removed.get(node_id, {})), measures_of(added.get(node_id, {}))
        changed = {name: new.get(name, 0) - old.get(name, 0) for name in set(old) | set(new) if new.get(name, 0) != old.get(name, 0)}
        if changed:
            measures[node_id] = changed
    new = violations_new - violations_gone
    gone = violations_gone - violations_new
    by_rule: dict[str, int] = defaultdict(int)
    for (rule, _node), count in new.items():
        by_rule[rule] += count
    for (rule, _node), count in gone.items():
        by_rule[rule] -= count
    return {"nodes_added": sorted(set(added) - set(removed)), "nodes_removed": sorted(set(removed) - set(added)),
            "renumbered": renumbered, "measures": measures, "violations_added": sorted(f"{rule} {node}" for rule, node in new.elements()),
            "violations_removed": sorted(f"{rule} {node}" for rule, node in gone.elements()),
            "violations_by_rule": {rule: count for rule, count in sorted(by_rule.items()) if count}}


def commits(repo: str, ref: str, since: str):
    """Each history commit's message and diff of graph.json, oldest first, from one git process: git keeps the snapshots
    as chains of deltas, and one process reuses each snapshot it rebuilt for the next, where a git call per commit
    rebuilds every one from the start (about 13 s a commit at the old end of the history, against under 1 s)."""
    span = f"{since}..{ref}" if since else ref
    process = subprocess.Popen(["git", "-C", repo, "log", "--reverse", "-p", "--unified=0", "--format=\x01%H%n%B\x02",
                                span, "--", "graph.json"], stdout=subprocess.PIPE, encoding="utf-8", errors="replace")
    sha, message, diff, in_message = "", [], [], False
    for raw in process.stdout:
        line = raw.rstrip("\n")
        if line.startswith("\x01"):
            if sha:
                yield sha, "\n".join(message), diff
            sha, message, diff, in_message = line[1:], [], [], True
        elif in_message:
            if line.endswith("\x02"):
                message.append(line[:-1])
                in_message = False
            else:
                message.append(line)
        else:
            diff.append(line)
    if sha:
        yield sha, "\n".join(message), diff
    process.wait()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", default=".")
    parser.add_argument("--ref", default="refs/graph-history/main")
    parser.add_argument("--since", default="")
    parser.add_argument("--out", default="")
    args = parser.parse_args()
    out = open(args.out, "w", encoding="utf-8") if args.out else sys.stdout
    for after, message, diff in commits(args.repo, args.ref, args.since):
        source = SOURCE.search(message)
        cards = CARDS.search(message)
        found = delta(diff)
        totals = Counter()
        for changed in found["measures"].values():
            totals.update(changed)
        line = {"history": after[:12], "source": source.group(1) if source else "", "subject": message.splitlines()[0][10:],
                "cards": cards.group(1).split() if cards else [], "violations": sum(found["violations_by_rule"].values()),
                "violations_by_rule": found["violations_by_rule"], "measures_total": dict(totals),
                "nodes_added": len(found["nodes_added"]), "nodes_removed": len(found["nodes_removed"]),
                "renumbered": found["renumbered"], "detail": found}
        out.write(json.dumps(line, ensure_ascii=False) + "\n")
        out.flush()


if __name__ == "__main__":
    main()
