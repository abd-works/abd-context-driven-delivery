"""The file a story map was opened from in a session, and how an edit writes the map back: its own file, then each
format chosen for the fidelity that declares the file, beside it."""

from __future__ import annotations

import re
import threading
from pathlib import Path
from typing import TYPE_CHECKING

from harness.graph.node_filter import Filter
from harness.guidance.practice_formats import RenderRequest
from harness.markdown.format import Format
from harness.markdown.identity_mark import IdentityMark

from cdd_guidance.practices.stories.model.node_line_edits import NodeLineEdits
from cdd_guidance.practices.stories.model.story_map_files import is_story_map_file

if TYPE_CHECKING:
    from harness.graph.graph import Node
    from harness.guidance.guidance import FidelityGuidance
    from space.session.session import Session

    from cdd_guidance.practices.stories.model.project_story_files import ProjectStoryFiles
    from cdd_guidance.practices.stories.model.story_map import StoryMap, StoryNode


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


class MapFileEdits:
    """One lock for each story map file this process edits, so two calls on one file, the Story UI's and an agent's,
    take turns: a call shows the map, then saves its edit, and no other call reads the file while it is half written or
    writes it between the two. The lock is reentrant, since a save shows the map again as it ends."""

    def __init__(self) -> None:
        self._guard = threading.Lock()
        self._locks: dict[Path, threading.RLock] = {}

    def of(self, path: Path) -> threading.RLock:
        """The lock of the file at path, made the first time it is asked for."""
        with self._guard:
            return self._locks.setdefault(path, threading.RLock())


