"""StoryNamesInCode. How the story tests of one code format name the stories of a story map where they write no block of
a story: a shared story file (``*.story.shared.py``) names a story in the decorator of each of its scenarios,
``@shared_stories.scenario("Open Any Board", "Open a board")``. A story's rename writes each of those decorators, a new
scenario is put beside the story's last one, and a file still naming a story as the map did before a rename is put right
from the change log's renames, each joined by path, never by a hand edit (issue #231)."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Any, Iterable, Iterator

from harness.graph.file_lines import text_at
from harness.graph.location import Location
from harness.graph.node_lines import NodeLines
from harness.graph.persistent_node import OwnLinesNotWritten
from harness.markdown.format import Format

from cdd_guidance.practices.stories.model.python.replay_lists import listed_as
from cdd_guidance.practices.stories.model.story_map_files import is_screen_spec_file, story_tests_of
from cdd_guidance.practices.stories.model.story_test_blocks import StoryTestBlock

if TYPE_CHECKING:
    from harness.graph.change_log import ChangesSince, NodeChange
    from harness.graph.graph import Graph, Node
    from harness.guidance.guidance import PracticeGuidance

    from cdd_guidance.practices.stories.model.python.replay_lists import ReplayLists
    from cdd_guidance.practices.stories.model.story_map import Scenario, Story, StoryNode


@dataclass(frozen=True)
class LeftStoryName:
    """A story the story tests of a format still name as the map did before a rename: the path that name gives it,
    the map's node of the story, at the path the renames the change log keeps since then give it, and the story tests
    naming it so, each from the source root."""

    old_path: str
    story: Node
    files: tuple[str, ...]


class StoryNamedAsBefore(OwnLinesNotWritten):
    """An edit of a story, or of a node under it, that a story test still names as the map did before the story's
    rename: nothing is found there under the new name, so the edit waits in the change log rather than pass unwritten,
    until ``graph.synch`` writes the new name there."""

    def __init__(self, node: StoryNode, edit: str, file: str, left: LeftStoryName, old_name: str) -> None:
        Exception.__init__(self, f"{file} still names {left.story.path} as {old_name}, its name before a rename, so the {edit} of {node.name} has nothing to find there: graph.synch writes the new name in it, then this change")
        self.node, self.edit, self.file, self.line = node, edit, file, None


class TierNotFound(LookupError):
    """No spec file of the tier asked for replays the shared story file that holds the scenario to leave out of it."""

    def __init__(self, file: str, tier: str, beside: list[str]) -> None:
        super().__init__(f"no {tier} tier spec file replays {file}; the spec files beside it that replay it are {', '.join(beside) or 'none'}")
        self.file, self.tier = file, tier


class StoryNamesInCode:
    """*StoryNamesInCode* is how the story tests of one code format name the stories a practice's graph holds where a
    story has no block there: the blocks of its scenarios that name it themselves (``story_named_in``), as the format's
    kind of scenario reads them; and, for a story test left with a story's name from before a rename, the story's own
    block too, which the graph then holds at the path the old name gives."""

    def __init__(self, graph: Graph, practice: PracticeGuidance, format: str) -> None:
        self._graph = graph
        self._practice = practice
        self._format = format
        # Every change the log keeps, with the last position it was read at (``_changes``).
        self._changes_read: tuple[int, ChangesSince] | None = None

    def named(self, path: str, name: str) -> bool:
        """Name the story at path name in the block of each of its scenarios that names it, each rendered through the
        format's adapter, and in each browser story test's describe that holds them; whether each was written. A story
        whose scenarios name it nowhere has nothing to write."""
        return self._named_on_screen(path, name) and all([self._scenario_of(block).rendered_on(block.node, block.at, "story_renamed", {"name": name}) for block in self._naming(path)])

    def files_naming(self, path: str) -> list[str]:
        """Each story test, named from the source root, whose scenarios of the story at path name the story."""
        return list(dict.fromkeys(block.file for block in self._naming(path)))

    def _named_on_screen(self, path: str, name: str) -> bool:
        """Name the story at path name in each browser story test that holds its scenarios; whether each was written."""
        renamed = {}
        for file, lines in self._on_screen(path).items():
            text = "".join(self._graph.file_texts.of(self._root / file))
            renamed[file] = self._practice.formats.adapter_class(self._format)().story_file(file, text).story_renamed(lines, name)
        if None in renamed.values():
            return False
        for file, text in renamed.items():
            self._file_written(self._root / file, text)
        return True

    def browser_tests_of(self, path: str) -> list[str]:
        """Each browser story test, named from the source root, that holds a scenario of the story at path."""
        return list(self._on_screen(path))

    def lines_on_screen(self, path: str) -> dict[str, set[int]]:
        """Each browser story test, named from the source root, that holds a scenario of the story at path, with the line
        of each scenario there: the lines of the describe that holds them are the story's there."""
        return self._on_screen(path)

    def _on_screen(self, path: str) -> dict[str, set[int]]:
        """Each browser story test that holds scenarios of the story at path, with the line of each. The graph places
        the scenarios there and not the story, whose describe is the one they stand in."""
        held: dict[str, set[int]] = {}
        for block in self._scenario_blocks(path):
            if is_screen_spec_file(block.file):
                held.setdefault(block.file, set()).add(block.line)
        return held

    def last_naming(self, path: str, but: str) -> list[StoryTestBlock]:
        """The last block in each story test of a scenario of the story at path that names the story itself: what a new
        scenario of the story, at but, goes after there. None in a story test that writes a block of the story."""
        last: dict[str, StoryTestBlock] = {}
        for block in sorted(self._naming(path), key=lambda block: block.line):
            if block.path != but:
                last[block.file] = block
        return list(last.values())

    def last_beside(self, story: Story) -> list[StoryTestBlock]:
        """What the first scenario of story goes after, in a story test that names the other stories of its file and not
        story: the last block of the nearest story before it that one names, else of the nearest after it; none when no
        story test names any of them."""
        held = story.parent.holding(story) if story.parent is not None else []
        at = next((number for number, each in enumerate(held) if each is story), 0)
        for other in (*reversed(held[:at]), *held[at + 1:]):
            if last := self.last_naming(other.read_path, ""):
                return last[:1]
        return []

    def scenario_put(self, scenario: Scenario, story: str, block: StoryTestBlock) -> Location:
        """Put scenario, of the story called story, in beside block, the last of its story's in a story test or of the
        story before it, written as that block's own scenario is (``block_beside``); where it is written."""
        written = self._written(self._scenario_of(block), block.node)
        return block.put_beside(written.block_beside(block.text, scenario, story, self._writing))

    def replayed_as(self, file: str, old: str, new: str) -> None:
        """Have every list beside file, a story test named from the source root, that names the scenario at the path
        old so another file runs it (``replay_lists_beside``), name it at the path new, or name it no more for an empty
        new, before the scenario itself is written so: a list naming a scenario the shared file no longer holds stops
        the whole file it is in from loading. Each list names a scenario by its story's part and its own (``listed_as``),
        so a scenario of the same name under another story keeps its place in the list."""
        old, new = listed_as(old), listed_as(new) if new else ""
        for path, lists in self._replay_lists_beside(file).items():
            if old not in lists.paths:
                continue
            text = lists.renamed(old, new) if new else lists.without(old)
            if text != lists.text:
                self._file_written(path, text)

    def story_replayed_as(self, file: str, old: str, new: str) -> None:
        """Have every list beside file, a story test named from the source root, name the scenarios of the story whose
        path ends in old under the story whose path ends in new, the story renamed."""
        old, new = old.rpartition("/")[2], new.rpartition("/")[2]
        for path, lists in self._replay_lists_beside(file).items():
            text = lists.story_renamed(old, new)
            if text != lists.text:
                self._file_written(path, text)

    def left_out_of_tier(self, file: str, tier: str, scenario: str, reason: str) -> str:
        """Write in the spec file of tier beside file, the shared story file that holds the scenario at the path
        scenario, that the tier leaves it out for reason (*ReplayLists* ``left_out_as``); the spec file, named from the
        source root. Refused (*TierNotFound*) when no spec file of that tier replays file."""
        lists = self._replay_lists_beside(file)
        tiers = {path: each for path, each in lists.items() if path.name.endswith(f".story.{tier}.spec.py") and each.replays}
        if not tiers:
            raise TierNotFound(file, tier, sorted(path.name for path in lists))
        path, each = next(iter(tiers.items()))
        self._file_written(path, each.left_out_as(listed_as(scenario), reason))
        return path.relative_to(self._root).as_posix()

    def _replay_lists_beside(self, file: str) -> "dict[Path, ReplayLists]":
        """The lists of each file beside file, a story test named from the source root, that replays it on a tier."""
        texts = self._graph.file_texts
        adapter = self._practice.formats.adapter_class(self._format)
        return adapter.replay_lists_beside(self._root / file, lambda path: "".join(texts.of(path)))

    def _file_written(self, path: Path, text: str) -> None:
        """Write text as the whole file at path, the nodes each practice read from it moved with their lines."""
        for practice in self._graph.practices.opened.values():
            in_graph = practice.reading.in_graph
            if in_graph is None or not in_graph.source_root or not path.is_relative_to(Path(in_graph.source_root).resolve()):
                continue
            named = path.relative_to(Path(in_graph.source_root).resolve()).as_posix()
            if nodes := in_graph.naming_lines_of(named):
                NodeLines(nodes[0], self._graph.file_texts, Location(named, 1, 1)).rewrite_file(text)
                return
        self._graph.file_texts.write(path, text.splitlines(keepends=True))

    def refuse_left(self, node: StoryNode, edit: str) -> None:
        """Refuse edit of node (*StoryNamedAsBefore*) when a story test still names its story, or node itself, as the map
        did before a rename."""
        for left in self._left_over(node):
            raise StoryNamedAsBefore(node, edit, left.files[0], left, self._story_at(left.old_path).name)

    def left_over_written(self, node: StoryNode) -> None:
        """Write the name the story node is, or lies under, has now in each story test that still names it as before a
        rename, and read those again, so each scenario is held under its story: what a change replayed from the change
        log needs on a graph that read the story tests with the old name in them."""
        for left in self._left_over(node):
            self._left_named(left)
            self._graph.reads.refresh(self._on_disk(left.files), checks=False)

    def scenario_left_at(self, scenario: Scenario, old: str) -> str:
        """The path the story tests hold scenario at while they still call it as before its rename: the one its name then, in
        kebab case, old, gives it under its story, or under a path the story held before a rename or a move that its
        files have not followed yet (``ChangeLog.former_paths``). Empty when none does, or when a scenarios file holds
        another scenario there."""
        story = scenario.read_path.rpartition("/")[0]
        paths = [f"{each}/{old}" for each in (story, *self._graph.changes.former_paths(self._practice.key, story))]
        return next((path for path in paths if self._only_in_code(path)), "")

    def _only_in_code(self, path: str) -> bool:
        """Whether a story test of the format holds a scenario at path and no scenarios file does."""
        held = [node for node in self._practice.reading.in_graph.nodes_at_path(path) if node.type == "Scenario"]
        return any(self._format in node.places and node.places[self._format].line for node in held) and not any("markdown" in node.places for node in held)

    def _left_over(self, node: StoryNode) -> list[LeftStoryName]:
        """The story node is, or lies under, under each name it had before a rename that a story test still gives it."""
        path = node.read_path
        return [left for left in self._left() if path == left.story.path or path.startswith(f"{left.story.path}/")]

    def _left_named(self, left: LeftStoryName) -> None:
        """Name left's story as its map does now in each story test that names it as before: in the story's own block
        there, and in the block of each scenario that names the story itself."""
        # The story map's module imports this one.
        from cdd_guidance.practices.stories.model.story_map import Story

        for node, place in self._own_blocks(left.old_path):
            Story(node.name).rendered_on(node, place, "rename", {"name": left.story.name})
        self.named(left.old_path, left.story.name)

    def left_written(self, renames: list[NodeChange]) -> Iterator[list[str]]:
        """Write the name each story has on its map in each story test that still names it as before one of renames,
        answering the story tests the graph reads again before the next write, so each scenario is held under its story:
        the caller reads them with the turn edits take let go of (*GraphSynch*), so the stories left are found again
        after each read. A story test the graph read before the rename holds the old name only in its text, so one whose
        text still quotes a story's old name is read again first."""
        yield self._on_disk(self._quoting_old_names(renames))
        written: set[str] = set()
        read_again: set[str] = set()
        while left := next((each for each in self._left() if each.old_path not in written), None):
            # Read again first where changed by hand since, so the edit is kept and written on.
            changed = [file for file in self._changed_since_read(left.files) if file not in read_again]
            if changed:
                read_again.update(changed)
                yield self._on_disk(changed)
                continue
            self._left_named(left)
            written.add(left.old_path)
            yield self._on_disk(left.files)

    def _quoting_old_names(self, renames: list[NodeChange]) -> list[str]:
        """Each story test, in the folder a renamed story's old path or its sub-epic's names, with a line that opens the
        story, or a scenario that names it (``story_named_in``), by its old name, and which the graph holds nothing of at
        that path. A text that only quotes the old name elsewhere, as a comment does, is not read again."""
        root = self._root
        found: dict[str, None] = {}
        scenario, story, adapter = self._adapter_scenario(""), self._adapter_story(""), self._practice.formats.adapter_class(self._format)
        for change in renames:
            folder = story_tests_of(root / change.file)
            if folder is None or self._files_left(change.node_path) or self._now(change.node_path) is None:
                continue
            quoted = self._writing.quoted(change.node_name)
            for held_in in (folder / change.node_path.rpartition("/")[0], folder / change.node_path):
                for file in sorted(held_in.glob(f"*{Format(self._format).extension}")):
                    text = text_at(file, errors="replace")
                    lines = [line for line in text.splitlines() if quoted in line]
                    opened = [read.name for line in lines if (read := story.span_read([line], adapter)) is not None]
                    if change.node_name in opened or any(scenario.story_named_in([line]) == change.node_name for line in lines):
                        found[file.resolve().relative_to(root).as_posix()] = None
        return list(found)

    def _changed_since_read(self, files: Iterable[str]) -> list[str]:
        """Those of files the graph does not know to hold as they are on disk, since reading one again, which reads the
        practice's links to it again, takes seconds on a large map."""
        manifest = self._graph.manifest
        return [file for file in files if manifest is None or not manifest.file_key.keeps_as_is(self._root / file)]

    def _left(self) -> list[LeftStoryName]:
        """Each story the graph holds in story tests of the format alone, at a path the change log's renames have since
        taken its map's story away from, with that story where it stands now. A path a story of the map stands at again
        is that story's, and so is the story test."""
        in_graph = self._practice.reading.in_graph
        in_code = {node.path for node in in_graph.nodes("Story") if self._format in node.places}
        in_code |= {node.path.rpartition("/")[0] for node in in_graph.nodes("Scenario") if self._format in node.places and is_screen_spec_file(node.places[self._format].file)}
        left = [(path, self._now(path)) for path in sorted(in_code) if self._in_markdown(path) is None]
        named = [(path, story, self._files_left(path)) for path, story in left if story is not None]
        return [LeftStoryName(path, story, files) for path, story, files in named if files]

    def _files_left(self, path: str) -> tuple[str, ...]:
        """Each story test, named from the source root, that names the story at path: in the story's own block, or in
        the block of one of its scenarios."""
        own = [place.file for _, place in self._own_blocks(path)]
        return tuple(dict.fromkeys([*own, *self.files_naming(path), *self.browser_tests_of(path)]))

    def _own_blocks(self, path: str) -> list[tuple[Node, Location]]:
        """The story at path beside each place a story test writes a block of it at: where the graph places it, and each
        heading it has in another story test, as when its own and the one its sub-epic's tiers share both write it."""
        stories = self._stories_at(path)
        placed = [(node, node.places[self._format]) for node in stories if self._format in node.places and node.places[self._format].line]
        headed = [(node, place) for node in stories for place in self._practice.reading.headings_of(node) if Format.from_extension(Path(place.file).suffix).name == self._format]
        return [*placed, *headed]

    def _now(self, path: str) -> Node | None:
        """The map's node of the story once at path, where the change log's renames and moves since have taken it under
        another name; none for a story no change renamed, or one no longer on the map. The story is followed from each
        path it held before as well (``_held_before``), since a rename of an epic moves its folder as it is made, before
        a story's rename waiting for the format is written in the story tests there (card 8f4edbaff87d)."""
        if self._in_markdown(path) is not None:
            return None
        name = path.rpartition("/")[2]
        for held in self._held_before(path):
            now = self._changes.path_of(held)
            if now is not None and now.rpartition("/")[2] != name:
                return self._in_markdown(now)
        return None

    def _held_before(self, path: str) -> list[str]:
        """path, then each path the story at path held before the renames and moves the change log keeps
        (``ChangeLog.former_paths``). A story test whose folder a rename of an epic moved, while its own text still names
        that epic by its old name, puts the story under the epic's old name inside the folder of its new one, as
        ``show-boards/see-boards/open-boards/open-any-board``: that path is also followed as the epic's old path with
        what lies under it, ``show-boards/open-boards/open-any-board``, which no change gave it otherwise."""
        former = self._graph.changes.former_paths
        held = [path, *former(self._practice.key, path)]
        parts = path.split("/")
        for end in range(1, len(parts) - 1):
            for was in former(self._practice.key, "/".join(parts[:end])):
                if was.rpartition("/")[2] == parts[end]:
                    held.append("/".join([was, *parts[end + 1:]]))
        return held

    def _in_markdown(self, path: str) -> Node | None:
        """The node of the story at path that a story map or a scenarios file writes; none when neither does."""
        return next((node for node in self._stories_at(path) if "markdown" in node.places), None)

    def _story_at(self, path: str) -> Node:
        return next(iter(self._stories_at(path)))

    def _stories_at(self, path: str) -> Iterable[Node]:
        return [node for node in self._practice.reading.in_graph.nodes_at_path(path) if node.type == "Story"]

    def _naming(self, path: str) -> list[StoryTestBlock]:
        """The block of each scenario directly under the story at path, in each story test, that names the story."""
        return [block for block in self._scenario_blocks(path) if self._written(self._scenario_of(block), block.node).story_named_in(block.text)]

    def _scenario_blocks(self, path: str) -> list[StoryTestBlock]:
        """The block of each scenario directly under the story at path, in each story test."""
        in_graph, texts = self._practice.reading.in_graph, self._graph.file_texts
        scenarios = [node for node in in_graph.nodes("Scenario") if node.path.rpartition("/")[0] == path]
        placed = [node for node in scenarios if node.places.get(self._format) is not None and node.places[self._format].line]
        again = [(node, place.file) for node in scenarios for place in self._practice.reading.written_again_at(node, self._format)]
        return [*(StoryTestBlock(node, texts, self._format, self._writing) for node in placed), *(StoryTestBlock(node, texts, self._format, self._writing, again_in=file) for node, file in again)]

    def _scenario_of(self, block: StoryTestBlock) -> Scenario:
        """The scenario block writes, as the story map's kind of node, which renders its edits."""
        # The story map's module imports this one.
        from cdd_guidance.practices.stories.model.story_map import Scenario

        return Scenario(block.node.name)

    def _written(self, scenario: Scenario, node: Node) -> Any:
        """scenario as the format's adapter writes it, standing on node."""
        return self._adapter_scenario(scenario.name).standing_on(node)

    def _adapter_scenario(self, name: str) -> Any:
        """A scenario called name as the format's adapter writes one, standing on no node."""
        # The story map's module imports this one.
        from cdd_guidance.practices.stories.model.story_map import Scenario

        return Scenario.kind_written_by(self._practice.formats.adapter_class(self._format)).named(name)

    def _adapter_story(self, name: str) -> Any:
        """A story called name as the format's adapter writes one, standing on no node."""
        # The story map's module imports this one.
        from cdd_guidance.practices.stories.model.story_map import Story

        return Story.kind_written_by(self._practice.formats.adapter_class(self._format)).named(name)

    def _on_disk(self, files: Iterable[str]) -> list[str]:
        """The whole path of each of files, named from the source root."""
        return [str(self._root / file) for file in sorted(files)]

    @property
    def _changes(self) -> ChangesSince:
        """Every change the log keeps, read once for every path followed through them while no edit adds one."""
        last = self._graph.changes.last_position
        if self._changes_read is None or self._changes_read[0] != last:
            self._changes_read = last, self._graph.changes.changes_since(0)
        return self._changes_read[1]

    @property
    def _writing(self) -> Any:
        return self._practice.formats.adapter_class(self._format)().writing

    @property
    def _root(self) -> Path:
        return Path(self._practice.reading.in_graph.source_root).resolve()
