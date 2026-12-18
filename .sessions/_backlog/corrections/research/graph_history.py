"""The knowledge graph's history, kept as the graph saved whole once and committed again for each source commit, so git
keeps each commit's delta: the nodes, measures and violations it changed (the person, 2026-12-16: "save the graph in its
entirety, track every change by committing the deltas, read metrics of the base, track deltas by reading the changed
facts and measures and violations").

The graph is built with today's CDD code in a scratch worktree of the source repository, at the start commit, and saved
as graph.json, a record to a line, in a commit of its own under refs/graph-history/main of the source repository. Each later commit of the source's main line is checked out
in the scratch worktree, the files it changed are refreshed in the graph, and the graph is saved and committed again,
its message naming the source commit, its cards and the CDD commit that built it. Run it from the CDD checkout:

    python graph_history.py --source <repo> --scratch <folder> --start <commit> [--ref refs/graph-history/main] [--limit N]
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import time
from pathlib import Path

CDD = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(CDD))
import cdd_guidance.patterns  # noqa: E402,F401 - registers the patterns with the graph's overlays
import cdd_guidance.practices  # noqa: E402,F401 - registers the practices with the practice catalogue
from harness.graph.graph import Graph  # noqa: E402
from harness.graph.saved_graph import SavedGraph  # noqa: E402

PRACTICES = ["stories", "ddd", "ux", "clean_engineering", "bdd"]
CARD = re.compile(r"(?<![0-9a-f-])[0-9a-f]{12}(?![0-9a-f-])")


def git(folder: Path, *args: str) -> str:
    done = subprocess.run(["git", "-C", str(folder), *args], capture_output=True, text=True, encoding="utf-8", errors="replace")
    if done.returncode:
        raise RuntimeError(f"git {' '.join(args)} in {folder}: {done.stderr.strip()}")
    return done.stdout


class GraphHistory:
    """The graph's history: commits under ref in the source repository, each holding one file, graph.json, made with
    git's plain commands (hash-object, mktree, commit-tree, update-ref), so nothing is checked out and no branch or
    working folder is touched. A ref outside refs/heads is fetched by no clone and no plain fetch, and reaches no
    release, which is made from tags on main (the person, 2026-12-16)."""

    def __init__(self, repository: Path, ref: str, cdd_commit: str, staging: Path) -> None:
        self.repository = repository
        self.ref = ref
        self.cdd_commit = cdd_commit
        self.staging = staging

    def last(self) -> str:
        """The history's last commit; none when the history is empty."""
        done = subprocess.run(["git", "-C", str(self.repository), "rev-parse", "--verify", "--quiet", self.ref], capture_output=True, text=True)
        return done.stdout.strip()

    def last_source_commit(self) -> str:
        """The source commit the history's last commit holds the graph of; none when the history is empty."""
        last = self.last()
        found = re.search(r"^Source: ([0-9a-f]{40})$", git(self.repository, "log", "-1", "--format=%B", last), re.MULTILINE) if last else None
        return found.group(1) if found else ""

    def commit(self, graph: Graph, source: str, subject: str, message: str, changed: list[str]) -> str:
        """Commit graph, saved a record to a line, as the history's next commit; the lines it changed."""
        saved = SavedGraph.from_graph(graph).written_at(self.staging / "graph.json")
        blob = git(self.repository, "hash-object", "-w", str(saved)).strip()
        # Sent as bytes: as text on Windows the line ends in a carriage return, which mktree keeps in the file's name.
        tree = subprocess.run(["git", "-C", str(self.repository), "mktree"], input=f"100644 blob {blob}\tgraph.json\n".encode("utf-8"), capture_output=True, check=True).stdout.decode("ascii").strip()
        cards = sorted(set(CARD.findall(message)))
        body = [f"{source[:9]} {subject}", "", f"Source: {source}", f"Built by CDD: {self.cdd_commit}"]
        body += [f"Cards: {' '.join(cards)}"] if cards else []
        body += [f"Files refreshed: {len(changed)}", "Code measures: chosen as in today's .context/config.json"]
        parent = self.last()
        commit = git(self.repository, "commit-tree", tree, *(["-p", parent] if parent else []), "-m", "\n".join(body)).strip()
        git(self.repository, "update-ref", self.ref, commit, *([parent] if parent else []))
        return git(self.repository, "diff", "--shortstat", parent, commit).strip() if parent else "start"


    def packed_since(self, mark: str) -> str:
        """Pack the history's commits after mark into one pack of deltas, then delete their loose copies, so the
        history keeps each graph as its change from the last: loose, each is a whole 11 MB copy, and 1,260 of them
        filled the disk on 2026-12-16. The history's last commit, as the next mark."""
        last = self.last()
        listed = git(self.repository, "rev-list", "--objects", last, *([f"^{mark}"] if mark else []))
        pack = Path(git(self.repository, "rev-parse", "--git-common-dir").strip())
        pack = (pack if pack.is_absolute() else self.repository / pack) / "objects" / "pack" / "pack"
        subprocess.run(["git", "-C", str(self.repository), "pack-objects", "--window=10", "--depth=250", "--window-memory=512m", "-q", str(pack)], input=listed.encode("ascii"), capture_output=True, check=True)
        git(self.repository, "prune-packed")
        return last


