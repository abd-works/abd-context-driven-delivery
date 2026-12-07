"""The file a story map was opened from in a session, and how an edit is saved through the knowledge graph: every file
holding a node the edit changed is written, through the Render action's write path."""

from __future__ import annotations

import re
import threading
from pathlib import Path
from typing import TYPE_CHECKING, Callable

from harness.annotations.name import Name
from harness.graph.file_texts import FileChangedOutside
from harness.graph.node_lines import NodeLines
from harness.graph.node_filter import Filter
from harness.graph.saved_graph import minted_identity
from harness.installation.json_file import JsonFile
from harness.guidance.practice_formats import Rendered, RenderRequest
from harness.markdown.format import Format
from harness.markdown.identity_mark import IdentityMark

from cdd_guidance.practices.stories.model.node_changes import FilesWritten, NodeChanges, said
from cdd_guidance.practices.stories.model.links_followed import LinksFollowed
from cdd_guidance.practices.stories.model.merged_line_edits import MergedLineEdits
from cdd_guidance.practices.stories.model.moved_in_graph import MovedInGraph
from cdd_guidance.practices.stories.model.node_line_edits import NodeLineEdits
from cdd_guidance.practices.stories.model.story_map_files import CONTEXT_FOLDER, STORY_TESTS_FOLDER, THIN_SLICING_FILES, StoryMapFiles, is_story_map_file

if TYPE_CHECKING:
    from harness.graph.graph import Node
    from harness.guidance.guidance import FidelityGuidance
    from space.session.session import Session

    from cdd_guidance.practices.stories.model.project_story_files import ProjectStoryFiles
    from cdd_guidance.practices.stories.model.markdown.outline_node_lines import OutlineNodeLines
    from cdd_guidance.practices.stories.model.markdown.thin_slice import DeliveredLines
    from cdd_guidance.practices.stories.model.story_map import Increment, StoryMap, StoryNode


# A heading of an epic, a sub-epic or a story, as a story map writes it (``# (E) ...``, ``### (S) ...``) and a scenarios
# file does (``# Sub-epic: ...``, ``## Story: ...``).
_EPIC_OR_STORY_HEADING = re.compile(r"^#{1,6}\s+(?:\((?:E|S)\)|(?:sub-)?epic:|story:)", re.IGNORECASE | re.MULTILINE)
# The kinds of node (``semantic_type``) such a heading writes.
_HEADED_KINDS = ("Epic", "Story")

# The kind of node (``semantic_type``) each type the graph records an epic or a story as is: a sub-epic is an epic nested
# in another, whichever file reads it nested.
_KINDS_BY_RECORDED_TYPE = {"Epic": "Epic", "SubEpic": "Epic", "Story": "Story"}


class StoryMapEditRefused(Exception):
    """An edit the story map will not save: the node cannot take it, or writing the map would change its file beyond
    the edit."""

    def __init__(self, node: StoryNode, operation: str, reason: str) -> None:
        super().__init__(f"{operation} on {node.name} refused: {reason}")
        self.node = node
        self.operation = operation
        self.reason = reason


class StoryMapChangedSinceShown(StoryMapEditRefused):
    """An edit refused only because another call saved its own edit to the file since this map was shown: showing the
    map again and repeating the edit saves it, since an edit names its nodes by identity. The Story UI does that by
    this name."""


class MapFileEdits:
    """One lock for the story files of each project this process edits, so two calls, the Story UI's and an agent's,
    take turns: a call shows the map, then saves its edit, and no other call reads a file while it is half written or
    writes it between the two. A save writes every file holding a node the edit changed, such as a story's scenarios
    file beside the story map, so the lock is the project's, not one file's. It is reentrant, since a save shows the
    map again as it ends."""

    def __init__(self) -> None:
        self._guard = threading.Lock()
        self._locks: dict[Path, threading.RLock] = {}

    def of(self, path: Path) -> threading.RLock:
        """The lock of the project at path, its checkout's root, made the first time it is asked for."""
        with self._guard:
            return self._locks.setdefault(path, threading.RLock())


# The locks of the story files of every project this process edits, shared by every call that opens one.
MAP_FILE_EDITS = MapFileEdits()


class UnsavedIdentities:
    """The identities given to the parts of each story file that carried none when it was shown, kept until an edit
    saves them in the file: showing a map only reads it, and a part shown again is given the identity it was shown with
    before, so the Story UI and an agent name it by that identity in the edit that saves it. A part is found by its kind,
    the names of the parts above it and itself, and how many parts so named come before it. They are kept in the cdd
    home's ``unsaved-identities.json``, so a server restarted by a repin gives the identities a page already shows."""

    def __init__(self, home: Path | None = None) -> None:
        self._guard = threading.Lock()
        self._home = home

    def give(self, path: Path, parts: list[StoryNode]) -> bool:
        """Give each of parts that carries no identity the one it was given when the file at path was shown before, or
        one minted for it now; whether any part was given one."""
        given = False
        seen: dict[str, int] = {}
        with self._guard:
            kept = self._kept()
            remembered = kept.setdefault(str(path), {})
            for part in parts:
                place = "/".join((part.semantic_type(), *_names_down_to(part)))
                seen[place] = seen.get(place, 0) + 1
                if part.identity:
                    continue
                part.identity = remembered.setdefault(f"{place}#{seen[place]}", minted_identity(part.semantic_type()))
                given = True
            if given:
                self._file().write(kept)
        return given

    def forget(self, path: Path) -> None:
        """Drop the identities given to the file at path, once a save wrote them in it."""
        with self._guard:
            kept = self._kept()
            if kept.pop(str(path), None) is not None:
                self._file().write(kept)

    def _kept(self) -> dict[str, dict[str, str]]:
        file = self._file()
        return file.read() if file.exists() else {}

    def _file(self) -> JsonFile:
        # Imported here: the cdd home module reaches the installer, which the practices' models are imported by.
        from harness.mcp.cdd_home import CddHome

        return JsonFile((self._home or CddHome().folder) / "unsaved-identities.json")


def _names_down_to(part: StoryNode) -> list[str]:
    """The names of the parts above part, from the top of its map, and its own."""
    names: list[str] = []
    node = part
    while node is not None and getattr(node, "parent", None) is not None:
        names.insert(0, node.name)
        node = node.parent
    return names or [part.name]


# The identities given to the parts of the story files this process showed, which no edit has saved yet.
UNSAVED_IDENTITIES = UnsavedIdentities()


