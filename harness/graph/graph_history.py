"""The knowledge graph's history: one commit under ``refs/graph-history/main`` for each commit of main, holding the whole
graph.json as the graph read that commit, so git keeps each commit's change to the graph as a delta (the person,
2026-12-16: "save the graph in its entirety, track every change by committing the deltas"). The cdd server keeps it up
to main itself (*GraphHistoryStart*), in a process of its own (*GraphHistoryCatchUp*, ``python -m
harness.graph.graph_history``); a card's outcome reads the deltas that name it (``GraphHistory.deltas_naming``)."""
from __future__ import annotations

import argparse
import hashlib
import importlib
import json
import os
import re
import sys
import threading
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable, Iterator

from harness.git.git import Git, RepoConnectError
from harness.graph.graph import Graph
from harness.graph.pattern_overlays import REGISTERED_PATTERNS
from harness.graph.saved_graph import SavedGraph
from harness.guidance.practice_catalogue import PRACTICE_CATALOGUE
from harness.installation.repository_toolsets import RUNNING_CHECKOUT
from harness.process.launcher import LaunchedProcess, OutsideJobLauncher
from harness.process.lock_file import LockFile
from harness.process.process import PythonInterpreter, RunningProcess

HISTORY_REF = "refs/graph-history/main"
MAIN = "main"
GRAPH_FILE = "graph.json"
# The practices every history commit is read with, those the history kept since its first commit (2026-12-16).
HISTORY_PRACTICES = ["stories", "ddd", "ux", "clean_engineering", "bdd"]
# A card's id, as a commit's message names it: twelve hex digits standing alone.
CARD = re.compile(r"(?<![0-9a-f-])[0-9a-f]{12}(?![0-9a-f-])")
SOURCE_LINE = re.compile(r"^Source: ([0-9a-f]{40})$", re.MULTILINE)
CARDS_LINE = re.compile(r"^Cards: (.+)$", re.MULTILINE)
# What a git commit id is before it exists, which update-ref takes as "the ref must not exist yet".
NO_COMMIT = "0" * 40
# The history's loose graph.json copies are packed as deltas of each other once this many were committed: loose, each
# is a whole copy of the graph, and 1,260 of them filled the disk on 2026-12-16.
PACK_EVERY = 100


class GraphDelta:
    """What one main commit changed in the knowledge graph, read from git's diff of the two saves of graph.json the graph history keeps for it and the commit before: the nodes added and removed, the nodes only renumbered (a node whose id changed only by its line, card 6e1e48157140), each node's measures changed, and the violations added and removed by rule."""

    # Where a node sits in its file, which any edit above it moves: never a measure of the node.
    PLACE = frozenset({"line", "end_line", "return_line", "named_on", "body_text", "body_fingerprint"})
    # A BDD node's id carries its line, so an edit above it changes the id: such ids are paired with the line left out.
    LINE_IN_ID = re.compile(r":\d+:")
    DECODER = json.JSONDecoder()

    def __init__(self, history_commit: str, source: str, subject: str, cards: list[str]) -> None:
        self.history_commit = history_commit
        self.source = source
        self.subject = subject
        self.cards = cards
        # When the source commit was made on main, which a card's outcome counts its window of rework from.
        self.source_at: datetime | None = None
        self.nodes_added: list[str] = []
        self.nodes_removed: list[str] = []
        self.renumbered = 0
        self.measures_changed: dict[str, dict[str, float]] = {}
        self.violations_added: dict[str, int] = {}
        self.violations_removed: dict[str, int] = {}

    @classmethod
    def read_from(cls, history_commit: str, message: str, diff: list[str]) -> "GraphDelta":
        """The delta of the history commit history_commit, whose message is message and whose diff of graph.json, with
        no lines of context, is diff."""
        source, cards = SOURCE_LINE.search(message), CARDS_LINE.search(message)
        subject = message.splitlines()[0].partition(" ")[2] if message.strip() else ""
        delta = cls(history_commit, source.group(1) if source else "", subject, cards.group(1).split() if cards else [])
        delta._read(diff)
        return delta

    def _read(self, diff: list[str]) -> None:
        removed: dict[str, dict] = {}
        added: dict[str, dict] = {}
        violations: dict[str, Counter] = {"+": Counter(), "-": Counter()}
        for sign, record in self._records(diff):
            if {"rule", "node_id", "message"} <= set(record):
                violations[sign][record["rule"]] += 1
            elif "node_id" in record:
                (added if sign == "+" else removed)[record["node_id"]] = record
        self._nodes_compared(removed, added)
        self.violations_added = dict(violations["+"] - violations["-"])
        self.violations_removed = dict(violations["-"] - violations["+"])

    def _records(self, diff: list[str]) -> Iterator[tuple[str, dict]]:
        """Each record a changed line of graph.json holds, with the sign of its change: a node, an edge or a violation,
        read as the first value on the line, since the last record of a list shares its line with the list's end."""
        for line in diff:
            if not line or line[0] not in "+-" or line.startswith(("+++", "---")):
                continue
            try:
                value, _end = self.DECODER.raw_decode(line[1:].lstrip(","))
            except json.JSONDecodeError:
                continue
            if isinstance(value, dict):
                yield line[0], value

    def _nodes_compared(self, removed: dict[str, dict], added: dict[str, dict]) -> None:
        same = self._same_node
        self.renumbered = len((set(map(same, removed)) & set(map(same, added))) - (set(removed) & set(added)))
        before = {same(node_id): record for node_id, record in removed.items()}
        after = {same(node_id): record for node_id, record in added.items()}
        self.nodes_added = sorted(set(after) - set(before))
        self.nodes_removed = sorted(set(before) - set(after))
        for node_id in set(before) | set(after):
            old, new = self._measures(before.get(node_id, {})), self._measures(after.get(node_id, {}))
            changed = {name: new.get(name, 0) - old.get(name, 0) for name in set(old) | set(new) if new.get(name, 0) != old.get(name, 0)}
            if changed:
                self.measures_changed[node_id] = changed

    def _same_node(self, node_id: str) -> str:
        return self.LINE_IN_ID.sub(":#:", node_id)

    def _measures(self, node: dict) -> dict[str, float]:
        """The figures among a node's facts, its place in its file left out."""
        return {name: value for name, value in (node.get("facts") or {}).items()
                if name not in self.PLACE and isinstance(value, (int, float)) and not isinstance(value, bool)}

    def to_json(self) -> dict:
        return {"history": self.history_commit, "source": self.source, "source_at": self.source_at.isoformat() if self.source_at else "",
                "subject": self.subject, "cards": self.cards,
                "nodes_added": self.nodes_added, "nodes_removed": self.nodes_removed, "renumbered": self.renumbered,
                "measures_changed": self.measures_changed, "violations_added": self.violations_added,
                "violations_removed": self.violations_removed}


