"""What each commit changed in code quality and drawing layout, measured on only the files it changed, before and after.

A commit's delta is the measures of the files it changed as the commit left them, less the same files as its parent had
them, so no commit is measured over the whole repository. The code measures are those Clean Engineering holds code to
(`limit-paths-through-a-function`, `limit-function-lines`, `limit-module-file-lines`, `keep-module-files-maintainable`,
`limit-class-complexity`), taken with the tools the project chooses (lizard; radon for Python); the layout measures are
`layout_score.py`'s. Run it with the metrics venv's Python, which has lizard and radon:

    ~/.cdd/metrics/venv/Scripts/python.exe commit_deltas.py --repo <checkout> --since 2026-11-17 --out <file.jsonl>
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import time
from collections import defaultdict
from pathlib import Path

import lizard
from radon.metrics import mi_visit

sys.path.insert(0, str(Path(__file__).parent))
import layout_score  # noqa: E402

CODE = re.compile(r"\.(py|ts|tsx|js)$")
LEFT_OUT = re.compile(r"(^|/)(node_modules|fixtures|_examples|demos|dist|build)/|\.d\.ts$|\.min\.js$")
DRAWING = re.compile(r"\.(drawio|whiteboard)$")
CARD = re.compile(r"(?<![0-9a-f-])[0-9a-f]{12}(?![0-9a-f-])")
PATHS_LIMIT, FUNCTION_LINES_LIMIT, FILE_LINES_LIMIT, MAINTAINABLE_LIMIT, CLASS_COMPLEXITY_LIMIT = 10, 50, 800, 20, 100
LAYOUT_MEASURES = ("node_overlaps", "edge_crossings", "edges_through_shapes", "edges_reentering_own_card", "bends", "width")


def git(repo: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, encoding="utf-8", errors="replace").stdout


class Blobs:
    """File contents at a commit, read through one `git cat-file --batch` kept open, not a process for each file."""

    def __init__(self, repo: Path) -> None:
        self.process = subprocess.Popen(["git", "-C", str(repo), "cat-file", "--batch"], stdin=subprocess.PIPE, stdout=subprocess.PIPE)

    def of(self, commit: str, path: str) -> bytes | None:
        self.process.stdin.write(f"{commit}:{path}\n".encode("utf-8"))
        self.process.stdin.flush()
        header = self.process.stdout.readline().decode("utf-8", errors="replace").split()
        if len(header) < 3 or header[1] != "blob":
            return None
        data = self.process.stdout.read(int(header[2]))
        self.process.stdout.read(1)
        return data


BLOBS: Blobs | None = None


def blob(repo: Path, commit: str, path: str) -> bytes | None:
    global BLOBS
    BLOBS = BLOBS or Blobs(repo)
    return BLOBS.of(commit, path)


def code_measures(path: str, text: str) -> dict:
    """The measured-limit facts of one code file, and how many of its functions and classes break each limit."""
    analysed = lizard.analyze_file.analyze_source_code(path, text)
    functions = analysed.function_list
    by_class = defaultdict(int)
    for function in functions:
        if "::" in function.long_name or "." in function.name:
            by_class[function.name.rsplit(".", 1)[0].split("::")[0]] += function.cyclomatic_complexity
    measures = {
        "files": 1,
        "lines_of_code": analysed.nloc,
        "functions": len(functions),
        "paths_total": sum(f.cyclomatic_complexity for f in functions),
        "functions_over_paths_limit": sum(f.cyclomatic_complexity > PATHS_LIMIT for f in functions),
        "functions_over_lines_limit": sum(f.nloc > FUNCTION_LINES_LIMIT for f in functions),
        "classes_over_complexity_limit": sum(total > CLASS_COMPLEXITY_LIMIT for total in by_class.values()),
        "files_over_lines_limit": int(analysed.nloc > FILE_LINES_LIMIT),
    }
    if path.endswith(".py"):
        try:
            maintainability = mi_visit(text, multi=True)
        except (SyntaxError, ValueError):
            maintainability = None
        measures["files_unmaintainable"] = int(maintainability is not None and maintainability < MAINTAINABLE_LIMIT)
        measures["files_not_parsed"] = int(maintainability is None)
    return measures


def layout_measures(path: str, data: bytes, scratch: Path) -> dict:
    """The layout facts of one drawing, added up over its pages."""
    kept = scratch / Path(path).name
    kept.write_bytes(data)
    try:
        if path.endswith(".whiteboard"):
            scores = [layout_score.score_whiteboard(str(kept))]
        else:
            scores = [layout_score.score_drawio_page(model) for _, model in layout_score.pages(str(kept))]
    except Exception as unreadable:  # a drawing an old commit left half written: counted, never guessed
        return {"drawings_not_read": 1, "_why": str(unreadable)[:120]}
    return {"drawings": 1, **{name: sum(score.get(name, 0) for score in scores) for name in LAYOUT_MEASURES}}


def added(total: dict, measures: dict) -> None:
    for name, value in measures.items():
        if not name.startswith("_"):
            total[name] = total.get(name, 0) + value


def measured(repo: Path, commit: str, paths: list[str], scratch: Path) -> dict:
    """The measures of paths as commit has them; a path the commit does not hold adds nothing."""
    total: dict = {}
    for path in paths:
        data = blob(repo, commit, path)
        if data is None:
            continue
        if DRAWING.search(path):
            added(total, layout_measures(path, data, scratch))
        else:
            added(total, code_measures(path, data.decode("utf-8", errors="replace")))
    return total


def delta_of(before: dict, after: dict) -> dict:
    return {name: after.get(name, 0) - before.get(name, 0) for name in sorted(set(before) | set(after)) if after.get(name, 0) != before.get(name, 0)}


def commits(repo: Path, since: str) -> list[tuple[str, str, str, str]]:
    """Every commit since the date on any branch, but merges, oldest first: hash, parent, time and message."""
    log = git(repo, "log", "--all", "--no-merges", "--reverse", f"--since={since}", "--format=%H%x1f%P%x1f%aI%x1f%B%x1e")
    found = []
    for record in log.split("\x1e"):
        parts = record.strip("\n").split("\x1f")
        if len(parts) == 4 and parts[1]:
            found.append((parts[0], parts[1].split()[0], parts[2], parts[3]))
    return found


def measured_paths(repo: Path, commit: str) -> list[str]:
    changed = git(repo, "diff-tree", "--no-commit-id", "--name-only", "-r", commit).splitlines()
    return [path for path in changed if (CODE.search(path) or DRAWING.search(path)) and not LEFT_OUT.search(path)]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", default=".")
    parser.add_argument("--since", default="2026-11-17")
    parser.add_argument("--out", required=True)
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--whole", default="", help="measure every code file and drawing at this commit once, the start the deltas add to")
    args = parser.parse_args()
    repo, out = Path(args.repo).resolve(), Path(args.out)
    scratch = out.parent / "commit-deltas-scratch"
    scratch.mkdir(parents=True, exist_ok=True)
    if args.whole:
        every = [path for path in git(repo, "ls-tree", "-r", "--name-only", args.whole).splitlines()
                 if (CODE.search(path) or DRAWING.search(path)) and not LEFT_OUT.search(path)]
        whole = {"hash": git(repo, "rev-parse", args.whole).strip(), "whole": True, "files_measured": len(every), "after": measured(repo, args.whole, every, scratch)}
        out.write_text(json.dumps(whole, ensure_ascii=False) + "\n", encoding="utf-8") if not out.exists() else None
        print(json.dumps(whole), flush=True)
        return
    done = {json.loads(line)["hash"] for line in open(out, encoding="utf-8")} if out.exists() else set()
    todo = [c for c in commits(repo, args.since) if c[0] not in done][: args.limit or None]
    started = time.time()
    with open(out, "a", encoding="utf-8") as kept:
        for number, (commit, parent, at, message) in enumerate(todo, 1):
            paths = measured_paths(repo, commit)
            before = measured(repo, parent, paths, scratch) if paths else {}
            after = measured(repo, commit, paths, scratch) if paths else {}
            record = {"hash": commit, "parent": parent, "at": at, "subject": message.splitlines()[0][:200] if message else "",
                      "cards": sorted(set(CARD.findall(message))), "paths": paths, "before": before, "after": after, "delta": delta_of(before, after)}
            kept.write(json.dumps(record, ensure_ascii=False) + "\n")
            if number % 100 == 0:
                print(f"{number}/{len(todo)} commits, {time.time() - started:.0f} s", flush=True)
    print(f"{len(todo)} commits measured in {time.time() - started:.0f} s", flush=True)


if __name__ == "__main__":
    main()