class OpenedStoryMap:
    """*OpenedStoryMap* is where one story map was opened in a session: the file, the session's Stories practice that
    reads and writes it, and the session whose knowledge graph builds the map the Story UI and an agent edit
    (``shown``). It owns the writes of that file and of the files rendered beside it.

    A save makes the map the file's format reads it as say what the edited map says (*StoryMapAsRead*), so each part
    the edit left alone keeps the lines it was read with, such as a scenarios file's notes and prose or a thin slice's
    outcomes, and writes it: as a whole while the file reads back exactly as its format writes it, else at the lines of
    the nodes the edit changed when every node carries an identity (*NodeLineEdits*). A story test in code, which is
    merged onto its story map, is opened to be read. ``refusal`` says why an edit is refused."""

    def __init__(self, path: Path, session: Session) -> None:
        # The story map's module imports this one, so the class whose practice reads the file is imported when opened.
        from cdd_guidance.practices.stories.model.story_map import StoryMap

        self._path = Path(path).resolve()
        self._session = session
        # The session's own Stories practice, the one its graph holds, reads and writes the file.
        self._stories = session.graph.practices.of(StoryMap.practice_class)
        # The map last shown, which the tools edit and a save writes; none until it is shown.
        self._story_map: StoryMap | None = None
        # Whether every node of the map shown carried an identity, so the graph names the line each is at.
        self._nodes_identified = False
        # The file's text as the map was last shown from it: a save finds the file still holding it, or another call
        # saved an edit in between, which this map does not hold.
        self._shown_text: str | None = None
        # The thin slice's text as the map was last shown, so a save merges its own change to the increments into the
        # thin slice as it is then, keeping one another call saved in between.
        self._shown_slice: str | None = None
        # How many epics and stories the map last shown held, so a save can tell the headings an edit removed from
        # those the knowledge graph did not read.
        self._headed_shown = 0
        # Whether the save under way only gives the map's parts identities, which changes the file by its marks alone.
        self._identities_only = False
        # Whether the map last shown gave any part an identity its file does not hold yet (``UNSAVED_IDENTITIES``).
        self._unsaved = False
        # The name each part of the map last shown carried, by its identity: a save finds the parts the edit renamed and
        # removed from it (*NodeChanges*), and the epics and stories a drawing beside the file names otherwise.
        self._parts_shown: dict[str, tuple] = {}
        self._marks_shown: dict[str, str] = {}
        self._names_shown: dict[str, str] = {}
        self._edits = MAP_FILE_EDITS.of(Path(session.checkout.root).resolve())

    @property
    def file(self) -> str:
        """The file, as a path from the project."""
        return self._session.paths.from_project(self._path)

    @property
    def fidelity(self) -> FidelityGuidance:
        """The fidelity of the session's Stories practice that declares the file: the story map for story-map.md,
        scenarios for a scenario file, acceptance tests for a story test. A session that moved the practice's root
        (outputs.<practice>.root) puts the file under that root, so a fidelity whose files the session lists there
        declares it too. A file the session's knowledge graph read the map from is at the fidelity the graph placed it
        at, wherever it lies."""
        # The graph's placement is worked out only when a fidelity's own declaration does not name the file first, as
        # the story map's names story-map.md: working it out reads every node of the practice.
        return next(fidelity for fidelity in self._stories.fidelities if fidelity.declared.includes(self.file) or self._lists(fidelity) or fidelity.name == self._placed_at)

    @property
    def _placed_at(self) -> str:
        """The fidelity the session's knowledge graph placed the file at; empty when it placed it at none."""
        placement = self._session.session_graph.placement(self._stories.key)
        return placement.fidelity_of(self._path) if placement is not None else ""

    def _lists(self, fidelity: FidelityGuidance) -> bool:
        """Whether the session lists the file among the fidelity's files, which are paths from the project."""
        return any(Path(entry.path).as_posix() == Path(self.file).as_posix() for entries in fidelity.session_output.written.files().values() for entry in entries)

    @property
    def own_format(self) -> Format:
        """The format the file is written in, which reads its extension."""
        return Format(self._stories.formats.reading(self._path))

    @property
    def keeps_increments(self) -> bool:
        """Whether the file keeps increments, in the thin slice beside it, as a markdown story map does."""
        return is_story_map_file(self._path) and self.own_format == Format("markdown")

    @property
    def refusal(self) -> str:
        """Why an edit is not saved; empty when it is. A story test in code is read, merged onto its story map, and not
        edited, since its scenarios are written in its scenarios file."""
        if self._story_files.reader_of(self._path) is None:
            return ""
        return f"{self.file} is a story test, which is read and not edited: edit the scenarios file it writes"

    @property
    def identities_on_graph(self) -> dict[tuple, str]:
        """The identity each epic and story the session's graph holds carries, by its kind and name, as the graph now
        reads the session's files: what a file given identities takes for the epics and stories another file, such as
        the story map, already gave one. A name two nodes of one kind carry with different identities is left out, since
        it names neither alone."""
        self._session.session_graph.current_of(self._stories.key)
        return self._identities_held

    @property
    def _identities_held(self) -> dict[tuple, str]:
        """The identity each epic and story carries, by its kind and name, as the session's graph holds them now, made
        current or not."""
        found: dict[tuple, set[str]] = {}
        for recorded, kind in _KINDS_BY_RECORDED_TYPE.items():
            for node in self._stories.reading.in_graph.nodes(recorded):
                if node.identity:
                    found.setdefault((kind, node.name), set()).add(node.identity)
        return {key: identities.pop() for key, identities in found.items() if len(identities) == 1}

    def save(self) -> StoryMap:
        """Save the edit made on the map last shown through the knowledge graph, then answer the map as the graph now
        holds the file (``shown``). The edit changes the graph's nodes (*NodeChanges*: the epics and stories it renamed
        and the parts it removed, by identity), and the save writes every file holding a changed node, each from the
        map the graph holds of it with those changes made, through the Render action's write path (``_written``): this
        file and the formats chosen beside it, its thin slice, and each other Stories file writing a changed node, such
        as a story's scenarios file beside the story map. Story maps are written first, since the graph names a node
        two files write by the map's name. The graph reads again the files written, waiting for any other call changing
        it, before each file is read back. When any file refuses, every file written is put back as it was and the
        refusal raised; so is an edit made on a map shown before another call saved its own edit, which the map does not
        hold, and an edit on a map two of whose parts carry one identity (``StoryMap.refuse_copied_identities``). Saves
        in one project take turns (``MAP_FILE_EDITS``)."""
        if self.refusal:
            raise StoryMapEditRefused(self._story_map, "save", self.refusal)
        with self._edits:
            self._refuse_when_changed_since_shown()
            if self._unsaved and not self._identities_only:
                self._save_unsaved_identities()
            if not self._identities_only:
                self._story_map.refuse_copied_identities("save")
            changes = NodeChanges(self._parts_shown, self._story_map, self._marks_shown)
            holding = sorted([self, *self._others_holding(changes)], key=lambda opened: not is_story_map_file(opened._path))
            # Each file is shown before any is written: the graph names a node by its path, which a file written first,
            # read again, would change under the others.
            edited = [(opened, self._story_map if opened is self else opened._shown_with(changes)) for opened in holding]
            written = FilesWritten()
            try:
                self._move_folders(changes, written)
                for opened, story_map in edited:
                    opened._path = written.moved_to(opened._path)
                    opened._written(story_map, changes, written)
                self._read_saved(written, changes, holding)
            except StoryMapEditRefused:
                written.put_back()
                raise
            return self.shown()

    def _move_folders(self, changes: NodeChanges, written: FilesWritten) -> None:
        """Move the folder of story files of each node the edit renamed to the folder its new path names, deepest
        first, so each file under the node keeps its place under it and its scenarios file joins it by path: a rename
        is a move."""
        story_tests = self._story_tests_folder
        if story_tests is None:
            return
        for path, name in sorted(changes.renamed.items(), key=lambda renamed: -renamed[0].count("/")):
            folder, own = story_tests / path, path.rsplit("/", 1)[-1]
            new = Name(name).kebab
            if new != own and folder.is_dir():
                written.moved(folder, folder.with_name(new), Name(own).snake, Name(name).snake)

    @property
    def _story_tests_folder(self) -> Path | None:
        """The folder this map's story files sit in, named for the map's epics: the story_tests beside the map, or beside
        the .context that keeps it; none when there is none."""
        folder = self._path.parent
        candidates = [folder / STORY_TESTS_FOLDER, *([folder.parent / STORY_TESTS_FOLDER] if folder.name == CONTEXT_FOLDER else [])]
        return next((each for each in candidates if each.is_dir()), None)

    def links_followed(self) -> LinksFollowed:
        """The paths of the map last shown, before an edit made on it, whose save rewrites each link from another
        practice's file to a path the edit changed (*LinksFollowed*)."""
        return LinksFollowed(self._story_map, self._session)

    def save_renamed(self, part: StoryNode) -> StoryMap:
        """Save the rename of part, made on the map last shown, by writing its new name in the heading of each markdown
        file the knowledge graph read a node of its identity from (*OutlineNodeLines* ``renamed``), every other line
        left as it was, and each bullet of the thin slice naming it when an increment delivers it, and having the graph
        call those nodes by it (*MovedInGraph* ``renamed``); answer the map as it then holds it. Saved as any other edit
        (``save``) when a node of its identity is written in a file not markdown, or in another file besides its own,
        another Stories file writes it, such as its scenarios file, or an increment retires it, since those are
        written whole."""
        nodes = self._nodes_written_on_own_lines(part)
        if not nodes or any(part in increment.retires for increment in self._story_map.increments) or self._others_holding(NodeChanges(self._parts_shown, self._story_map, self._marks_shown)):
            return self.save()
        old = nodes[0].name
        delivered = any(part in increment.stories for increment in self._story_map.increments)
        return self._save_on_own_lines(part, nodes, lambda lines, node: lines.renamed(node.name, part.name), lambda in_graph: in_graph.renamed({part.read_path: part.name}), self._slice_renamed(old, part.name) if delivered else None)

    def _slice_renamed(self, old: str, new: str) -> tuple[Path, Callable[[], bool]] | None:
        """The thin slice beside the file, and the write of it with each bullet naming the story called old naming new
        (*DeliveredLines* ``renamed``), answering whether it held such a bullet; none when the file keeps no thin
        slice."""
        return self._slice_written(lambda lines: lines.renamed(old, new))

    def _slice_undelivered(self, delivered: list[tuple[str, Increment]]) -> tuple[Path, Callable[[], bool]] | None:
        """The thin slice beside the file, and the write of it with the bullet of each story named in delivered taken
        out of the increment delivered names with it (*DeliveredLines* ``undelivered``), answering whether it writes
        each such increment once; none when the file keeps no thin slice."""
        # The thin slice's markdown imports the story map's module, which imports this one.
        from cdd_guidance.practices.stories.model.markdown.thin_slice import DeliveredLines

        def undelivered(lines: DeliveredLines) -> str | None:
            text = lines.undelivered(*delivered[0])
            for story, increment in delivered[1:]:
                text = DeliveredLines(text).undelivered(story, increment) if text is not None else None
            # A story removed from the map leaves no blank lines at the end of the thin slice, as its render left none.
            return text.rstrip("\r\n") + "\n" if text is not None else None

        return self._slice_written(undelivered)

    def _slice_written(self, change: Callable[[DeliveredLines], str | None]) -> tuple[Path, Callable[[], bool]] | None:
        """The thin slice beside the file, and the write of the text change makes of it, through the lines the knowledge
        graph keeps of the file (*NodeLines* ``rewrite_file`` on its File node), so the graph's nodes read from it below
        the change move with it, answering whether change made one; none when the file keeps no thin slice."""
        # The thin slice's markdown imports the story map's module, which imports this one.
        from cdd_guidance.practices.stories.model.markdown.thin_slice import DeliveredLines

        path, texts = self._slice_path, self._session.graph.file_texts
        if path is None:
            return None
        held = self._stories.reading.in_graph.file_node(self._named_in_graph(path))

        def write() -> bool:
            now = "".join(texts.of(path))
            text = change(DeliveredLines(now))
            if text is None:
                return False
            if held is not None:
                NodeLines(held, texts).rewrite_file(text)
            else:
                texts.write(path, text.splitlines(keepends=True))
            return True

        return path, write

    def save_described(self, part: StoryNode) -> StoryMap:
        """Save the description edit of part, made on the map last shown, by writing the lines under its heading in this
        file (*OutlineNodeLines* ``described``), or between a scenario's heading and its first step in its scenarios
        file (*ScenarioNodeLines* ``described``), every other line left as it was, and giving the graph's node read from
        this file the description (*MovedInGraph* ``given_descriptions``); answer the map as it then holds it. Saved as
        any other edit (``save``) when this file is neither a markdown outline nor a scenario's scenarios file, or its
        graph holds no node of part read from it."""
        # The story map's module imports this one.
        from cdd_guidance.practices.stories.model.story_map import Increment, Scenario

        if isinstance(part, Increment):
            return self._save_increment_described(part)
        on_map = is_story_map_file(self._path)
        nodes = [node for node in self._nodes_written_on_own_lines(part) if node.source.file == self._file_in_graph] if on_map else self._nodes_read_here(part)
        if not nodes or not (on_map or isinstance(part, Scenario)):
            return self.save()
        return self._save_on_own_lines(part, nodes, lambda lines, node: lines.described(part.description_text) is None, lambda in_graph: in_graph.given_descriptions({part.read_path: part.description_text}))

    def _nodes_written_on_own_lines(self, part: StoryNode) -> list[Node]:
        """The knowledge graph's nodes of part's identity, when every one is written only in its own file, a markdown
        file, and the map shown gave part no identity unsaved; none otherwise."""
        if self.refusal or not part.read_path or self.own_format != Format("markdown"):
            return []
        nodes = self._graph_nodes(part)
        if any(node.source is None or not node.source.file.endswith(".md") or any(place.file != node.source.file for place in node.other_places) for node in nodes):
            return []
        return nodes

    def _save_on_own_lines(self, part: StoryNode, nodes: list[Node], write: Callable[[NodeLines, Node], bool], change: Callable[[MovedInGraph], bool], also: tuple[Path, Callable[[], bool]] | None = None) -> StoryMap:
        """Write each of nodes' own lines (write), and the lines also writes in another file, such as a thin slice's
        bullet naming a story renamed, draw the drawings chosen beside the file again, and have the
        knowledge graph take change on its nodes rather than read the files again; answer the map as it then holds it.
        When a node's lines do not write the edit, the graph cannot take it, or the map it then shows does not read back
        as edited, every file is put back as it was and the edit saved as any other (``save``)."""
        edited, texts, root = self._story_map, self._session.graph.file_texts, Path(self._stories.reading.in_graph.source_root)
        with self._edits:
            self._refuse_when_changed_since_shown()
            paths = sorted({(root / node.source.file).resolve() for node in nodes} | ({also[0]} if also is not None else set()))
            before = {path: "".join(texts.of(path)) for path in paths}
            try:
                wrote = [write(self._lines_of(node), node) for node in nodes] + ([also[1]()] if also is not None else [])
            except FileChangedOutside as changed:
                raise StoryMapChangedSinceShown(part, "save", str(changed)) from changed
            written = FilesWritten()
            if all(wrote):
                self._draw_beside(written)
                in_graph = MovedInGraph(self._stories.reading.in_graph, self._file_in_graph)
                if self._session.session_graph.changed_in_place([*paths, *written.paths], lambda: change(in_graph)) and self._reads_back(edited):
                    return self._story_map
            written.put_back()
            for path, text in before.items():
                texts.write(path, text.splitlines(keepends=True))
            self._session.session_graph.read_again([*paths, *written.paths])
        self._story_map = edited
        return self.save()

    def _lines_of(self, node: Node) -> NodeLines:
        """The lines node is written on, as its file's format writes them: an outline story map's
        (*OutlineNodeLines*), else a scenarios document's (*ScenarioNodeLines*)."""
        # The markdown story map's module imports this one.
        from cdd_guidance.practices.stories.model.markdown.outline_node_lines import OutlineNodeLines
        from cdd_guidance.practices.stories.model.markdown.scenario_node_lines import ScenarioNodeLines

        path = Path(self._stories.reading.in_graph.source_root) / node.source.file
        kind = OutlineNodeLines if is_story_map_file(path) else ScenarioNodeLines
        return kind(node, self._session.graph.file_texts)

    def _draw_beside(self, written: FilesWritten) -> None:
        """Draw the map edited in each format chosen beside the file but its own; nothing when none is chosen."""
        if any(Format(chosen) != self.own_format for chosen in self.fidelity.session_output.chosen_formats):
            self._drawn(self._as_read(self._story_map), NodeChanges(self._parts_shown, self._story_map, self._marks_shown), written)

    def _reads_back(self, edited: StoryMap) -> bool:
        """Whether the knowledge graph now shows the file as holding the nodes of edited."""
        try:
            self._story_map = edited
            self._refuse_unless_read_back()
            return True
        except StoryMapEditRefused:
            return False

    def _read_saved(self, written: FilesWritten, changes: NodeChanges, holding: list[OpenedStoryMap]) -> None:
        """Have the session's knowledge graph hold the files a save wrote, each of holding refused unless it reads them
        back as edited. An edit that only renamed nodes, or only wrote descriptions anew in this file, is taken on the
        nodes the graph holds (``_change_in_place``), since reading the map again reads every story file with it, which
        on a real map takes most of a minute; the files are read again when the graph cannot take it there or does not
        then read the edit back."""
        edited = [(opened, opened._story_map) for opened in holding]
        graph = self._session.session_graph
        change = self._change_in_place(written, changes)
        moved = written.moved_files
        if change is not None and graph.changed_in_place([path for path in written.paths if path not in moved], change):
            if moved:
                graph.read_again(moved)
            try:
                for opened in holding:
                    opened._refuse_unless_read_back()
                return
            except StoryMapEditRefused:
                for opened, story_map in edited:
                    opened._story_map = story_map
        graph.read_again([*written.paths, *(path for path in moved if path not in written.paths)])
        for opened in holding:
            opened._refuse_unless_read_back()

    def _change_in_place(self, written: FilesWritten, changes: NodeChanges) -> Callable[[], bool] | None:
        """The change that makes a save's edit on the nodes the graph holds (*MovedInGraph*): the rename of an edit that
        only renamed nodes, which writes no line more or fewer; none for any other edit, whose files are read again."""
        if changes.renamed and changes.changed == set(changes.renamed):
            return lambda: MovedInGraph(self._stories.reading.in_graph, self._file_in_graph).renamed(changes.renamed)
        return None

    def save_moved(self, moved: StoryNode, before: StoryNode) -> StoryMap:
        """Save the move of moved to just before before, made on the map last shown, by moving the lines moved and every
        node under it are written on in this file to just before before's heading (*OutlineNodeLines* ``moved_before``),
        every other line left as it was, and having the knowledge graph make the move on its nodes (*MovedInGraph*
        ``made``); answer the map as it then holds it. A move leaves every increment as it was, so the thin slice is not
        written. Saved as any other edit (``save``) when this file is not a markdown outline or its graph holds no node
        of either read from it. An increment is moved in the thin slice beside the file (``_save_increment_moved``)."""
        if self.refusal:
            raise StoryMapEditRefused(self._story_map, "save", self.refusal)
        if any(moved is increment for increment in self._story_map.increments):
            return self._save_increment_moved(moved, before)
        nodes, others = self._nodes_read_here(moved), self._nodes_read_here(before)
        if not nodes or not others or not is_story_map_file(self._path):
            return self.save()
        return self._save_on_own_lines(moved, nodes, lambda lines, node: lines.moved_before(others[0]), lambda in_graph: in_graph.made(moved.read_path, before.read_path))

    def save_moved_under(self, moved: StoryNode, parent: StoryNode) -> StoryMap:
        """Save the move of moved to be the last epic under parent, made on the map last shown, by moving the lines moved
        and every node under it are written on in this file to the end of parent's (*OutlineNodeLines* ``moved_under``),
        each heading one level below parent's, every other line left as it was, and having the knowledge graph make the
        move on its nodes (*MovedInGraph* ``moved_under``), calling moved by the id an epic recorded where it now is
        takes; answer the map as it then holds it. Saved as any other edit (``save``) when this file is not a markdown
        outline or its graph holds no node of either read from it."""
        if self.refusal:
            raise StoryMapEditRefused(self._story_map, "save", self.refusal)
        nodes, parents = self._nodes_read_here(moved), self._nodes_read_here(parent)
        if not nodes or not parents or not is_story_map_file(self._path):
            return self.save()
        return self._save_on_own_lines(moved, nodes, lambda lines, node: lines.moved_under(parents[0]), lambda in_graph: in_graph.moved_under(nodes[0], parents[0], moved.recorded_id))

    @property
    def _file_in_graph(self) -> str:
        """The file as the session's knowledge graph names it (``_named_in_graph``)."""
        return self._named_in_graph(self._path)

    def _named_in_graph(self, path: Path) -> str:
        """path as the session's knowledge graph names a file: a path from the Stories practice's source root."""
        return path.relative_to(Path(self._stories.reading.in_graph.source_root).resolve()).as_posix()

    def save_removed(self, removed: StoryNode) -> StoryMap:
        """Save the removal of removed, and every node under it, made on the map last shown, by taking out the lines it
        and they are written on in this file (*OutlineNodeLines* ``taken_out_with_under``), every other line left as it
        was, and the bullet of each story removed out of the increments of the thin slice that delivered it
        (*DeliveredLines* ``undelivered``), and having the knowledge graph drop those nodes (*MovedInGraph*
        ``removed``); answer the map as it then holds it. A story's scenarios file is left as it was: what a person
        wrote of the story there is theirs to keep or delete. A scenario removed from its scenarios file has its own lines
        taken out there (*ScenarioNodeLines* ``taken_out``). Saved as any other edit (``save``) when this file is
        neither, or its graph holds no node of removed read from it. An increment is written in the thin slice
        alone (``save_sliced``)."""
        if self.refusal:
            raise StoryMapEditRefused(self._story_map, "save", self.refusal)
        # The story map's module imports this one.
        from cdd_guidance.practices.stories.model.story_map import Increment

        if isinstance(removed, Increment):
            return self._save_increment_removed(removed)
        nodes = self._nodes_read_here(removed)
        if nodes and self._is_scenario_here(removed):
            return self._save_on_own_lines(removed, nodes, lambda lines, node: lines.taken_out() is None, lambda in_graph: in_graph.removed(removed.read_path))
        if not nodes or not is_story_map_file(self._path):
            return self.save()
        changes = NodeChanges(self._parts_shown, self._story_map, self._marks_shown)
        delivered = [(story.name, increment) for increment in self._story_map.increments for story in increment.stories if story.read_path in changes.removed]
        changes.made_on_increments(self._story_map)
        also = self._slice_undelivered(delivered) if delivered else None
        if delivered and also is None:
            return self.save()
        return self._save_on_own_lines(removed, nodes, lambda lines, node: lines.taken_out_with_under() is None, lambda in_graph: in_graph.removed(removed.read_path), also)

    def _nodes_read_here(self, part: StoryNode) -> list[Node]:
        """The knowledge graph's node of part's identity read from this file, a markdown file; none otherwise. Parts the
        map shown gave identities its file does not write yet, such as the rows of a story's examples tables, are left
        unwritten: the graph holds a node only of an identity the file writes, and an edit writes only part's lines."""
        if self.refusal or not part.read_path or self.own_format != Format("markdown"):
            return []
        return [node for node in self._graph_nodes(part) if node.source is not None and node.source.file == self._file_in_graph]

    def _graph_nodes(self, part: StoryNode) -> list[Node]:
        """The knowledge graph's nodes of part, one for each file it is written in: those at the path the map shown read
        it at."""
        return self._stories.reading.in_graph.nodes_at_path(part.read_path)

    def save_added(self, added: StoryNode, parent: StoryNode) -> StoryMap:
        """Save added, an epic, sub-epic or story the edit put under parent (the map itself for an epic), made on the map
        last shown, given an identity first, by putting in only its heading, through the lines of the node written just
        above it (*OutlineNodeLines* ``heading_put_after``): after the sibling before it and every node under that
        sibling, else after parent's own lines for a first story, or after parent and every node under it for a first
        sub-epic; every other line left as it was. The knowledge graph takes the addition on its nodes (*MovedInGraph*
        ``added``) and answers the map as it then holds it. A new node is delivered by no increment and has no scenarios
        file, so neither is written. Saved as any other edit (``save``) when this file is not a markdown outline, or no
        node above it is read from this file, as for the first epic of a map."""
        if self.refusal:
            raise StoryMapEditRefused(self._story_map, "save", self.refusal)
        if added in self._story_map.increments:
            return self._save_increment_added(added)
        if self._is_scenario_here(added) or self._is_scenario_here(parent):
            return self._save_added_to_scenarios(added, parent)
        # The story map's module imports this one.
        from cdd_guidance.practices.stories.model.story_map import Epic, Story

        if not isinstance(added, (Epic, Story)):
            return self.save()
        added.read_path = self._path_under(parent.read_path, added)
        siblings = parent.holding(added)
        place = next(at for at, each in enumerate(siblings) if each is added)
        above = siblings[place - 1] if place else (None if parent is self._story_map else parent)
        nodes = self._nodes_read_here(above) if above is not None else []
        if not nodes or not is_story_map_file(self._path):
            return self.save()
        under = None if parent is self._story_map else parent.read_path
        is_sibling, is_epic = above is not parent, added in getattr(parent, "epics", [])

        def put(lines: OutlineNodeLines, node: Node) -> bool:
            lines.heading_put_after(added, lines.level + (0 if is_sibling else 1), is_sibling or is_epic)
            return True

        return self._save_on_own_lines(added, nodes, put, lambda in_graph: in_graph.added(added.read_path, under, self._stories))

    def _path_under(self, parent: str, added: StoryNode) -> str:
        """The path the knowledge graph will hold added at once its lines are put in under the node at path parent: the
        kebab case of its name, in the folder the Stories schema names for its type (``path: increments``)."""
        schema = self._stories.reading.in_graph.root.schema
        folder = schema.declaring(added.recorded_type, "path") if schema is not None else None
        local = f"{folder.field('path')}/{Name(added.name).kebab}" if folder is not None else Name(added.name).kebab
        return "/".join(level for level in (parent, local) if level)

    def save_example_written(self, example: StoryNode) -> StoryMap:
        """Save a field of example edited, or its rename, made on the map last shown, by writing its row over its own in
        its scenarios file (*ExampleNodeLines* ``row_written``), every other line left as it was, and having the
        knowledge graph take the example as its row now reads (*MovedInGraph* ``example_written``). Saved as any other
        edit (``save``) when this file is not a scenarios document or the graph holds no node of the example read from
        it."""
        # The markdown story map's module imports this one.
        from cdd_guidance.practices.stories.model.markdown.example_node_lines import ExampleNodeLines

        if self.refusal:
            raise StoryMapEditRefused(self._story_map, "save", self.refusal)
        nodes = self._nodes_read_here(example) if not is_story_map_file(self._path) else []
        if len(nodes) != 1:
            return self.save()
        texts = self._session.graph.file_texts
        return self._save_on_own_lines(example, [], lambda lines, node: True, lambda in_graph: in_graph.example_written(example.read_path), (Path(self._stories.reading.in_graph.source_root, nodes[0].source.file).resolve(), lambda: ExampleNodeLines(nodes[0], texts).row_written(example)))

    def save_step_said(self, step: StoryNode) -> StoryMap:
        """Save what step now says, made on the map last shown, by writing its line in its scenario's lines in its
        scenarios file (*ScenarioNodeLines* ``step_said``), every other line left as it was, and having the knowledge
        graph take the step as its lines now read (*MovedInGraph* ``step_read_again``). Saved as any other edit
        (``save``) when the step is not a scenario's, or the graph holds no node of its scenario read from this
        file."""
        return self._save_step_lines(step, lambda lines, at: lines.step_said(at, step), True)

    def save_continued(self, continued: StoryNode) -> StoryMap:
        """Save continued, an And or But chained onto a step, made on the map last shown, by putting in its line after
        the line above it (*ScenarioNodeLines* ``continuation_put_after``) and having the graph take the steps chained
        onto that step as they now read, as ``save_step_said`` saves a step."""
        return self._save_step_lines(continued, lambda lines, at: lines.continuation_put_after(at - 1, continued), False)

    def _save_step_lines(self, step: StoryNode, write: Callable[[ScenarioNodeLines, int], bool], whole: bool) -> StoryMap:
        """Write step's lines in its scenario's, as write writes them at step's place among the scenario's step lines,
        and have the graph read the step it is, or continues, again, whole or only what is chained onto it."""
        # The story map's module imports this one.
        from cdd_guidance.practices.stories.model.story_map import Scenario, Step

        if self.refusal:
            raise StoryMapEditRefused(self._story_map, "save", self.refusal)
        top = step
        while isinstance(top.parent, Step):
            top = top.parent
        scenario = top.parent
        nodes = self._nodes_read_here(scenario) if isinstance(scenario, Scenario) and self._is_scenario_here(scenario) else []
        if not nodes:
            return self.save()
        flat = [each for first in scenario.steps for each in (first, *first.ands)]
        at = next(index for index, each in enumerate(flat) if each is step)
        place = next(index for index, each in enumerate(scenario.steps) if each is top)
        return self._save_on_own_lines(step, nodes, lambda lines, node: write(lines, at), lambda in_graph: in_graph.step_read_again(scenario.read_path, place, whole and step is top, self._stories))

    def _save_added_to_scenarios(self, added: StoryNode, parent: StoryNode) -> StoryMap:
        """Save a scenario added to a story, given an identity first, by putting in its heading after the story's scenario
        before it (*ScenarioNodeLines* ``scenario_put_after``), or a step added to a scenario by putting in its line after
        the scenario's last step (``step_put_after_its_steps``), and having the knowledge graph take it on its nodes
        (*MovedInGraph* ``scenario_added``, ``step_added``). Saved as any other edit (``save``) when the graph holds no
        node read from this file to put it after, as for a story's first scenario."""
        siblings = parent.holding(added)
        place = next(at for at, each in enumerate(siblings) if each is added)
        if self._is_scenario_here(parent):
            nodes = self._nodes_read_here(parent)
            put, change = (lambda lines, node: lines.step_put_after_its_steps(added) is None), (lambda in_graph: in_graph.step_added(parent.read_path, place, self._stories))
        else:
            added.read_path = self._path_under(parent.read_path, added)
            nodes = self._nodes_read_here(siblings[place - 1]) if place and parent.read_path else []
            put, change = (lambda lines, node: lines.scenario_put_after(added) is None), (lambda in_graph: in_graph.scenario_added(added.read_path, parent.read_path, self._stories))
        if not nodes:
            return self.save()
        return self._save_on_own_lines(added, nodes, put, change)

    def _is_scenario_here(self, part: StoryNode) -> bool:
        """Whether part is a scenario and this file a scenarios document, not a story map, which writes no scenario."""
        # The story map's module imports this one.
        from cdd_guidance.practices.stories.model.story_map import Scenario

        return isinstance(part, Scenario) and not is_story_map_file(self._path)

    def save_sliced(self) -> StoryMap:
        """Save an edit made on the map last shown that changes its increments alone, such as an increment added or
        removed, by writing only the thin slice beside the file, merged into it as another call may have left it, and
        drawing the drawings chosen beside the file again; the session's knowledge graph reads only the thin slice again,
        onto the story nodes it holds, rather than the map and every story file with it, and answers the map as it then
        holds it. Refused, putting it back, when the map read then does not hold the map edited. Saved as any other edit
        (``save``) when the file keeps no thin slice or a part of the map carries no identity yet; an increment added is
        given one first, so it is written with it."""
        if self.refusal:
            raise StoryMapEditRefused(self._story_map, "save", self.refusal)
        with self._edits:
            self._refuse_when_changed_since_shown()
            if self._unsaved or not self.keeps_increments:
                return self.save()
            taken = self._as_read(self._story_map)
            if taken.slicing is None:
                return self.save()
            changes = NodeChanges(self._parts_shown, self._story_map, self._marks_shown)
            changes.made_on_increments(self._story_map)
            path = taken.slicing.path
            written = FilesWritten()
            try:
                written.save(path, Format("markdown"), Rendered(Format("markdown"), self._slice_merged(path, taken.slicing.text(taken.increments))), as_read=True)
                self._drawn(taken, changes, written)
                self._session.session_graph.read_again(written.paths)
                self._refuse_unless_read_back()
            except StoryMapEditRefused:
                written.put_back()
                raise
            return self._story_map

    def save_delivered(self, story: StoryNode, increment: Increment) -> StoryMap:
        """Save story delivered by increment and by no other increment, made on the map last shown, by writing only the
        story's bullet lines in the thin slice as it is now (*DeliveredLines*), and drawing the drawings chosen beside
        the file again; answer the map as the knowledge graph reads it once the thin slice is read again. Saved as any
        other edit (``save``) when the thin slice does not write the increment once with a label above its stories."""
        return self._save_delivery(story, increment, lambda lines: lines.delivered(story.name, increment))

    def save_undelivered(self, story: StoryNode, increment: Increment) -> StoryMap:
        """Save story no longer delivered by increment, as ``save_delivered`` saves a story delivered."""
        return self._save_delivery(story, increment, lambda lines: lines.undelivered(story.name, increment))

    def _save_increment_moved(self, moved: StoryNode, before: StoryNode) -> StoryMap:
        """Save the move of the increment moved to just before the increment before by moving the lines it is written on
        in the thin slice, each increment's heading numbered again in order (*IncrementNodeLines* ``moved_before``),
        and having the knowledge graph put its node before the other's (*MovedInGraph* ``increment_moved``); refused,
        putting it back, when the map it then shows does not hold the increments in the order of the map last shown.
        Saved as any other edit (``save``) when the graph holds no node of either read from the thin slice."""
        # The thin slice's markdown imports the story map's module, which imports this one.
        from cdd_guidance.practices.stories.model.markdown.increment_node_lines import IncrementNodeLines

        nodes, others = self._increment_nodes(moved), self._increment_nodes(before)
        if not nodes or not others:
            return self.save()
        texts = self._session.graph.file_texts
        return self._save_on_own_lines(moved, [], lambda lines, node: True, lambda in_graph: in_graph.increment_moved(nodes[0], others[0]), (self._slice_path, lambda: IncrementNodeLines(nodes[0], texts).moved_before(others[0])))

    def _save_increment_removed(self, increment: StoryNode) -> StoryMap:
        """Save the removal of increment by taking its lines out of the thin slice, every heading after it numbered again
        (*IncrementNodeLines* ``taken_out``), and having the graph drop its node (*MovedInGraph* ``increment_removed``).
        Saved with the thin slice alone (``save_sliced``) when the graph holds no node of it read from the thin
        slice."""
        # The thin slice's markdown imports the story map's module, which imports this one.
        from cdd_guidance.practices.stories.model.markdown.increment_node_lines import IncrementNodeLines

        nodes = self._increment_nodes(increment)
        if not nodes:
            return self.save_sliced()
        texts = self._session.graph.file_texts
        return self._save_on_own_lines(increment, [], lambda lines, node: True, lambda in_graph: in_graph.increment_removed(nodes[0]), (self._slice_path, lambda: IncrementNodeLines(nodes[0], texts).taken_out() is None))

    def _save_increment_added(self, added: StoryNode) -> StoryMap:
        """Save added, an increment put after the map's increments, given an identity first, by putting in its lines, as
        the thin slice writes a new increment, after the last increment's (*IncrementNodeLines* ``increment_put_after``),
        and having the graph record it (*MovedInGraph* ``increment_added``). Saved with the thin slice alone
        (``save_sliced``) when it is not the last, or the graph holds no node read from the thin slice of the increment
        before it, as for a map's first increment."""
        # The thin slice's markdown imports the story map's module, which imports this one.
        from cdd_guidance.practices.stories.model.markdown.increment_node_lines import IncrementNodeLines

        increments = self._story_map.increments
        nodes = self._increment_nodes(increments[-2]) if len(increments) > 1 and increments[-1] is added else []
        if not nodes or self._unsaved:
            return self.save_sliced()
        added.read_path = self._path_under("", added)
        texts, slice_file = self._session.graph.file_texts, self._named_in_graph(self._slice_path)

        def put() -> bool:
            IncrementNodeLines(nodes[0], texts).increment_put_after(added.name)
            return True

        return self._save_on_own_lines(added, [], lambda lines, node: True, lambda in_graph: in_graph.increment_added(added.read_path, slice_file, self._stories), (self._slice_path, put))

    def _save_increment_described(self, increment: StoryNode) -> StoryMap:
        """Save the description edit of increment by writing the lines between its heading and the label above its
        stories in the thin slice (*IncrementNodeLines* ``described``) and giving the graph's node of it the description
        (*MovedInGraph* ``increment_described``). Saved as any other edit (``save``) when the graph holds no node of it
        read from the thin slice."""
        # The thin slice's markdown imports the story map's module, which imports this one.
        from cdd_guidance.practices.stories.model.markdown.increment_node_lines import IncrementNodeLines

        nodes = self._increment_nodes(increment)
        if not nodes:
            return self.save()
        texts = self._session.graph.file_texts
        return self._save_on_own_lines(increment, [], lambda lines, node: True, lambda in_graph: in_graph.increment_described(nodes[0], increment.description_text), (self._slice_path, lambda: IncrementNodeLines(nodes[0], texts).described(increment.description_text)))

    def _increment_nodes(self, increment: StoryNode) -> list[Node]:
        """The knowledge graph's node of increment read from the thin slice beside the file; none when it keeps none."""
        path = self._slice_path
        if path is None or self.refusal:
            return []
        file = self._named_in_graph(path)
        return [node for node in self._stories.reading.in_graph.nodes() if node.source is not None and node.source.file == file and node.type == "Increment" and node.name == increment.name][:1]

    @property
    def _slice_path(self) -> Path | None:
        """The thin slice beside the file, when it keeps one."""
        path = StoryMapFiles(self._path.parent).thin_slicing() if self.keeps_increments else None
        return path.resolve() if path is not None else None

    def _save_delivery(self, story: StoryNode, increment: Increment, edit: Callable[[DeliveredLines], str | None]) -> StoryMap:
        """Write the thin slice as edit writes its lines (``_slice_written``) and have the knowledge graph relate story
        to increment as it now delivers it, or not, on the nodes it holds (*MovedInGraph* ``delivered``); refused,
        putting it back, when the map it then shows does not read back as edited. Saved as any other edit (``save``)
        when the file keeps no thin slice or the graph holds no node of the story or the increment."""
        if self.refusal:
            raise StoryMapEditRefused(self._story_map, "save", self.refusal)
        slice_written = self._slice_written(edit)
        increments = self._increment_nodes(increment)
        story_node = self._stories.reading.in_graph.node_with_identity(story.identity) if story.identity else None
        if slice_written is None or not increments or story_node is None:
            return self.save()
        delivers = any(each is story for each in increment.stories)
        return self._save_on_own_lines(story, [], lambda lines, node: True, lambda in_graph: in_graph.delivered(story_node, increments[0], delivers), slice_written)

    def _refuse_unless_delivered(self, shown: StoryMap, story: StoryNode, increment: Increment, delivers: bool, path: Path) -> None:
        """Refuse the edit when shown, the map read once the thin slice was written, does not deliver story by the
        increment written for increment as delivers says, or delivers it by another increment as well."""
        by = [each.name for each in shown.increments if story.name in [delivered.name for delivered in each.stories]]
        wanted = [increment.name] if delivers else [name for name in by if name != increment.name]
        if by != wanted:
            raise StoryMapEditRefused(increment, "save", f"{path.name} would not keep the edit: it reads {story.name} back as delivered by {by or 'no increment'}")

    def _others_holding(self, changes: NodeChanges) -> list[OpenedStoryMap]:
        """Each other Stories file of the session that holds a node the edit changed, opened in the session: the file
        the graph read each changed node from and each other place it is written, such as a story's scenarios file, and
        the story map of a drawing or a thin slice that holds one. A story test in code, which is read and not edited,
        is left out, and so is every other file when the save only gives the map's parts identities."""
        if self._identities_only or not changes:
            return []
        root = Path(self._stories.reading.in_graph.source_root).resolve()
        reading = self._stories.reading
        files = {(root / file).resolve() for node in reading.in_graph.nodes() if node.path in changes.paths for file in _files_of(node, reading)}
        owners = {owner for file in files if (owner := self._map_file_of(file)) is not None and owner != self._path}
        opened = [OpenedStoryMap(owner, self._session) for owner in sorted(owners)]
        return [each for each in opened if not each.refusal]

    def _map_file_of(self, file: Path) -> Path | None:
        """The Stories markdown file that writes file: itself for a markdown file, the story map of the drawing or
        thin slice beside it; none for any other file."""
        if file.name in THIN_SLICING_FILES:
            return StoryMapFiles(file.parent).nearest()
        markdown = file.with_suffix(".md")
        return markdown if markdown.is_file() and file.suffix in (".md", ".drawio") else None

    def _shown_with(self, changes: NodeChanges) -> StoryMap:
        """The map the graph holds of this file, with the changes another file's edit made to the nodes it writes."""
        shown = self.shown()
        changes.made_on(shown)
        return shown

    def _save_unsaved_identities(self) -> None:
        """Write in the file the identities its parts were shown with, by their marks alone, before the edit is saved
        on it, so the edit is written at the lines of the nodes it changed, each found by its identity."""
        marking = OpenedStoryMap(self._path, self._session)
        marking.shown()
        marking.save_identities()
        UNSAVED_IDENTITIES.forget(self._path)
        self._shown_text = self._text_now()
        self._shown_slice = self._slice_now()
        self._nodes_identified = marking._nodes_identified
        self._unsaved = False

    def save_identities(self) -> StoryMap:
        """Save the map last shown once its parts were given identities, writing nothing to its file but their identity
        marks: a save that would change another line of the file is refused, and the file left as it was, so showing
        a map, which gives its parts identities, never rewrites a file that is only being read."""
        self._identities_only = True
        try:
            return self.save()
        finally:
            self._identities_only = False

    def _refuse_when_changed_since_shown(self) -> None:
        """Refuse the edit when another call saved an edit to the file since this map was shown from it: the map does not
        hold that edit, so writing it would undo it."""
        if self._shown_text is not None and self._text_now() != self._shown_text:
            raise StoryMapChangedSinceShown(self._story_map, "save", f"another edit changed {self.file} since it was shown: show the map again and repeat the edit")

    def _slice_now(self) -> str | None:
        """The text of the thin slice beside the file now; none when it has none."""
        found = StoryMapFiles(self._path.parent).thin_slicing()
        return found.read_text(encoding="utf-8") if found is not None and found.is_file() else None

    def _slice_merged(self, path: Path, sliced: str) -> str:
        """The thin slice at path once the edit is written: sliced, when the file still holds the text the map was shown
        with; else the lines the edit changed merged into the file as another call left it (*MergedLineEdits*), so
        neither edit is lost. Refused when both changed the same lines."""
        now = path.read_text(encoding="utf-8") if path.is_file() else ""
        if self._shown_slice is None or now == self._shown_slice:
            return sliced
        merged = MergedLineEdits(self._shown_slice, sliced).applied_to(now)
        if merged is None:
            raise StoryMapEditRefused(self._story_map, "save", f"another edit changed {path.name} where this edit changes it: show the map again and repeat the edit")
        return merged

    def _text_now(self) -> str:
        """The file's text now; empty for a file not there."""
        return self._path.read_text(encoding="utf-8") if self._path.is_file() else ""

    def shown(self) -> StoryMap:
        """The map as the session's knowledge graph holds its file (*GraphStoryMap*), made current first, so the files
        changed since the graph read them, by an edit or by hand, are read again: what the Story UI shows, and what its
        tools edit and save. A file holding epic or story headings the map made from the graph does not, such as one
        changed by hand while another call held the graph, so the graph was read as last held, is read again on its own
        first, so an edit is made on the file as it is and keeps those headings. It is shown while no other call is
        saving the file (``MAP_FILE_EDITS``)."""
        # The story map's module imports this one, so the map made from the graph is imported when it is shown.
        from cdd_guidance.practices.stories.model.graph_story_map import GraphStoryMap

        with self._edits:
            self._session.session_graph.current_of(self._stories.key)
            shown = GraphStoryMap(self._stories.reading.story_tree, [self._path], self._session.checkout.root).story_map()
            if self._holds_unread_headings():
                self._session.session_graph.read_again([self._path])
                shown = GraphStoryMap(self._stories.reading.story_tree, [self._path], self._session.checkout.root).story_map()
            shown.opened = self
            self._story_map = shown
            self._nodes_identified = self._identifies_every_node()
            self._unsaved = self._give_unsaved_identities(shown)
            self._shown_text = self._text_now()
            self._shown_slice = self._slice_now()
            self._headed_shown = _headed_parts(shown)
            self._parts_shown = {part.read_path: said(part) for part in shown.written_parts if part.read_path}
            self._marks_shown = {part.read_path: part.identity for part in shown.written_parts if part.read_path and part.identity}
            self._names_shown = {part.identity: part.name for part in shown.written_parts if part.identity and part.semantic_type() in _HEADED_KINDS}
            return shown

    def _holds_unread_headings(self) -> bool:
        """Whether the file, a markdown story map, writes an epic or story heading at a line no node the knowledge graph
        read from it starts at, as a heading put in by hand while another call held the graph is."""
        if self.own_format != Format("markdown") or not is_story_map_file(self._path):
            return False
        file = self._file_in_graph
        read = {node.source.start_line for node in self._stories.reading.in_graph.nodes() if node.source is not None and node.source.file.replace("\\", "/") == file}
        return any(_EPIC_OR_STORY_HEADING.match(line) and at not in read for at, line in enumerate(self._text_now().splitlines(), start=1))

    @property
    def in_scope(self) -> set[str]:
        """The paths of the part of the map the session's ticket covers: each story it links and each epic above
        one, as the graph *Filter* keeps them on the session's knowledge graph as the map was shown, which is not made
        current again for it. Empty when the ticket links no story."""
        linked = self._session_story_identities
        if not linked:
            return set()
        wanted = Filter(self._session.graph, {"practice": self._stories.key, "types": list(_KINDS_BY_RECORDED_TYPE), "identities": linked})
        kept = [found.node for found in wanted.collect([self._stories.reading.in_graph.root]) if found.node is not None]
        return {node.path for story in kept if story.type == "Story" for node in self._with_epics_above(story) if node.path}

    def _with_epics_above(self, story: Node) -> list[Node]:
        """story and each node above it, up to its practice's root."""
        found = [story]
        while found[-1].parent is not None:
            found.append(found[-1].parent)
        return found

    @property
    def _session_story_identities(self) -> list[str]:
        """The identities of the stories the session's ticket links. A `Story:` heading of its idea file that carries no
        identity yet is linked first to the story of that name the session's knowledge graph holds, so from then on the
        ticket covers that story whatever it is renamed to."""
        idea = self._session.idea_file
        idea.link_stories({name: identity for (kind, name), identity in self._identities_held.items() if kind == "Story"})
        return idea.story_identities

    @property
    def _story_files(self) -> ProjectStoryFiles:
        """The Stories files of the session's project, which read the file as its format writes it."""
        return self._stories.story_files(self._session.checkout.root)

    def _written(self, edited: StoryMap, changes: NodeChanges, written: FilesWritten) -> None:
        """Write edited, the map this file holds once edited, to the file and the formats chosen beside it, and the
        increments of a story map to its thin slice, each through the Render action's write path (*RenderedFile*),
        which keeps what only the file held, except what it held of the nodes the edit removed. The map's own file is
        written as the map its format reads the file as says it once edited (*StoryMapAsRead*), so each part the edit
        left alone keeps the lines it was read with, and at the lines of the nodes it changed when the file does not read
        back exactly as its format writes it (*NodeLineEdits*). A drawing beside it that names a part otherwise than
        the map shown, edited in the drawing alone, is never drawn over."""
        # The map as read imports the story map's module, which imports this one.
        from cdd_guidance.practices.stories.model.story_map_as_read import StoryMapAsRead

        changes.made_on_increments(edited)
        read = self._stories.reading.maps_as_read.of(self._path, self._session.checkout.root)
        before = self._rendered(self.own_format, read).content
        taken = StoryMapAsRead(read).take(edited)
        written.save(self._path, self.own_format, Rendered(self.own_format, self._own_text(before, self._rendered(self.own_format, taken).content)), changes.marked)
        if taken.slicing is not None:
            sliced = taken.slicing.text(taken.increments)
            if sliced != taken.slicing.text_as_read and (taken.increments or taken.slicing.path.is_file()):
                written.save(taken.slicing.path, Format("markdown"), Rendered(Format("markdown"), self._slice_merged(taken.slicing.path, sliced)), as_read=True)
        if not self._identities_only:
            self._drawn(taken, changes, written)

    def _as_read(self, edited: StoryMap) -> StoryMap:
        """edited, as the map its format reads the file as says it once edited (*StoryMapAsRead*)."""
        # The map as read imports the story map's module, which imports this one.
        from cdd_guidance.practices.stories.model.story_map_as_read import StoryMapAsRead

        return StoryMapAsRead(self._stories.reading.maps_as_read.of(self._path, self._session.checkout.root)).take(edited)

    def _drawn(self, taken: StoryMap, changes: NodeChanges, written: FilesWritten) -> None:
        """Draw taken, the map edited as read, in each format chosen beside the file but its own, such as its drawio
        drawing; a drawing that names a part otherwise than the map shown, edited in the drawing alone, is never drawn
        over."""
        for chosen in self.fidelity.session_output.chosen_formats:
            format = Format(chosen)
            path = self._path.with_suffix(format.extension)
            if format == self.own_format:
                continue
            self._refuse_drawn_otherwise(path, format)
            rendered = self._rendered(format, taken, path)
            if isinstance(rendered.content, str) and rendered.content:
                written.save(path, format, rendered, changes.marked)

    def _own_text(self, before: str, own: str) -> str:
        """The file's text once the edit is written: own, the map as its format writes it once edited, when the file
        reads back exactly as its format wrote it before (before); else the file with the changed nodes' own lines
        written over (*NodeLineEdits*), or, for an edit that adds, moves or removes a node, its paragraphs merged in
        where the file holds them (*MergedLineEdits*). Refused, the file left as it was, when that would rewrite the file beyond the
        edit, drop headings the knowledge graph did not read, or, while only giving the map's parts identities, change
        anything but their marks."""
        text = self._text_now()
        edited = NodeLineEdits(before, own, self._lines_of_nodes()).applied_to(text) if self._nodes_identified else None
        if edited is None and before.strip() != text.strip():
            edited = MergedLineEdits(before, own).applied_to(text)
        if edited is None and before.strip() != text.strip():
            raise StoryMapEditRefused(self._story_map, "save", f"saving would rewrite {self.file} beyond the edit: the edit changes more than its nodes' own lines")
        written = edited if edited is not None else own
        self._refuse_lost_headings(text, written)
        if self._identities_only and _unmarked(written) != _unmarked(text):
            raise StoryMapEditRefused(self._story_map, "save", f"giving the map's parts identities would change {self.file} beyond its identity marks: the file is left as it was")
        return written

    def _refuse_drawn_otherwise(self, path: Path, format: Format) -> None:
        """Refuse the save when the drawing at path names an epic or story otherwise than the map shown from this file:
        a person renamed it in the drawing alone, and drawing the map over it would lose that edit. The person renders
        the drawing back to markdown first, which takes the drawing's edits."""
        if format.group != "diagram" or not path.is_file():
            return
        drawn = self._stories.formats.parse(format, path.read_text(encoding="utf-8"))
        named = [(part, self._names_shown[part.identity]) for part in drawn.written_parts if part.identity in self._names_shown and part.semantic_type() in _HEADED_KINDS]
        otherwise = [f"{shown} as {part.name}" for part, shown in named if part.name != shown]
        if otherwise:
            raise StoryMapEditRefused(self._story_map, "save", f"{path.name} names {', '.join(otherwise)}: render the drawing back to markdown first, which takes its edits, then repeat the edit")

    def _refuse_lost_headings(self, text: str, written: str) -> None:
        """Refuse the edit when written, the file as the save would write it, holds fewer epic and story headings than
        text, the file now, beyond those the edit removed: the knowledge graph did not read the others, so the map it
        shows does not hold them, and writing it would drop them from the file."""
        dropped = len(_EPIC_OR_STORY_HEADING.findall(text)) - len(_EPIC_OR_STORY_HEADING.findall(written))
        unread = dropped - (self._headed_shown - _headed_parts(self._story_map))
        if unread > 0:
            raise StoryMapEditRefused(self._story_map, "save", f"saving would drop {unread} epic and story headings {self.file} holds that the knowledge graph did not read: the file is left as it was")

    def _refuse_unless_read_back(self) -> None:
        """Refuse the edit when the session's knowledge graph does not read the file, once written, as holding the
        nodes of the map edited for it."""
        edited = self._story_map
        read, kept = self._nodes_held(self.shown()), self._nodes_held(edited)
        if read != kept:
            raise StoryMapEditRefused(edited, "save", f"{self.file} would not keep the edit: {self.own_format} does not read it back: {_first_difference(read, kept)}")

    def _give_unsaved_identities(self, shown: StoryMap) -> bool:
        """Give each part of the map shown that its file writes with no identity one, without saving it: the identity
        the session's graph holds for an epic or story of that name, else the one it was shown with before
        (``UNSAVED_IDENTITIES``); a part carrying the identity of a part above it is given one of its own. Whether any
        part was given one."""
        carried = {id(part) for part in shown.written_parts if part.identity}
        shown.take_identities(self._identities_held)
        for _, copy in shown.copied_identities:
            copy.identity = ""
            carried.discard(id(copy))
        UNSAVED_IDENTITIES.give(self._path, shown.written_parts)
        return any(id(part) not in carried for part in shown.written_parts)

    def _identifies_every_node(self) -> bool:
        """Whether every epic, story, scenario and step of the map shown carries an identity, so the knowledge graph
        names the line each is written at."""
        pending = list(self._story_map.epics)
        while pending:
            node = pending.pop()
            if not node.identity:
                return False
            pending.extend(node.parts)
        return True

    def _lines_of_nodes(self) -> dict[str, int]:
        """The line of the file each node the session's knowledge graph read from it is written at, by its identity."""
        self._session.session_graph.current_of(self._stories.key)
        reading = self._stories.reading
        file = Path(self._path).resolve().relative_to(Path(reading.in_graph.source_root).resolve()).as_posix()
        written = (node for node in reading.in_graph.nodes() if node.identity and node.source is not None)
        return {node.identity: node.source.start_line for node in written if node.source.file.replace("\\", "/") == file and node.source.start_line}

    def _rendered(self, format: Format, story_map: StoryMap, path: Path | None = None) -> Rendered:
        """story_map as format renders it, over the file at path as it is now, as the Render action renders a Stories
        file (*StoriesFormats*)."""
        target = path or self._path
        previous = target.read_text(encoding="utf-8") if target.is_file() else ""
        return self._stories.formats.render(RenderRequest(format, story_map, previous=previous))

    def _nodes_held(self, story_map: StoryMap) -> list[tuple]:
        """Every epic, story, scenario and step under story_map's epics, as its kind and name, in map order, then each
        increment with the stories it delivers and retires: what a file and its thin slice must read back as for an edit
        to be kept. An increment's stories are compared by name alone, in no order: a story moved on the map changes
        its place among its increment's stories in the map edited, while the thin slice keeps listing them in its own
        order, and no edit orders the stories of an increment."""
        held: list[tuple] = []
        pending = list(reversed(story_map.epics))
        while pending:
            node = pending.pop()
            held.append((node.semantic_type(), node.name))
            pending.extend(reversed(node.parts))
        for increment in story_map.increments:
            held.append((increment.semantic_type(), increment.name, sorted(story.name for story in increment.stories), sorted(story.name for story in increment.retires)))
        return held