class GraphHistory:
    """The knowledge graph's history of one repository: one commit under refs/graph-history/main for each commit of main, holding the whole graph.json saved at that commit, its message naming the source commit and the cards the source commit's message names, so git keeps each commit's change to the graph as a delta. Made with git's plain commands (hash-object, write-tree, commit-tree, update-ref), so nothing is checked out and no branch is touched; a ref outside refs/heads is fetched by no clone and reaches no release."""

    def __init__(self, repository: Path | str, ref: str = HISTORY_REF, main: str = MAIN) -> None:
        self.repository = Path(repository)
        self.ref = ref
        self.main = main
        self._git = Git(self.repository)

    @property
    def last(self) -> str:
        """The history's last commit; empty while the repository keeps no history."""
        return self._commit_of(self.ref)

    @property
    def last_source(self) -> str:
        """The commit of main the history's last commit holds the graph of; empty while it keeps none."""
        last = self.last
        found = SOURCE_LINE.search(self._git.run("log", "-1", "--format=%B", last)) if last else None
        return found.group(1) if found else ""

    @property
    def is_kept(self) -> bool:
        """Whether the repository keeps a graph history: once its ref exists, which the first catch-up makes."""
        return bool(self.last)

    def behind(self) -> list[str]:
        """The commits of main's first-parent line after the one the history holds last, oldest first; main's last
        commit alone while the history is empty, and none when the repository has no main."""
        if not self._commit_of(self.main):
            return []
        since = self.last_source
        if not since:
            return [self._commit_of(self.main)]
        return self._git.run("rev-list", "--first-parent", "--reverse", f"{since}..{self.main}").split()

    def committed(self, graph: Graph, source: str, built_by: str) -> str:
        """Commit graph, saved a record to a line, as the history's next commit, the graph of source, the commit of
        main, built by built_by, such as the CDD commit whose code read it; answer the history commit. Refused with
        *GraphHistoryMoved* when another process committed to the history meanwhile."""
        staging = Path(self._git.run("rev-parse", "--absolute-git-dir")) / "graph-history"
        staging.mkdir(parents=True, exist_ok=True)
        saved = SavedGraph.from_graph(graph).written_at(staging / GRAPH_FILE)
        blob = self._git.run("hash-object", "-w", str(saved))
        index = staging / "index"
        index.unlink(missing_ok=True)
        tree_env = {"GIT_INDEX_FILE": str(index)}
        self._git.run("update-index", "--add", "--cacheinfo", f"100644,{blob},{GRAPH_FILE}", env=tree_env)
        tree = self._git.run("write-tree", env=tree_env)
        parent = self.last
        commit = self._git.run("commit-tree", tree, *(["-p", parent] if parent else []), "-m", self._message(source, built_by))
        try:
            self._git.run("update-ref", self.ref, commit, parent or NO_COMMIT)
        except RepoConnectError as moved:
            raise GraphHistoryMoved(self.ref, parent) from moved
        return commit

    def _message(self, source: str, built_by: str) -> str:
        message = self._git.run("log", "-1", "--format=%B", source)
        subject = message.splitlines()[0] if message else ""
        cards = sorted(set(CARD.findall(message)))
        lines = [f"{source[:9]} {subject}", "", f"Source: {source}", f"Built by CDD: {built_by}"]
        return "\n".join(lines + ([f"Cards: {' '.join(cards)}"] if cards else []))

    def deltas_since(self, source: str) -> list[GraphDelta]:
        """What each history commit after the one holding source's graph changed, oldest first; every commit's, the
        first included, when source is empty."""
        since = self._holding(source) if source else ""
        return self._deltas(f"{since}..{self.ref}" if since else self.ref)

    def deltas_naming(self, card: str) -> list[GraphDelta]:
        """What each history commit whose source commit names card changed, oldest first."""
        return self._deltas(self.ref, "--extended-regexp", f"--grep=^Cards: .*{re.escape(card)}")

    def _holding(self, source: str) -> str:
        found = self._git.run("log", "-1", "--format=%H", "--fixed-strings", f"--grep=Source: {source}", self.ref)
        if not found:
            raise SourceNotInHistory(self.ref, source)
        return found

    def _deltas(self, span: str, *chosen: str) -> list[GraphDelta]:
        """The deltas of the history commits of span, read from one git process: git keeps the saves as chains of
        deltas, and one process reuses each save it rebuilt for the next, where a call per commit rebuilds each from
        the start (about 13 s a commit at the old end of a long history, against under 1 s)."""
        if not self.last:
            return []
        out = self._git.run("log", "--reverse", "-p", "--unified=0", "--format=\x01%H%n%B\x02", *chosen, span, "--", GRAPH_FILE, timeout=600)
        deltas = []
        for entry in out.split("\x01")[1:]:
            head, _, diff = entry.partition("\x02")
            commit, _, message = head.partition("\n")
            deltas.append(GraphDelta.read_from(commit, message, diff.splitlines()))
        made = self._made_on_main()
        for delta in deltas:
            delta.source_at = made.get(delta.source)
        return deltas

    def _made_on_main(self) -> dict[str, datetime]:
        """When each commit of main was made, from one git call: a history names thousands of source commits."""
        listed = self._git.run("log", "--format=%H %cI", self.main, timeout=120) if self._commit_of(self.main) else ""
        return {commit: datetime.fromisoformat(when) for commit, when in (line.split(" ", 1) for line in listed.splitlines())}

    def written_within(self, seconds: float) -> bool:
        """Whether the history's last commit was made in the last seconds, as while another process catches it up."""
        last = self.last
        if not last:
            return False
        committed = datetime.fromtimestamp(int(self._git.run("log", "-1", "--format=%ct", last)), timezone.utc)
        return (datetime.now(timezone.utc) - committed).total_seconds() < seconds

    def packed(self) -> None:
        """Pack the history's loose commits and graph.json copies as deltas of each other, which git would otherwise
        keep whole until its next collection."""
        self._git.run("repack", "-d", "-q", "--window=10", "--depth=250", timeout=1800)

    def _commit_of(self, name: str) -> str:
        """The commit name names; empty when it names none, or the folder is no git repository."""
        try:
            return self._git.run("rev-parse", "--verify", "--quiet", f"{name}^{{commit}}")
        except RepoConnectError:
            return ""


