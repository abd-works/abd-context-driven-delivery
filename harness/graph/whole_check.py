"""WholeCheck. The checks of a graph opened by names, which read in a graph of their own, opened by names as well: a
graph opened by names (``GraphReads.open_names``) holds the name of everything with most files unread and no rule run,
so it answers no violation wherever nothing looked for one."""

from __future__ import annotations

import os
import re
import shutil
from pathlib import Path
from typing import TYPE_CHECKING, Callable, NamedTuple

from harness.agent_tools.thread_waits import WaitedTurn
from harness.guidance.practice_catalogue import PRACTICE_CATALOGUE
from harness.graph.files_since_check import FileNow, FilesSinceCheck
from harness.graph.graph_manifest import content_hash
from harness.graph.graph_sources import GraphSources
from harness.graph.kept_findings import FINDINGS_FILE_NAME, FileFindings, KeptFindings
from harness.graph.practice_rule import SCOPE_ALL
from harness.graph.rules_code import RULES_OF_PRACTICES
from harness.graph.rules_not_run import RulesNotRun
from harness.graph.saved_graph import SavedFiles, SavedGraph
from harness.graph.uses_around import FileUses, UsesAround
from harness.process.whole_path import whole_path

if TYPE_CHECKING:
    from harness.graph.graph import Graph, Node
    from harness.graph.graph_manifest import FileKey
    from harness.graph.graph_rules_collection import GraphRule
    from harness.graph.violation import Violation
    from harness.guidance.guidance import PracticeGuidance

# The folder, in the one a graph opened by names is kept in, that keeps the graph of its whole checks: apart, since each
# graph trims the change log beside the file it saves.
WHOLE_CHECK_FOLDER = "whole-check"


class FileJudged(NamedTuple):
    """What a check said of one file by the rules of one practice: the file's content then, whether the practice read any
    node from it, or wrote one's place in it as a module's card, without which no rule ran on it, whether a rule is
    broken in a node read from it, and what else that stands on (*FileUses*)."""

    content_hash: str
    has_nodes: bool
    is_broken: bool
    uses: FileUses = FileUses()


class FoundByCheck(NamedTuple):
    """What a node of the graph opened by names was told a check found on it stands on, for the rules that look at more
    than its own file: the files already changed when the check that named its file judged them, which it read or left
    out knowingly, the rules over the whole practice that check left to run again, the folder it stands for, as a module
    does, and whether the check is older than the one the changed files are compared with."""

    seen: frozenset[FileNow] = frozenset()
    left_to_run: frozenset[str] = frozenset()
    folder: str = ""
    is_older: bool = False


def files_left_said(left: int) -> str:
    """What a check of named files says of the files a practice reads that its graph has not read, which the rules that
    compare files did not see; nothing for none."""
    if not left:
        return ""
    files = "1 file was" if left == 1 else f"{left} files were"
    return f"{files} not read, so the rules that compare files did not see them."


class BrokenInFile(NamedTuple):
    """Each rule, of every practice and across files, a graph with every rule run finds broken in one file, with how many
    files changed since it was last read whole were left out."""

    violations: list[Violation]
    files_left: int

    @classmethod
    def in_graph(cls, graph: Graph, file: Path, files_left: int = 0) -> BrokenInFile:
        practices = [practice.reading.in_graph for practice in graph.practices.opened.values()]
        nodes = [node for in_graph in practices for named in in_graph.loading.from_root([file]) for node in in_graph.naming_lines_of(named)]
        return cls([violation for node in nodes for violation in node.violations], files_left)