def _files_of(node: Node, reading) -> list[str]:
    """The files the graph says node is written in, as the graph names them: the one it was read from, each other
    place, such as the drawing beside a story map, and each scenarios file that writes it under a heading of its own."""
    own = [node.source.file] if node.source is not None and node.source.file else []
    return [*own, *(place.file for place in [*node.other_places, *reading.headings_of(node)] if place.file)]


def _first_difference(read: list[tuple], kept: list[tuple]) -> str:
    """Where the nodes read back from a file first part from the nodes the edit holds, as the chat told of the refusal
    needs it to find the cause: the node at that place in each, or which list ends first."""
    for place, (read_node, kept_node) in enumerate(zip(read, kept)):
        if read_node != kept_node:
            return f"node {place + 1} reads back as {read_node} where the edit holds {kept_node}"
    return f"it reads back {len(read)} nodes where the edit holds {len(kept)}"


def _headed_names(story_map: StoryMap) -> list[tuple[str, str]]:
    """Every epic, sub-epic and story of story_map, the parts a heading of its file writes, as its kind and name, in
    map order."""
    held: list[tuple[str, str]] = []
    pending = list(reversed(story_map.epics))
    while pending:
        node = pending.pop()
        if node.semantic_type() in _HEADED_KINDS:
            held.append((node.semantic_type(), node.name))
        pending.extend(reversed(node.parts))
    return held