class GraphHistoryMoved(RuntimeError):
    """Another process committed to the graph history while this one built its next commit."""

    def __init__(self, ref: str, expected: str) -> None:
        super().__init__(f"{ref} moved past {expected or 'nothing'} while its next commit was built: another process writes the graph history.")
        self.ref = ref
        self.expected = expected


class SourceNotInHistory(LookupError):
    """A commit of main the graph history holds no graph of."""

    def __init__(self, ref: str, source: str) -> None:
        super().__init__(f"{ref} holds no graph of commit {source}.")
        self.ref = ref
        self.source = source


class GraphHistoryCatchUp:
    """Brings a graph history up to main, in a process of its own: the graph is read whole once, in a worktree of the repository kept for it, at the commit the history holds last, then each later commit of main's first-parent line is checked out there, the files it changed are refreshed and the graph is committed to the history; it then waits for main to move again until main has been still a while."""

    CONFIG = Path(".context") / "config.json"

    def __init__(self, history: GraphHistory, tree: Path | str, practices: list[str] | None = None,
                 say: Callable[[str], None] = print, wait: Callable[[float], None] = time.sleep) -> None:
        self.history = history
        self.tree = Path(tree)
        self.practices = practices or HISTORY_PRACTICES
        self._say = say
        self._wait = wait
        self._graph: Graph | None = None
        self._at = ""
        self._built_by = Git(RUNNING_CHECKOUT).run("rev-parse", "HEAD") if (RUNNING_CHECKOUT / ".git").exists() else ""
        self._measures = self._code_measures_of_main()

    def caught_up(self) -> int:
        """Commit to the history the graph of each commit of main it does not hold yet; how many it committed."""
        behind = self.history.behind()
        if not behind:
            return 0
        if self._graph is None:
            self._read_whole(self.history.last_source or behind[0])
            if not self.history.last_source:
                self.history.committed(self._graph, self._at, self._built_by)
                behind = behind[1:]
        for number, commit in enumerate(behind, 1):
            self._commit_read(commit)
            if number % PACK_EVERY == 0:
                self.history.packed()
        self.history.packed()
        return len(behind)

    def kept_up(self, idle_seconds: float, poll_seconds: float) -> int:
        """Catch the history up, then again each time main moves, until main has been still for idle_seconds, looking
        every poll_seconds; how many commits it committed. The graph read once serves every catch-up meanwhile."""
        committed = self.caught_up()
        still_since = time.monotonic()
        while time.monotonic() - still_since < idle_seconds:
            self._wait(poll_seconds)
            more = self.caught_up()
            if more:
                committed += more
                still_since = time.monotonic()
        return committed

    def _read_whole(self, commit: str) -> None:
        """Check commit out in the tree and read its graph whole."""
        started = time.monotonic()
        self._checked_out(commit)
        self._graph = Graph()
        self._graph.load_files(str(self.tree), self.practices, ["."])
        self._at = commit
        self._say(f"{commit[:9]} read whole in {time.monotonic() - started:.0f} s")

    def _commit_read(self, commit: str) -> None:
        started = time.monotonic()
        changed = Git(self.history.repository).listed("diff", "--name-only", self._at, commit)
        self._checked_out(commit)
        if changed:
            self._graph.refresh(changed)
        self.history.committed(self._graph, commit, self._built_by)
        self._at = commit
        self._say(f"{commit[:9]} {len(changed)} files, {time.monotonic() - started:.1f} s")

    def _checked_out(self, commit: str) -> None:
        """Check commit out in the tree, made the first time, its config given the code measures main chooses now, so
        every commit is measured the same way, those from before the project chose any included."""
        if not (self.tree / ".git").exists():
            self.tree.parent.mkdir(parents=True, exist_ok=True)
            Git(self.history.repository).run("worktree", "add", "--detach", "-f", str(self.tree), commit, timeout=1800)
        Git(self.tree).run("checkout", "-q", "-f", "--detach", commit, timeout=1800)
        if self._measures is None:
            return
        config = self.tree / self.CONFIG
        held = json.loads(config.read_text(encoding="utf-8")) if config.exists() else {}
        held["code_measures"] = self._measures
        config.parent.mkdir(parents=True, exist_ok=True)
        config.write_text(json.dumps(held, indent=2), encoding="utf-8")

    def _code_measures_of_main(self) -> dict | None:
        git = Git(self.history.repository)
        shown = f"{self.history.main}:{self.CONFIG.as_posix()}"
        if not git.succeeds("cat-file", "-e", shown):
            return None
        return json.loads(git.run("show", shown)).get("code_measures")