class WholeCheck:
    """The checks of a graph opened by names. "Names read" and "rules run" are two facts:
    ``GraphReads.holds_whole_read`` tells the first, so a tool finds any node by its path, and only this class the second,
    so a caller that finds no violation may say there is none. Its checks read in a graph of their own, with its own
    practices, opened by names as the one beside it, so every edit and view goes on in the graph opened by names while a
    check reads. A check reads only the files under its paths whose findings no longer stand, then what they use and what
    uses them (``GraphReads.checked_at``), never every file: a file whose findings stand is reported from what was kept
    (*KeptFindings*), so a check of the repository is a check of the files changed since the last. A read of every file
    took this repository four minutes (card 23b4b00b0916)."""

    def __init__(self, names: Graph) -> None:
        self._names = names
        self._graph: Graph | None = None
        # What each check that named files said of each of them, by practice, until the file changes (*FileJudged*).
        self._judged: dict[tuple[str, Path], FileJudged] = {}
        # The nodes of the graph opened by names, by id, that hold what a check found, not what their own rules did.
        self._told: dict[str, FoundByCheck] = {}
        # What changed since the last check, as the last look at the working copy found it.
        self._since = FilesSinceCheck(names)
        # The whole graph as its findings were last told (``_state_of``).
        self._told_as: object = None
        # One whole check reads at a time, its wait counted as waiting; the next finds what the one before read.
        self._reading = WaitedTurn()
        # What the checks of an earlier server found, for the files no check of this one judged, with the overlays it was
        # read for (*KeptFindings*).
        self._kept: tuple[list[str], KeptFindings] | None = None
        # What the rules of each practice were made by at the last check, with the project's choices (``_rules_made_by``).
        self._made_by: dict[str, str] | None = None

    @property
    def graph(self) -> Graph | None:
        """The graph the checks read, opened by names as the one beside it; none before the first check."""
        return self._graph

    def starts_from_findings_of(self, kept_in: Path) -> None:
        """Have the first check start from what the checks of the graph kept in kept_in found, as a new ticket worktree
        starts from the main clone's main session (CDR 0007), when this one keeps none yet: a file whose findings there
        stand here is reported from them unread, so the first check reads only the files that differ."""
        found, own = kept_in / WHOLE_CHECK_FOLDER / FINDINGS_FILE_NAME, self._folder / FINDINGS_FILE_NAME
        if own.exists() or not found.is_file() or whole_path(found) == whole_path(own):
            return
        own.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(found, own)
        self._kept = None

    def checked_at(self, paths: list[str], practices: list[str] | None, checked: Path) -> int:
        """Check the files and folders at paths by the rules of practices, or of every practice, and write their nodes at
        checked, as ``GraphReads.checked_at`` says; how many files changed since the check before are left out.
        What it found is kept for the filter for broken rules, which then says what the report says, whatever the files read
        for the next check leave for the rules to run again."""
        with self._reading:
            return self._checked(paths, practices, checked)

    def broken_in(self, file: Path) -> BrokenInFile:
        """What the rules find broken in file as it reads now, for a view of it, with the changed files that bear on it read
        first and the others left out, as a check that names it does (``checked_at``)."""
        path = Path(os.path.relpath(file, self._names.folder)).as_posix()
        with self._reading:
            left = self._checked([path], None, None)
            with self._graph.reads.taken():
                return BrokenInFile.in_graph(self._graph, file, left)

    def _checked(self, paths: list[str], practices: list[str] | None, checked: Path | None) -> int:
        """Run the rules of practices on what is at paths, as ``GraphReads.checked_at`` does, reading only the files
        whose findings no longer stand, and keep what they found. A file whose findings stand, as one an earlier server
        checked and nobody changed since, is not read: what it found is written at checked beside what was read."""
        self._graph = graph = self._graph or self._opened()
        self._held_to_rules_made_now()
        keys = [key for key in graph.practices.held if practices is None or key in practices]
        under = self._files_under(paths, keys)
        named = [file for file, reading in under.items() if not self._found_stands(reading, file)]
        standing = [file for file in under if file not in named]
        left = graph.reads.checked_at([*named, *self._changed_around(standing, keys)], paths, practices, checked=checked)
        with graph.reads.taken():
            files = graph.reads.files_at(paths)
            checked_keys = [key for key in graph.practices.opened if key in keys]
            named = {whole_path(Path(self._names.folder) / path) for path in paths}
            uses = UsesAround(graph, files).of_each()
            for key in checked_keys:
                self._judged.update({(key, file): judged for file, judged in self._judged_now(key, files, named, uses).items()})
                self._found_earlier().drop(key, [graph.manifest.file_key.name_of(file) for file in files])
            self._keep_checked(graph, checked_keys, files, named, uses)
            if checked is not None:
                self._write_kept(checked, [file for file in under if not graph.reads.has_read(file)], checked_keys)
        return left

    def _held_to_rules_made_now(self) -> None:
        """Let go of what the checks found, this server's and an earlier one's, once the rules are made otherwise than at
        the last check, such as by a limit the project's configuration changed: a file no one changed since then is no
        longer judged as it was, so the check reads it again rather than report what the old rules found."""
        made_by = self._rules_made_by()
        if self._made_by is not None and made_by != self._made_by:
            self._judged, self._kept = {}, None
        self._made_by = made_by

    def _changed_around(self, standing: list[Path], practices: list[str]) -> list[Path]:
        """Each of standing, files whose findings stand on their own text, that a file the rules of practices read and
        that changed, came or went since the last check bears on, with each such file still there: one the check found
        it linked with, or one that names what it declares (*FileUses*, kept with what was found). Read with the files a
        check names, so a finding that stands on its own file but no longer on the file beside it is found again, as an
        operation whose only caller no longer calls it, or that a new file calls (review of card 23b4b00b0916)."""
        names = self._names
        if not standing or names.manifest is None or (self._found_earlier().files is None and not self._judged):
            return []
        self._look()
        held, folder = names.practices.held, Path(names.folder)
        changed = {name for key in practices for name, _now in self._since.of(held[key])}
        if not changed:
            return []
        texts = _ChangedTexts(folder, changed)
        found: set[Path] = set()
        for file in standing:
            uses = self._uses_of(practices, file)
            bearing = (uses.linked & changed) | texts.naming(uses.declares)
            if bearing:
                found |= {file, *(whole_path(folder / name) for name in bearing if (folder / name).is_file())}
        return sorted(found)

    def _uses_of(self, practices: list[str], file: Path) -> FileUses:
        """What file's findings stand on beside it, as the check that judged it last found, of any of practices."""
        name = self._names.manifest.file_key.name_of(file)
        for key in practices:
            judged = self._judged.get((key, file))
            if judged is not None:
                return judged.uses
            kept = self._found_earlier().of(key, name)
            if kept is not None:
                return kept.uses
        return FileUses()

    def _files_under(self, paths: list[str], practices: list[str]) -> dict[Path, list[str]]:
        """Each file at paths, a file or a folder from the graph's folder, that a practice the graph holds reads, with
        the keys of those of practices that read it, or of every practice reading it when none of practices does: the
        rules of one practice judge nodes another reads, as DDD's tactics judge the classes Clean Engineering reads
        from code, so a check by DDD's rules alone of a code file read nothing and found nothing (validate_spec)."""
        names = self._names
        held, is_read_by = names.practices.held, names.reads.files_not_read.is_read_by
        tops = [whole_path(Path(names.folder) / path) for path in paths]
        found = {}
        for file in map(whole_path, GraphSources(names).files_of(list(held))):
            if not any(file == top or top in file.parents for top in tops):
                continue
            every = [key for key in held if is_read_by(held[key], file)]
            reading = [key for key in every if key in practices] or every
            if reading:
                found[file] = reading
        return found

    def _found_stands(self, practices: list[str], file: Path) -> bool:
        """Whether what this check, or an earlier server's, found the rules of each of practices say of file stands, so
        reading it again would find the same."""
        earlier, name = self._found_earlier(), self._names.manifest.file_key.name_of(file)
        return all(self._stands(key, file) or ((kept := earlier.of(key, name)) is not None and kept.stands(file)) for key in practices)

    def _write_kept(self, checked: Path, files: list[Path], practices: list[str]) -> None:
        """Add to the nodes written at checked the violations an earlier server's check found in files, which stand and
        this check did not read."""
        earlier, key = self._found_earlier(), self._names.manifest.file_key
        kept = {practice: [violation for file in files if (found := earlier.of(practice, key.name_of(file))) is not None and found.stands(file) for violations in found.by_node.values() for violation in violations] for practice in practices}
        if any(kept.values()):
            SavedGraph.from_file(checked).with_violations(kept).written_at(checked)

    def _keep_checked(self, graph: Graph, practices: list[str], files: list[Path], named: set[Path], uses: dict[Path, FileUses]) -> None:
        """Add what the rules of practices found in files, which a check just covered, to what is kept for the next server,
        so a server killed before it stops keeps it (``KeptFindings.add``). A file the practice read no node from is said
        to be without nodes only when the check named it, not a folder above it (``_judged_now``)."""
        if graph.manifest is None or graph.overlays != self._names.overlays:
            return
        key, found = graph.manifest.file_key, {}
        for practice in practices:
            in_graph, live = graph.practices.named(practice).reading.in_graph, _LiveFindings(graph, practice, self._stands)
            found[practice] = {}
            for file in files:
                named = in_graph.loading.from_root([file])
                nodes = [node for each in named for node in in_graph.naming_lines_of(each) if node.source_file in named]
                state = key.state_of(key.name_of(file))
                if state is not None and live.has_judged(file, nodes):
                    found[practice][key.name_of(file)] = FileFindings.of(state, nodes, has_nodes=bool(nodes) or whole_path(file) not in named, uses=uses.get(file, FileUses()))
        self._found_earlier().add(found, graph.manifest.file_key)

    def _judged_now(self, practice: str, files: list[Path], named: set[Path], uses: dict[Path, FileUses]) -> dict[Path, FileJudged]:
        """What the rules of practice found in each of files, as the whole holds them. A file it read no node from is said
        to have none only when the check named it: one under a folder the check named, such as a story test whose steps
        stand in its scenarios file, is not one any check need name."""
        in_graph, key = self._graph.practices.named(practice).reading.in_graph, self._graph.manifest.file_key
        judged = {}
        for file in files:
            read = in_graph.loading.from_root([file])
            nodes = [node for each in read for node in in_graph.naming_lines_of(each)]
            judged[file] = FileJudged(key.state_of(key.name_of(file)).content_hash, bool(nodes) or whole_path(file) not in named, any(node.violations for node in nodes if node.source_file in read), uses.get(file, FileUses()))
        return judged

    def tell_names(self, paths: list[str] | None = None) -> None:
        """Give each node the graph opened by names read what a check found on it, where both read its file with the same
        content, or a folder it stands for, as a module's: its broken rules are shown, and its other rules pass. This
        check's findings come first, then those an earlier server's kept (*KeptFindings*). A node under paths, what a
        validate just checked, takes it whatever it held; any other takes it when its own rules have not run, or it held
        what a check before found. One whose rules are to run again is not checked. A rule that looks at the whole working
        copy stands on files beside the node's (``is_behind``)."""
        names = self._names
        if names.manifest is None:
            return
        read = names.manifest.file_key
        named = SavedFiles(paths or [])
        self._told_as = self._state_of(self._graph)
        if paths is not None:
            self._look()
        for key, practice in names.practices.opened.items():
            root = practice.reading.in_graph.source_root_path or names.folder
            live, earlier = self._live_findings(key), _EarlierFindings(self._found_earlier(), key, read)
            for node in practice.reading.in_graph.nodes():
                if node.source is None or not node.source.file:
                    continue
                covered = paths is not None and named.reads(node)
                if node.rules_have_run and not covered and node.node_id not in self._told:
                    continue
                file = Path(root, node.source.file)
                is_held = live is not None and live.holds(node, file, read)
                found = live.of(node, file, covered) if is_held else None
                folder = node.source.file.rstrip("/") if read.state_of(read.name_of(file)) is None and file.is_dir() else ""
                if found is not None:
                    self._tell(node, found, FoundByCheck(self._since.of(practice) if covered else frozenset(), frozenset() if covered else live.checks_left, folder))
                elif (found := earlier.of(node, file)) is not None:
                    self._tell(node, found, FoundByCheck(folder=folder, is_older=live is not None))
                elif is_held and node.node_id in self._told:
                    self._untell(node)

    def _tell(self, node: Node, found: list[Violation], by: FoundByCheck) -> None:
        node.rules_found(found)
        self._told[node.node_id] = by

    def _untell(self, node: Node) -> None:
        node.rules_wait()
        self._told.pop(node.node_id, None)

    def file_written(self, path: Path) -> None:
        """The graph opened by names wrote the file at path for an edit made on its nodes: what any check found on a node
        in it was found in another text, so no rule there is checked until one runs on it again, as after a change by
        hand, whose read makes the nodes anew."""
        if not self._names.reads.opened_by_names:
            return
        for practice in self._names.practices.opened.values():
            in_graph = practice.reading.in_graph
            for file in in_graph.loading.from_root([path]):
                for node in in_graph.naming_lines_of(file):
                    if node.source_file == file and node.rules_have_run:
                        self._untell(node)

    def look_again(self) -> None:
        """Before a view shows what rules found: find the files changed since the last check, and tell each node again when
        the whole graph read files or ran rules since it was told, as it does after a call it answered."""
        names = self._names
        if not names.reads.opened_by_names or names.manifest is None:
            return
        self._look()
        if self._graph is not None and self._told_as != self._state_of(self._graph):
            with names.reads.taken():
                self.tell_names()

    def _look(self) -> None:
        """Find the files changed since the last check: as the graph of this server's checks read them once one judged a
        file, else as the checks of an earlier server kept them, the graph of the checks then holding only names."""
        whole = self._graph
        self._since.look(whole.manifest.file_key if whole is not None and whole.manifest is not None and self._judged else self._found_earlier().files)

    def files_changed_since(self, practice: PracticeGuidance) -> list[str]:
        """The files a rule of practice that looks at the whole working copy reads, by their paths from the graph's folder,
        that changed, came or went since the last check, as the last look found them."""
        return sorted(name for name, _now in self._since.of(practice))

    def is_behind(self, rule: GraphRule) -> bool:
        """Whether what rule found on its node, or that it found nothing, may no longer be so, while its node's own file
        stands: the rule looks at the whole working copy, or its node stands for a folder, and a file it reads changed
        since the check, the check left it to run again, or it ran on a graph that has read only some files."""
        told = self._told.get(rule.node.node_id)
        if told is None:
            return rule.scope == SCOPE_ALL
        if rule.slug in told.left_to_run:
            return True
        changed = self._since.of(rule.node.practice) - told.seen
        if rule.scope != SCOPE_ALL and not told.folder:
            return bool(changed) and not self._linked_files(rule.node).isdisjoint(name for name, _now in changed)
        if rule.scope == SCOPE_ALL:
            return told.is_older or bool(changed)
        return any(name.startswith(f"{told.folder}/") for name, _now in changed)

    def _linked_files(self, node: Node) -> set[str]:
        """The files, by their paths from the graph's folder, of each node an edge other than one that places a node
        under another links node with, either way, but node's own: what a rule of node may read beside its own file,
        as an interaction reads the steps it pairs."""
        names = self._names
        if names.manifest is None:
            return set()
        key, own = names.manifest.file_key, node.source_file
        indexes = [practice.reading.in_graph.edge_index for practice in names.practices.opened.values()]
        edges = [*node.practice.reading.in_graph.edge_index.leaving(node), *(edge for index in indexes for edge in index.reaching(node))]
        linked = (edge.child if edge.parent is node else edge.parent for edge in edges if edge.display != "direct")
        return {key.name_of(Path(each.practice.reading.in_graph.source_root_path or names.folder, each.source.file))
                for each in linked if each.source is not None and each.source.file and each.source_file != own}

    def _state_of(self, graph: Graph | None) -> object:
        """What tells whether graph, the whole, read a file or ran a rule since it was last asked."""
        if graph is None:
            return None
        not_run = (RulesNotRun(practice.reading.in_graph.root) for practice in graph.practices.opened.values())
        return (id(graph), graph.build.revision, tuple((len(left.nodes), left.checks, left.made_by) for left in not_run))

    def _live_findings(self, practice: str) -> _LiveFindings | None:
        whole = self._graph
        return None if whole is None or whole.manifest is None else _LiveFindings(whole, practice, self._stands)

    def found_in(self, practice: str, files: list[Path]) -> dict[Path, FileJudged]:
        """What this check, or an earlier server's, found the rules of practice say of each of files, of those that stand
        as it read them; a file changed since, or one whose rules have not all run, is left out."""
        found = self._found_live_in(practice, files)
        earlier, key = self._found_earlier().all_of(practice), self._names.manifest.file_key if self._names.manifest is not None else None
        if not earlier or key is None:
            return found
        for file in files:
            if file not in found and (kept := earlier.get(key.name_of(file))) is not None and kept.stands(file):
                found[file] = FileJudged(kept.state.content_hash, kept.has_nodes, kept.is_broken)
        return found

    def _found_live_in(self, practice: str, files: list[Path]) -> dict[Path, FileJudged]:
        """What a check of this process found the rules of practice say of each of files, of those that stand."""
        return {file: self._judged[practice, file] for file in files if self._stands(practice, file)}

    def _found_earlier(self) -> KeptFindings:
        """What an earlier server's checks found, read once for the overlays the graph opened by names applies."""
        names = self._names
        if self._kept is None or self._kept[0] != names.overlays:
            self._kept = (names.overlays, KeptFindings(self._folder / FINDINGS_FILE_NAME, Path(names.folder), self._rules_made_by))
        return self._kept[1]

    def _rules_made_by(self) -> dict[str, str]:
        names = self._names
        project, practices = Path(names.patterns_project or names.folder), frozenset(names.practices.held)
        return {key: f"{RULES_OF_PRACTICES.with_choices_of(project, key, practices)} {sorted(names.overlays)}" for key in practices}

    def broken_under(self, folders: list[str]) -> list[Path]:
        """Each file a check covered under one of folders, from the graph's folder, that a rule is broken in, sorted."""
        tops = [whole_path(Path(self._names.folder) / folder) for folder in folders]
        names = self._names
        earlier = {Path(names.folder, name): kept for practice in names.practices.opened for name, kept in self._found_earlier().all_of(practice).items() if kept.is_broken}
        broken = {file for (_practice, file), judged in self._judged.items() if judged.is_broken}
        broken |= {file for file, kept in earlier.items() if file.is_file() and any(top in file.parents for top in tops) and kept.stands(file)}
        return sorted(file for file in broken if any(top in file.parents for top in tops))

    def without_nodes(self, practice: str) -> list[Path]:
        """Each file a check named that reads now as it did then, and that practice read no node from."""
        earlier = {Path(self._names.folder, name): kept for name, kept in self._found_earlier().all_of(practice).items() if not kept.has_nodes}
        return [*self._judged_without_nodes(practice), *(file for file, kept in earlier.items() if kept.stands(file))]

    def _judged_without_nodes(self, practice: str) -> list[Path]:
        return [file for (key, file), judged in self._judged.items() if key == practice and not judged.has_nodes and self._stands(key, file)]

    def _stands(self, practice: str, file: Path) -> bool:
        """Whether a check that named file said what the rules of practice find in it as it reads now."""
        judged = self._judged.get((practice, file))
        return judged is not None and file.is_file() and content_hash(file) == judged.content_hash

    def let_go(self) -> None:
        """Let go of the graph of the whole checks once no check reads it, what it holds saved."""
        with self._reading:
            graph, self._graph, self._judged, self._kept = self._graph, None, {}, None
        if graph is None:
            return
        graph.reads.saving.wait_until_saved()
        graph.reads.let_go()

    def _opened(self) -> Graph:
        """A graph of the same practices, with instances of its own, on the same folder, patterns and overlays, opened by
        names as the one beside it."""
        names = self._names
        graph = type(names)([practice for practice in PRACTICE_CATALOGUE.create_all(fidelity=None) if practice.key in names.practices.held])
        graph.kept_in = self._folder
        graph.failures_told = names.failures_told
        # A check judges what the screens show: the files that wait are those of the graph whose edits wrote them.
        graph.files_waiting = names.files_waiting
        if names.patterns_project is not None:
            graph.use_patterns_of(names.patterns_project)
        graph.overlays = names.overlays
        graph.kept_in.mkdir(parents=True, exist_ok=True)
        graph.reads.open_names(names.scope.folder)
        return graph

    @property
    def _folder(self) -> Path:
        """The folder the graph of the whole checks, and what they found, are kept in."""
        return (self._names.kept_in or Path(self._names.folder) / ".context") / WHOLE_CHECK_FOLDER