def _headed_parts(story_map: StoryMap) -> int:
    """How many epics, sub-epics and stories story_map holds: the parts a heading of its file writes."""
    count, pending = 0, list(story_map.epics)
    while pending:
        node = pending.pop()
        count += node.semantic_type() in _HEADED_KINDS
        pending.extend(node.parts)
    return count


def _unmarked(text: str) -> str:
    """text with no identity mark on any line, and no space at a line's end or the text's."""
    return "\n".join(IdentityMark(line).words.rstrip() for line in text.splitlines()).strip()


class UnopenedStoryMap:
    """Where a story map read any other way than through its tools was opened: nowhere. It names no file, covers no
    session's stories, keeps no increments, is shown as it was read, and refuses every save."""

    file = ""
    refusal = "it was opened from no file"
    keeps_increments = False

    def __init__(self, story_map: StoryMap) -> None:
        self._story_map = story_map

    @property
    def in_scope(self) -> set[str]:
        return set()

    def shown(self) -> StoryMap:
        return self._story_map

    def links_followed(self) -> LinksFollowed:
        """No graph reads a map opened from no file, so no link to it is followed: its save is refused."""
        return LinksFollowed(self._story_map, None)

    @property
    def identities_on_graph(self) -> dict[tuple, str]:
        """No graph reads a map opened from no file, so it knows no identity."""
        return {}

    def save(self) -> StoryMap:
        raise StoryMapEditRefused(self._story_map, "save", self.refusal)

    def save_moved(self, moved: StoryNode, before: StoryNode) -> StoryMap:
        raise StoryMapEditRefused(self._story_map, "save", self.refusal)

    def save_moved_under(self, moved: StoryNode, parent: StoryNode) -> StoryMap:
        raise StoryMapEditRefused(self._story_map, "save", self.refusal)

    def save_removed(self, removed: StoryNode) -> StoryMap:
        raise StoryMapEditRefused(self._story_map, "save", self.refusal)

    def save_sliced(self) -> StoryMap:
        raise StoryMapEditRefused(self._story_map, "save", self.refusal)

    def save_added(self, added: StoryNode, parent: StoryNode) -> StoryMap:
        raise StoryMapEditRefused(self._story_map, "save", self.refusal)

    def save_delivered(self, story: StoryNode, increment: Increment) -> StoryMap:
        raise StoryMapEditRefused(self._story_map, "save", self.refusal)

    def save_undelivered(self, story: StoryNode, increment: Increment) -> StoryMap:
        raise StoryMapEditRefused(self._story_map, "save", self.refusal)

    def save_example_written(self, example: StoryNode) -> StoryMap:
        raise StoryMapEditRefused(self._story_map, "save", self.refusal)

    def save_step_said(self, step: StoryNode) -> StoryMap:
        raise StoryMapEditRefused(self._story_map, "save", self.refusal)

    def save_continued(self, continued: StoryNode) -> StoryMap:
        raise StoryMapEditRefused(self._story_map, "save", self.refusal)

    def save_identities(self) -> StoryMap:
        raise StoryMapEditRefused(self._story_map, "save", self.refusal)