class GraphHistoryStart:
    """What the cdd server does to keep a repository's graph history up to main: whenever it is asked, at most once a minute, it looks whether main has moved past the history, and starts a GraphHistoryCatchUp in a process of its own when it has, none is running, and no other process wrote the history in the last few minutes. A repository keeps a graph history only once its history ref exists, so no project the server serves is read whole unasked."""

    SECONDS_BETWEEN_LOOKS = 60
    # How recently another process, such as the research script that wrote the history before, committed to the history
    # for this one to leave it to that process.
    QUIET_SECONDS = 10 * 60

    def __init__(self, repository: Path | str, home: Path | str, launcher: OutsideJobLauncher | None = None,
                 quiet_seconds: float = QUIET_SECONDS) -> None:
        self.history = GraphHistory(repository)
        self.home = Path(home)
        self._launcher = launcher
        self._quiet_seconds = quiet_seconds
        self._looked_at: float | None = None
        self._starting: threading.Thread | None = None
        self._starting_lock = threading.Lock()

    @property
    def folder(self) -> Path:
        """The folder of the repository's catch-up under the cdd home, holding its worktree, its pid file and its log:
        named by the repository and a short hash of its git folder, the same from any of its worktrees."""
        common = Path(Git(self.history.repository).run("rev-parse", "--path-format=absolute", "--git-common-dir")).resolve()
        return self.home / "graph-history" / f"{common.parent.name}-{hashlib.sha1(str(common).lower().encode('utf-8')).hexdigest()[:8]}"

    def started_when_behind(self) -> RunningProcess | None:
        """Start the history's catch-up in a process of its own when main moved past the history; the process
        started, none when nothing is started."""
        now = time.monotonic()
        if self._looked_at is not None and now - self._looked_at < self.SECONDS_BETWEEN_LOOKS:
            return None
        self._looked_at = now
        if not self.history.is_kept:
            return None
        launched = LaunchedProcess("graph history catch-up", self.folder / "catch-up.pid", self._launcher)
        if launched.running is not None or self.history.written_within(self._quiet_seconds) or not self.history.behind():
            return None
        return self._started(launched)

    def _started(self, launched: LaunchedProcess) -> RunningProcess:
        self.folder.mkdir(parents=True, exist_ok=True)
        registering = sorted({registered.__module__ for registered in (*PRACTICE_CATALOGUE.practice_classes, *PRACTICE_CATALOGUE.supplement_classes, *REGISTERED_PATTERNS.classes)})
        command = [PythonInterpreter().windowless, "-m", "harness.graph.graph_history", "--repository", str(self.history.repository),
                   "--tree", str(self.folder / "tree"), "--registering", *registering]
        env = {**os.environ, "PYTHONPATH": str(RUNNING_CHECKOUT), "PYTHONIOENCODING": "utf-8"}
        return launched.start(command, self.folder, env, self.folder / "catch-up.log")

    def start_when_behind_in_background(self) -> None:
        """Do started_when_behind on a thread of its own, so the caller, such as the server health report read after
        every call, answers at once; nothing while an earlier start still runs."""
        with self._starting_lock:
            if self._starting is not None and self._starting.is_alive():
                return
            self._starting = threading.Thread(target=self.started_when_behind, name="graph history start", daemon=True)
            self._starting.start()

    def wait_for_start(self, seconds: float) -> None:
        """Wait up to seconds for the start start_when_behind_in_background began to end."""
        starting = self._starting
        if starting is not None:
            starting.join(seconds)