class MeasuredAsToday:
    """A checked-out tree given today's choice of code measuring tools and limits (``code_measures`` in today's
    .context/config.json) before the graph reads it, so every commit is measured the same way, including those from
    before the project chose any tools: before 2026-11-22 the config chose none, and the graph took no code measure."""

    CONFIG = Path(".context") / "config.json"

    def __init__(self, tree: Path) -> None:
        self.tree = tree
        self.choice = json.loads((CDD / self.CONFIG).read_text(encoding="utf-8"))["code_measures"]

    def checked_out(self, commit: str) -> None:
        """Check commit out in the tree, its config given today's code measures."""
        if git(self.tree, "status", "--porcelain", "--", str(self.CONFIG)).strip():
            git(self.tree, "checkout", "-q", "--", str(self.CONFIG))
        git(self.tree, "checkout", "-q", "--detach", commit)
        config = self.tree / self.CONFIG
        held = json.loads(config.read_text(encoding="utf-8")) if config.exists() else {}
        held["code_measures"] = self.choice
        config.parent.mkdir(parents=True, exist_ok=True)
        config.write_text(json.dumps(held, indent=2), encoding="utf-8")


PACK_EVERY = 100


def main_line(source: Path, start: str) -> list[tuple[str, str, str]]:
    """The source's main line after start, oldest first: each commit, the subject and the whole message."""
    log = git(source, "log", "--first-parent", "--reverse", "--format=%H%x1f%s%x1f%B%x1e", f"{start}..main")
    return [tuple(part.strip("\n") for part in record.split("\x1f")) for record in log.split("\x1e") if record.strip()]


def changed_between(source: Path, before: str, after: str) -> list[str]:
    return [path for path in git(source, "diff", "--name-only", before, after).splitlines() if path]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", required=True)
    parser.add_argument("--ref", default="refs/graph-history/main")
    parser.add_argument("--scratch", required=True)
    parser.add_argument("--start", required=True)
    parser.add_argument("--limit", type=int, default=0)
    args = parser.parse_args()
    source, scratch = Path(args.source).resolve(), Path(args.scratch).resolve()
    built_by = git(CDD, "rev-parse", "HEAD").strip()
    if git(CDD, "status", "--porcelain", "--", "harness", "cdd_guidance", "space").strip():
        built_by += " with uncommitted changes"
    history = GraphHistory(source, args.ref, built_by, scratch.parent / "graph-history-staging")
    resumed = history.last_source_commit()
    start = resumed or git(source, "rev-parse", args.start).strip()
    if not scratch.exists():
        git(source, "worktree", "add", "--detach", str(scratch), start)
    tree = MeasuredAsToday(scratch)
    tree.checked_out(start)
    started = time.time()
    graph = Graph()
    graph.load_files(str(scratch), PRACTICES, ["."])
    if resumed:
        print(f"resumed at {start[:9]}, built again in {time.time() - started:.0f} s", flush=True)
    else:
        print(f"start {start[:9]} built in {time.time() - started:.0f} s: {history.commit(graph, start, 'the whole graph at the start', '', ['.'])}", flush=True)
    previous = start
    mark = history.last()
    for number, (commit, subject, message) in enumerate(main_line(source, start)[: args.limit or None], 1):
        took = time.time()
        tree.checked_out(commit)
        changed = changed_between(source, previous, commit)
        if changed:
            graph.refresh(changed)
        print(f"{number} {commit[:9]} {len(changed)} files, {time.time() - took:.1f} s: {history.commit(graph, commit, subject, message, changed)}", flush=True)
        previous = commit
        if number % PACK_EVERY == 0:
            mark = history.packed_since(mark)
    history.packed_since(mark)


if __name__ == "__main__":
    main()