# The locks of every story map file this process edits, shared by every call that opens one.
MAP_FILE_EDITS = MapFileEdits()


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
        # How many epics and stories the map last shown held, so a save can tell the headings an edit removed from
        # those the knowledge graph did not read.
        self._headed_shown = 0
        # Whether the save under way only gives the map's parts identities, which changes the file by its marks alone.
        self._identities_only = False
        self._edits = MAP_FILE_EDITS.of(self._path)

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
        placed = self._placed_at
        return next(fidelity for fidelity in self._stories.fidelities if fidelity.name == placed or fidelity.declared.includes(self.file) or self._lists(fidelity))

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
        self._session.session_graph.current()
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
        """Write the map last shown, as edited since, to its file and the formats chosen beside it, then answer the map
        as the session's knowledge graph now holds it (``shown``). An edit its file cannot take is refused with
        StoryMapEditRefused, and its file is left as it was; so is an edit made on a map shown before another call saved
        its own edit to the file, which the map does not hold, and an edit on a map two of whose parts carry one identity
        (``StoryMap.refuse_copied_identities``). Saves of one file take turns (``MAP_FILE_EDITS``)."""
        if self.refusal:
            raise StoryMapEditRefused(self._story_map, "save", self.refusal)
        with self._edits:
            self._refuse_when_changed_since_shown()
            if not self._identities_only:
                self._story_map.refuse_copied_identities("save")
            self._write_formats()
            return self.shown()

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
            raise StoryMapEditRefused(self._story_map, "save", f"another edit changed {self.file} since it was shown: show the map again and repeat the edit")

    def _text_now(self) -> str:
        """The file's text now; empty for a file not there."""
        return self._path.read_text(encoding="utf-8") if self._path.is_file() else ""

    def shown(self) -> StoryMap:
        """The map as the session's knowledge graph holds its file (*GraphStoryMap*), made current first, so the files
        changed since the graph read them, by an edit or by hand, are read again: what the Story UI shows, and what its
        tools edit and save. It is shown while no other call is saving the file (``MAP_FILE_EDITS``)."""
        # The story map's module imports this one, so the map made from the graph is imported when it is shown.
        from cdd_guidance.practices.stories.model.graph_story_map import GraphStoryMap

        with self._edits:
            self._session.session_graph.current()
            shown = GraphStoryMap(self._stories.reading.story_tree, [self._path], self._session.checkout.root).story_map()
            shown.opened = self
            self._story_map = shown
            self._nodes_identified = self._identifies_every_node()
            self._shown_text = self._text_now()
            self._headed_shown = _headed_parts(shown)
            return shown

    @property
    def in_scope(self) -> set[str]:
        """The identities of the part of the map the session's ticket covers: each story it links and each epic above
        one, as the graph *Filter* keeps them on the session's knowledge graph as the map was shown, which is not made
        current again for it. Empty when the ticket links no story."""
        linked = self._session_story_identities
        if not linked:
            return set()
        wanted = Filter(self._session.graph, {"practice": self._stories.key, "types": list(_KINDS_BY_RECORDED_TYPE), "identities": linked})
        kept = [found.node for found in wanted.collect([self._stories.reading.in_graph.root]) if found.node is not None]
        return {node.identity for story in kept if story.type == "Story" for node in self._with_epics_above(story) if node.identity}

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

    def _write_formats(self) -> list[Path]:
        """Write the edited map to its own file, as the map its format reads the file as says it once edited; then the
        thin slice beside a story map, and each other format chosen for its fidelity, beside it with that format's
        extension. An edit the file does not read back, such as a scenario on a story map, is undone and refused before
        anything else is written."""
        # The map as read imports the story map's module, which imports this one.
        from cdd_guidance.practices.stories.model.story_map_as_read import StoryMapAsRead

        read = self._stories.reading.maps_as_read.of(self._path, self._session.checkout.root)
        before = self._rendered(self.own_format, read)
        edited = StoryMapAsRead(read).take(self._story_map)
        written = [self._write_own(before, self._rendered(self.own_format, edited))]
        if edited.slicing is not None:
            written += edited.slicing.write(edited.increments)
        for chosen in self.fidelity.session_output.chosen_formats:
            if Format(chosen) != self.own_format:
                written.extend(self._write_beside(Format(chosen), edited))
        return written

    def _write_own(self, before: str, own: str) -> Path:
        """Write own, the map as its own format writes it after the edit, to the map's file: at the lines of the nodes
        the edit changed, which the session's knowledge graph gives each node (*NodeLineEdits*), so every other line
        stays as it is; else, for a file that reads back as its format wrote the map before the edit (before), as a
        whole. An edit neither way can save, or that the file does not read back, is refused, and the file is left as
        it was."""
        text = self._path.read_text(encoding="utf-8")
        edited = NodeLineEdits(before, own, self._lines_of_nodes()).applied_to(text) if self._nodes_identified else None
        if edited is None and before.strip() != text.strip():
            raise StoryMapEditRefused(self._story_map, "save", f"saving would rewrite {self.file} beyond the edit: the edit changes more than its nodes' own lines")
        written = edited if edited is not None else own
        self._refuse_lost_headings(text, written)
        if self._identities_only and _unmarked(written) != _unmarked(text):
            raise StoryMapEditRefused(self._story_map, "save", f"giving the map's parts identities would change {self.file} beyond its identity marks: the file is left as it was")
        self._path.write_text(written, encoding="utf-8")
        self._reads_back(text)
        return self._path

    def _refuse_lost_headings(self, text: str, written: str) -> None:
        """Refuse the edit when written, the file as the save would write it, holds fewer epic and story headings than
        text, the file now, beyond those the edit removed: the knowledge graph did not read the others, so the map it
        shows does not hold them, and writing it would drop them from the file."""
        dropped = len(_EPIC_OR_STORY_HEADING.findall(text)) - len(_EPIC_OR_STORY_HEADING.findall(written))
        unread = dropped - (self._headed_shown - _headed_parts(self._story_map))
        if unread > 0:
            raise StoryMapEditRefused(self._story_map, "save", f"saving would drop {unread} epic and story headings {self.file} holds that the knowledge graph did not read: the file is left as it was")

    def _reads_back(self, text: str) -> None:
        """Refuse the edit, putting text, the file before it, back, when the session's knowledge graph does not read the
        file as holding the edited map's nodes."""
        edited = self._story_map
        if self._nodes_held(self.shown()) == self._nodes_held(edited):
            return
        self._path.write_text(text, encoding="utf-8")
        self.shown()
        raise StoryMapEditRefused(edited, "save", f"{self.file} would not keep the edit: {self.own_format} does not read it back")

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
        self._session.session_graph.current()
        reading = self._stories.reading
        file = Path(self._path).resolve().relative_to(Path(reading.in_graph.source_root).resolve()).as_posix()
        written = (node for node in reading.in_graph.nodes() if node.identity and node.source is not None)
        return {node.identity: node.source.start_line for node in written if node.source.file.replace("\\", "/") == file and node.source.start_line}

    def _write_beside(self, format: Format, story_map: StoryMap) -> list[Path]:
        """The file format writes story_map to beside the map, with its extension; none for a format that writes no one
        text here, such as code, which writes a file for each piece of the map, so no empty file is left beside the
        map."""
        path = self._path.with_suffix(format.extension)
        text = self._rendered(format, story_map, path)
        if not text:
            return []
        path.write_text(text, encoding="utf-8")
        return [path]

    def _rendered(self, format: Format, story_map: StoryMap, path: Path | None = None) -> str:
        """story_map as format writes it, over the file at path as it is now; a format that writes several files, as
        code does, writes none here, so its text reads back as nothing."""
        target = path or self._path
        previous = target.read_text(encoding="utf-8") if target.is_file() else ""
        content = self._stories.formats.render(RenderRequest(format, story_map, previous=previous)).content
        return content if isinstance(content, str) else ""

    def _nodes_held(self, story_map: StoryMap) -> list[tuple]:
        """Every epic, story, scenario and step under story_map's epics, as its kind and name, in map order: what a
        file must read back as for an edit to be kept."""
        held: list[tuple] = []
        pending = list(reversed(story_map.epics))
        while pending:
            node = pending.pop()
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

    @property
    def identities_on_graph(self) -> dict[tuple, str]:
        """No graph reads a map opened from no file, so it knows no identity."""
        return {}

    def save(self) -> StoryMap:
        raise StoryMapEditRefused(self._story_map, "save", self.refusal)

    def save_identities(self) -> StoryMap:
        raise StoryMapEditRefused(self._story_map, "save", self.refusal)