class GraphHistoryStarts:
    """The one *GraphHistoryStart* of each repository in this process, so the minute between its looks holds across
    the health reports, each of which a call makes anew."""

    def __init__(self) -> None:
        self._held: dict[tuple[Path, Path], GraphHistoryStart] = {}
        self._lock = threading.Lock()

    def of(self, repository: Path | str, home: Path | str) -> GraphHistoryStart:
        key = (Path(repository).resolve(), Path(home).resolve())
        with self._lock:
            if key not in self._held:
                self._held[key] = GraphHistoryStart(*key)
            return self._held[key]


GRAPH_HISTORY_STARTS = GraphHistoryStarts()


def main(arguments: list[str] | None = None) -> int:
    """Keep the graph history of a repository up to main: the process GraphHistoryStart starts, or one a person runs to
    start a repository's history."""
    parser = argparse.ArgumentParser(prog="python -m harness.graph.graph_history")
    parser.add_argument("--repository", required=True)
    parser.add_argument("--tree", required=True)
    parser.add_argument("--registering", nargs="*", default=[])
    parser.add_argument("--idle-seconds", type=float, default=30 * 60)
    parser.add_argument("--poll-seconds", type=float, default=30)
    parsed = parser.parse_args(arguments)
    for module in parsed.registering:
        importlib.import_module(module)
    claim = LockFile(Path(parsed.tree).parent / "catch-up.lock", 0)
    if not claim.try_claim():
        print(f"another process keeps this graph history up to main: {claim.holder}", flush=True)
        return 0
    catch_up = GraphHistoryCatchUp(GraphHistory(parsed.repository), parsed.tree, say=lambda line: print(line, flush=True))
    committed = catch_up.kept_up(parsed.idle_seconds, parsed.poll_seconds)
    print(f"{committed} commits of main kept in the graph history; main still for {parsed.idle_seconds:.0f} s", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