class _ChangedTexts:
    """The text of each file changed since the last check, by its path from folder, read once and only when asked."""

    def __init__(self, folder: Path, changed: set[str]) -> None:
        self._folder = folder
        self._changed = changed
        self._texts: dict[str, str] | None = None

    def naming(self, names: frozenset[str]) -> set[str]:
        """Those changed files, still there, whose text holds one of names as a word of its own."""
        if not names:
            return set()
        word = re.compile(r"(?<![\w])(?:" + "|".join(map(re.escape, sorted(names))) + r")(?![\w])")
        return {name for name, text in self._read().items() if word.search(text)}

    def _read(self) -> dict[str, str]:
        if self._texts is None:
            self._texts = {}
            for name in self._changed:
                try:
                    self._texts[name] = (self._folder / name).read_text(encoding="utf-8", errors="replace")
                except OSError:
                    continue
        return self._texts


class _LiveFindings:
    """What the graph of the whole checks holds of the rules of one practice: stands says whether a check that named a file
    said what they find in it as it reads now."""

    def __init__(self, whole: Graph, practice: str, stands: Callable[[str, Path], bool]) -> None:
        self._in_graph = whole.practices.named(practice).reading.in_graph
        self._key = whole.manifest.file_key
        self._judged = lambda file: stands(practice, file)
        not_run = RulesNotRun(self._in_graph.root)
        self._waiting = not_run.nodes
        # The rules over the whole practice left to run again.
        self.checks_left = not_run.checks
        self._checks_wait = bool(not_run.checks) or not_run.made_by is None

    def holds(self, node: Node, file: Path, read: FileKey) -> bool:
        """Whether the whole read node, in file, with the content read, the key of another graph, keeps."""
        if self._in_graph.node(node.node_id) is None:
            return False
        name = self._key.name_of(file)
        here, there = self._key.state_of(name), read.state_of(name)
        return file.is_dir() if here is None or there is None else here.content_hash == there.content_hash

    def of(self, node: Node, file: Path, covered: bool) -> list[Violation] | None:
        """What was found on node; none while its rules are to run again, unless a check just covered them all."""
        if node.node_id in self._waiting or not (covered or not self._checks_wait or self._judged(file)):
            return None
        return self._in_graph.node(node.node_id).violations

    def has_judged(self, file: Path, nodes: list[Node]) -> bool:
        """Whether every rule of the practice ran on file, whose nodes are nodes."""
        return not any(node.node_id in self._waiting for node in nodes) and (not self._checks_wait or self._judged(file))


class _EarlierFindings:
    """What an earlier server kept of the rules of one practice (*KeptFindings*), each file's read once, for the files the
    graph whose key is read holds with the content they had then."""

    def __init__(self, kept: KeptFindings, practice: str, read: FileKey) -> None:
        self._kept = kept
        self._practice = practice
        self._read = read
        self._by_file: dict[Path, dict[str, list[Violation]]] = {}

    def of(self, node: Node, file: Path) -> list[Violation] | None:
        """What was found on node, in file; none when no check found its file so, or held no such node."""
        if file not in self._by_file:
            self._by_file[file] = self._found_in(file)
        return self._by_file[file].get(node.node_id)

    def _found_in(self, file: Path) -> dict[str, list[Violation]]:
        name = self._read.name_of(file)
        kept, state = self._kept.of(self._practice, name), self._read.state_of(name)
        if kept is None:
            return {}
        is_same = kept.state.content_hash == state.content_hash if state is not None else file.is_dir() and kept.stands(file)
        return kept.by_node if is_same else {}
