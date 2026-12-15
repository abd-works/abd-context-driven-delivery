"""How a story map writes itself onto the practice that holds Stories in a graph.

Each story object is its own graph node: the epic, story, background, scenario, step, and example the map read are
added to the graph as they are, each by its own ``record``, so rules read the scenario, its steps, and its story
straight from them. A node keeps as its own facts only what the object does not know, such as the exports of the file
its story was read from. Where each node sits is read from the files the map was read from (its *StorySources*), which
the map keeps; nothing is read from disk again.
"""

from __future__ import annotations

import re
from functools import cached_property
from typing import TYPE_CHECKING, Callable, Iterator, NamedTuple, Optional
from pathlib import Path, PurePosixPath

from harness.graph.file_lines import FileLines
from harness.graph.file_node import FILE_NODE_TYPE, HOLDS
from harness.graph.graph import Node, Source, as_code_writes
from harness.graph.location import Location

from cdd_guidance.practices.stories.model.story_map_files import THIN_SLICING_FILES, StoryMapFiles, is_story_map_file, source_at

if TYPE_CHECKING:
    from harness.graph.graph import PracticeNodes, Source
    from harness.graph.model_node import ModelChildren
    from harness.guidance.guidance import PracticeGuidance

    from cdd_guidance.practices.stories.model.story_map import Background, Epic, Example, Scenario, Step, Story, StoryMap, StoryNode

_EPIC_TYPES = ("Epic", "SubEpic")
# The kinds of node a step is recorded as, by its phase.
_STEP_TYPES = ("Step", "Given", "When", "Then")
# The fact a node keeps of each heading it is written under (``story_map.HEADED_IN_FACT``, which imports this module).
_HEADED_IN_FACT = "headed_in"
# The facts the TDD supplement gives a story from the steps its scenarios hold: the tier it is tested at, and what its
# tests cross for real and what they stub.
FACTS_OF_A_TESTED_STORY = ("tier", "real_resources", "stubbed_boundaries")
# The drawings a story map or thin slice is rendered to beside its markdown, which draw the nodes the markdown holds.
_DRAWING_SUFFIXES = (".drawio", ".whiteboard")
_EXPORT_CONST = re.compile(r"export const (\w+)")
_DOMAIN_CLASS = re.compile(r"\bclass\s+([A-Z]\w*)\b")
_NAMED_IMPORT = re.compile(r"import\s*(?:type\s*)?\{(?P<names>[^}]+)\}\s*from\s*['\"](?P<module>[^'\"]+)['\"]")
# Python `from .examples.customers_examples import valid_customer, (a as b)`.
_PYTHON_FROM_IMPORT = re.compile(r"^\s*from\s+(?P<module>\.*[\w.]*)\s+import\s+(?P<names>\([^)]*\)|[^#\r\n]+)", re.M)

# What each language declares an example as, by the suffix of the file: a TypeScript or JavaScript function or constant,
# a Python module-level function or constant.
_SCRIPT_DECLARATION = re.compile(r"\bfunction\s+([\w$]+)\b|\b(?:const|let|var)\s+([\w$]+)\s*[:=]")
_EXAMPLE_DECLARATIONS = {
    ".ts": _SCRIPT_DECLARATION,
    ".tsx": _SCRIPT_DECLARATION,
    ".js": _SCRIPT_DECLARATION,
    ".jsx": _SCRIPT_DECLARATION,
    ".mjs": _SCRIPT_DECLARATION,
    ".py": re.compile(r"^(?:async\s+)?def\s+(\w+)|^([A-Za-z_]\w*)\s*(?::[^=\n]+)?=(?!=)", re.M),
}
_MEMBER_READ = re.compile(r"\.(\w+)")

_EVIDENCE_LINE = re.compile(r"\*\s*Evidence:\s*([A-Za-z][A-Za-z ,-]*)")

def imported_modules_of(node: Node) -> dict[str, str]:
    """The modules node's story test imports, by the name each is imported as, as its file's read keeps them; none when
    the nearest node keeping ``imported_modules`` keeps it otherwise, such as a Clean Engineering module above a story
    test in the graph, which keeps the paths of the modules it imports as a list."""
    imported = node.get_fact("imported_modules")
    return imported if isinstance(imported, dict) else {}


def example_source_file(story_test: str, imported_modules: dict[str, str], name: str) -> str:
    """The file the example called name comes from, named from the project like story_test: the module story_test
    imports it from, with story_test's own extension and, for a relative import, resolved against story_test's folder;
    else story_test itself, which declares the example."""
    module = imported_modules.get(name)
    if module is None:
        return story_test
    suffix = PurePosixPath(story_test).suffix
    if not module.startswith("."):
        return _module_file(module, suffix)
    parts: list[str] = list(PurePosixPath(story_test).parent.parts)
    for part in PurePosixPath(module).parts:
        if part == "..":
            parts = parts[:-1]
        elif part != ".":
            parts.append(part)
    return _module_file("/".join(parts), suffix)


def _module_file(module: str, suffix: str) -> str:
    """The file a module's path names: the path with suffix, unless the import already writes it, as a JavaScript
    module's import does (``./order.examples.js``)."""
    return module if module.endswith(suffix) else module + suffix


def imported_files(file: str, imported_modules: dict[str, str]) -> list[str]:
    """The files the code file at file can import its names from, named from the project like file, with file's own
    extension. A relative import names one file; a module named from a package root (a Python import) may sit
    under any folder above file, so each of those is a place it can be, and a reader keeps the ones that are there."""
    relative = {example_source_file(file, imported_modules, name) for name, module in imported_modules.items() if module.startswith(".")}
    suffix = PurePosixPath(file).suffix
    rooted = {
        (folder / _module_file(module, suffix)).as_posix().removeprefix("./")
        for module in set(imported_modules.values()) if not module.startswith(".")
        for folder in PurePosixPath(file).parents
    }
    return sorted(relative | rooted)


class StorySource:
    """One file a story map was read from: its path from the project and its text, and what the story nodes recorded
    from it read there: its lines, the names it imports and exports, the examples it declares, and the evidence a
    sub-epic file declares. Each is scanned once, since every story of a file asks about the same text."""

    def __init__(self, file: str, text: str) -> None:
        self.file = file
        self.text = text

    @cached_property
    def lines(self) -> list[str]:
        return self.text.splitlines()

    @cached_property
    def imported_modules(self) -> dict[str, str]:
        """Each name the file imports, mapped to the module it comes from, written as a path without its extension the
        way the story test's language names it: TypeScript and JavaScript as the import says, Python with its dots
        turned into folders."""
        imported: dict[str, str] = {}
        for name, module in [*self._script_imports(), *self._python_imports()]:
            if name and name != "*":
                imported.setdefault(name, module)
        return imported

    @cached_property
    def exported_names(self) -> list[str]:
        return _EXPORT_CONST.findall(self.text)

    @cached_property
    def domain_class_names(self) -> list[str]:
        """The domain classes the file names, found once: every story a story map file holds records them."""
        return _DOMAIN_CLASS.findall(self.text)

    @property
    def facts(self) -> dict:
        """Facts a story file owns: they sit on the Story node, and its scenarios, steps, and examples read them through
        get_fact."""
        return {
            "export_names": list(self.exported_names),
            "domain_class_names": list(self.domain_class_names),
            "imported_modules": dict(self.imported_modules),
        }

    @cached_property
    def evidence(self) -> list[str]:
        """The evidence a sub-epic file declares in its opening docblock; none when it declares none."""
        declared = _EVIDENCE_LINE.search(self._opening_docblock())
        return [part.strip() for part in declared.group(1).split(",") if part.strip()] if declared else []

    @property
    def declares_examples(self) -> bool:
        """True for a file in a language that declares examples, where an example's export is looked for."""
        return PurePosixPath(self.file).suffix in _EXAMPLE_DECLARATIONS

    @cached_property
    def declared_examples(self) -> list[str]:
        """The names the file declares the way its language declares an example; none for a file in no language that
        declares them."""
        declaration = _EXAMPLE_DECLARATIONS.get(PurePosixPath(self.file).suffix)
        found = declaration.findall(self.text) if declaration is not None else []
        return [name for match in found for name in (match if isinstance(match, tuple) else (match,)) if name]

    def example_source(self, name: str) -> str:
        """The file the example called name comes from: the module this story file imports it from, else this file."""
        return example_source_file(self.file, self.imported_modules, name)

    def imported_example_files(self) -> list[str]:
        """The files this story test imports names from, named from the project: where its examples can come from. A
        relative import names one file; a module named from a package root (a Python import) may sit under any
        folder above the story test, so each of those is a place it can be, and only the ones that are there are read."""
        return imported_files(self.file, self.imported_modules)

    def _script_imports(self) -> list[tuple[str, str]]:
        return [
            (part.strip().split(" as ")[-1].removeprefix("type ").strip(), match.group("module"))
            for match in _NAMED_IMPORT.finditer(self.text)
            for part in match.group("names").split(",")
        ]

    def _python_imports(self) -> list[tuple[str, str]]:
        found = []
        for match in _PYTHON_FROM_IMPORT.finditer(self.text):
            dotted = match.group("module")
            level = len(dotted) - len(dotted.lstrip("."))
            folders = dotted.lstrip(".").replace(".", "/")
            module = folders if level == 0 else ("./" if level == 1 else "../" * (level - 1)) + folders
            for part in match.group("names").strip("()").split(","):
                found.append((part.strip().split(" as ")[-1].strip(), module))
        return found

    def _opening_docblock(self) -> str:
        """The file's first `/** … */` comment, when it comes before any story."""
        start = self.text.find("/**")
        end = self.text.find("*/", start)
        if start == -1 or end == -1 or "Story:" in self.text[start:end]:
            return ""
        return self.text[start:end]


class StorySources:
    """The files a story map was read from, each once, by its path from the project: recording the map on a graph finds
    each node's lines in them without reading a file again."""

    def __init__(self) -> None:
        self._by_file: dict[str, StorySource] = {}

    def add(self, file: str, text: str) -> None:
        self._by_file[file] = StorySource(file, text)

    def take(self, other: "StorySources") -> None:
        """Hold every file other holds as well."""
        for source in other:
            self._by_file[source.file] = source

    def of(self, file: str) -> StorySource:
        """The file read at file; an empty one for a file the map was not read from."""
        return self._by_file.get(file) or StorySource(file, "")

    def __iter__(self) -> Iterator[StorySource]:
        return iter([self._by_file[file] for file in sorted(self._by_file)])


class RecordedPart(NamedTuple):
    """An epic, a sub-epic or a story as a recording writes it on the graph: its graph id, the lines it is written on,
    and the facts its node is given beside those the part itself holds."""

    node_id: str
    lines: Source
    facts: dict


def _hold(holder: Node, parts: "ModelChildren", nodes: list[Node]) -> None:
    """Have parts hold nodes and no other, each under holder, the node the explorer tree places it under, leaving the
    graph's edges as they are. The tree places again only what an edge touched, so a node kept just as it was and put
    under another object, as a top epic under the map read again, would count nothing below it from then on."""
    parts.clear()
    parts += nodes
    for node in nodes:
        node.parent = holder


def _keep_changed(node: Node, facts: dict) -> None:
    """Give node each of facts it does not hold as given, so a node that reads as it did is no change."""
    held = node.facts
    for key, fact in facts.items():
        if key not in held or held[key] != fact:
            node.keep_fact(key, fact)


def _headed_in_files(node: Node) -> set[str]:
    """The files node, a story's, is written under a heading of."""
    return {file for file, _line in node.get_fact(_HEADED_IN_FACT) or []} if node.has_fact(_HEADED_IN_FACT) else set()


def _keep_headings(node: Node, headings: list[list]) -> None:
    """Give node, a story's or an epic's, headings, each a file and a line, as the headings it is written under; no fact
    of them when there are none, as a whole read leaves a node written under none."""
    if headings:
        _keep_changed(node, {_HEADED_IN_FACT: headings})
    else:
        node.forget_fact(_HEADED_IN_FACT)


class EpicHeadings:
    """*EpicHeadings* is the headings of scenarios files (``# Sub-epic: Pay``) the knowledge graph holds each epic and
    sub-epic of the story map written under, which a read again of those files, and a move of a story's scenarios into
    one, gives it again."""

    def __init__(self, nodes: PracticeNodes) -> None:
        self._nodes = nodes

    def epics_at(self, path: str) -> list[Node]:
        """Each epic or sub-epic held at path that a story map writes: one only story tests give takes no heading."""
        return [node for node in self._nodes.nodes_at_path(path) if node.type in _EPIC_TYPES and is_story_map_file(node.source.file or "")]

    def give(self, epic: Node, files: set[str], given: list[list]) -> None:
        """Give epic given, each a file and a line, in place of the headings it is held under in files, in the order a
        whole read reads their files."""
        held = epic.get_fact(_HEADED_IN_FACT) if epic.has_fact(_HEADED_IN_FACT) else []
        _keep_headings(epic, self._in_reading_order(epic, [*(heading for heading in held if heading[0] not in files), *given]))

    def _in_reading_order(self, epic: Node, headings: list[list]) -> list[list]:
        """headings, each a file and a line epic is written under, in the order a whole read reads their files."""
        root = Path(self._nodes.source_root).resolve()
        map_file = root / (epic.source.file or "")
        order = {path: at for at, path in enumerate(StoryMapFiles(map_file.parent).scenario_files_among(root / file for file, _line in headings))}
        return sorted(headings, key=lambda heading: order.get(root / heading[0], len(order)))


class StoryRecording:
    """One writing of a story map onto the practice that holds Stories: the practice and graph it writes to, where in
    the map's own files each node sits, and how many stories it has announced. The map makes one per ``record`` and
    each node records itself through it."""

    def __init__(self, story_map: "StoryMap", practice: PracticeGuidance, on_node: Optional[Callable[[str], None]]) -> None:
        self.story_map = story_map
        self.practice = practice
        self.graph = practice.reading.graph
        self._in_graph = practice.reading.in_graph
        self.on_node = on_node
        self.story_at = 0
        self.story_total = len(story_map.descendants.stories())
        self._cursor: dict[str, int] = {}
        # The graph node each story object was recorded as, which an increment relates to the stories it delivers.
        self._nodes: dict[int, Node] = {}
        # The drawings beside each markdown story map or thin slice a node was read from, by the markdown's file: its
        # drawio and its whiteboard, each while it is there.
        self._drawings: dict[str, list[str]] = {}
        # Each epic and story as it is recorded, worked out once, by the part's ``id``.
        self._as_recorded: dict[int, RecordedPart] = {}
        # The node the graph keeps of each epic and story it holds as the map writes it, by the part's ``id`` (``keep``).
        self._kept: dict[int, Node] = {}
        # The names of the scenarios more than one story of a file holds, by the file, worked out once (``scenario_owner``).
        self._names_shared: Optional[dict[str, set[str]]] = None
        # The file and name of each example more than one table of it names, worked out once (``example_owner``).
        self._examples_shared: Optional[set[tuple[str, str]]] = None

    @property
    def nodes_kept(self) -> list[Node]:
        """The nodes the graph keeps of the map's epics and stories."""
        return list(self._kept.values())

    def keep(self, parts: dict[int, Node]) -> None:
        """Have the graph keep each of parts, the node it holds of an epic or story just as the map writes it but for
        its lines, by the part's ``id``: ``write`` moves it onto its lines and writes only the others."""
        self._kept = parts

    def write(self) -> None:
        if self._kept:
            root = self._in_graph.root
            _hold(root, self.story_map.epics, [self._write_beside_kept(epic, root, under_kept=True) for epic in self.story_map.epics])
        else:
            for epic in self.story_map.epics:
                epic.record(self, self._in_graph.root)
        for story in self.story_map.unplaced_stories:
            story.record(self, None)
        for increment in self.story_map.increments:
            increment.record(self, self._in_graph.root)

    def _write_beside_kept(self, part: "Epic | Story", parent: Node, under_kept: bool) -> Node:
        """Write part under parent, then the parts under it, each the node the graph kept of it moved onto its lines, else
        a new node. Under a node the graph kept, an edge leads to each part already, which the refresh leads to the part
        read again in its place among its siblings (``PracticeLoading.carry_edges``); under a new one each is linked, in
        the map's order. The node then holds the nodes of its parts, so the map read before, and the objects this one
        made of the parts kept, are let go of."""
        held = self._kept.get(id(part))
        node = self._moved_to_its_lines(held, part) if held is not None else self.add_part(part)
        if not under_kept:
            self.graph.edges.link("decomposedInto", parent, node)
        if node.type != "Story":
            _hold(node, node.epics, [self._write_beside_kept(child, node, under_kept=held is not None) for child in part.epics])
            _hold(node, node.stories, [self._write_beside_kept(story, node, under_kept=held is not None) for story in part.stories])
        return node

    def _moved_to_its_lines(self, node: Node, part: "Epic | Story") -> Node:
        """node, which the graph kept of part, on the lines part is written on now, held by its file's node as a node read
        again is."""
        lines = self.recorded_as(part).lines
        node.place(Location(lines.file or ".", lines.start_line, lines.end_line or lines.start_line))
        self._align(node, part)
        self.held_as(part, node)
        self.graph.edges.relate(HOLDS, self._in_graph.add_file(FILE_NODE_TYPE, lines.file, PurePosixPath(lines.file).name), node)
        return node

    def recorded_as(self, part: "Epic | Story") -> RecordedPart:
        """part as this recording writes it."""
        if id(part) not in self._as_recorded:
            self._as_recorded[id(part)] = part.recorded_as(self)
        return self._as_recorded[id(part)]

    def add_part(self, part: "Epic | Story") -> Node:
        """part added to the graph as a node of its own, with the facts it is recorded with."""
        recorded = self.recorded_as(part)
        node = self.add(part, recorded.node_id, recorded.lines)
        node.set_facts(recorded.facts)
        return node

    def write_increments(self, node_of: Callable[["StoryNode"], Optional[Node]]) -> None:
        """Write only the map's increments, each related to the nodes the graph already holds for the stories it
        delivers and retires (node_of), so a change to a thin slice alone writes its increments again and leaves every
        epic, story and scenario node as the graph read it."""
        for story in self.story_map.descendants.stories():
            held = node_of(story)
            if held is not None:
                self._nodes[id(story)] = held
        for increment in self.story_map.increments:
            increment.record(self, self._in_graph.root)

    def write_stories_read_again(self, counted_again: list[Node]) -> None:
        """Write only the stories whose parts a refresh dropped, each onto the story node the graph already holds and
        under the epic that node already sits under, then the stories off the map it dropped
        (``_write_off_the_map``): a refresh of story tests and scenarios files drops every part of
        the stories they write, so those stories hold no part, while every other story keeps its scenarios,
        backgrounds and examples, and its node, as the graph read them. A story no map holds, read from a scenarios file
        the refresh read again, gave its node up with that file, and is written again under no epic, as a whole read
        writes it. A story written in a file the refresh does not read, such as one under whose heading no scenario is
        written yet, keeps what that file gave it. Epics and increments stay as they are."""
        read_again = self._files_read_again()
        for story in self.story_map.unplaced_stories:
            if file_of(story) in read_again and not self._in_graph.holds(_story_id(story)):
                story.record(self, None)
        for story in [*self.story_map.descendants.stories(), *self.story_map.unplaced_stories]:
            held = self._in_graph.node(_story_id(story))
            if held is None or self.graph.edges.direct_children(held) or _headed_in_files(held) - read_again:
                continue
            story.record(self, self.graph.edges.direct_parent(held))
            self._take_what_files_give(story, held)
            if not self.graph.edges.direct_children(held):
                for fact in FACTS_OF_A_TESTED_STORY:
                    held.forget_fact(fact)
        self._head_epics_again(read_again)
        self._write_off_the_map(counted_again)

    def _take_what_files_give(self, story: "Story", node: Node) -> None:
        """Give node, which the graph keeps of story, what the read of story's files gives it: how many scenarios it
        holds, its notes, its front matter and the headings it is written under. Whether a story after it has nearly its
        name stays as it was, since the files read are not every story's."""
        _keep_changed(node, {key: fact for key, fact in story.facts.items() if key != "near_duplicate"})
        _keep_headings(node, story.headings.facts.get(_HEADED_IN_FACT, []))

    def _head_epics_again(self, read_again: set[str]) -> None:
        """Give each epic of the story map the headings the scenarios files of read_again are written under now, in place
        of those the graph held of those files: an epic's node stays as it was while the files under it are read again.
        An epic only story tests give may stand at the path of one the map holds, and takes no heading."""
        headings = EpicHeadings(self._in_graph)
        written = {node.node_id: (node, epic) for epic in self.story_map.descendants.epics() if epic.headings for node in headings.epics_at(epic.path_by(None))}
        held = {node.node_id: (node, None) for file in read_again for node in self._in_graph.naming_lines_of(file) if node.type in _EPIC_TYPES and node.has_fact(_HEADED_IN_FACT)}
        for node, epic in {**held, **written}.values():
            headings.give(node, read_again, epic.headings.facts[_HEADED_IN_FACT] if epic is not None else [])

    def _write_off_the_map(self, counted_again: list[Node]) -> None:
        """Write the stories only story tests hold that the refresh read again, whose nodes went with those files: each
        under the epics its test's folders name, an epic only story tests give written again with them after the map's
        own, as a whole read writes them. Count the parts of each epic that holds one of them now again, and those of
        counted_again, the epics that held them before the refresh."""
        root = self._in_graph.root
        held = {child.name: child for child in self.graph.edges.direct_children(root) if child.type == "Epic"}
        counted = {id(node) for node in counted_again}
        for epic in self.story_map.epics:
            node = held.get(epic.name)
            if node is None and epic.is_off_the_map:
                epic.record(self, root)
            elif node is not None:
                self._write_under(epic, node, counted)

    def _write_under(self, epic: "Epic", node: Node, counted: set[int]) -> None:
        """Write under node, the node the graph holds of epic, the sub-epics and stories only story tests give that it
        does not hold: each such sub-epic after the map's own and before the stories, each such story last; then count
        the parts of node again (``_count_again``), when epic holds one of them or node is among counted, each by its
        ``id``: the stories off the map any other epic holds were not read, so the count it has stands."""
        index = self._in_graph.edge_index
        is_counted = id(node) in counted or any(part.is_off_the_map for part in (*epic.epics, *epic.stories))
        # Asked before any story of epic is written: one written sits under node, among the parts node held.
        near = {_story_id(story): story.repeats_later_sibling for story in epic.stories} if is_counted else {}
        held = {(child.type, child.name): child for child in self.graph.edges.direct_children(node)}
        first_story = next((child for (kind, _name), child in held.items() if kind == "Story"), None)
        for part in epic.epics:
            under = held.get((part.recorded_type, part.name))
            if under is not None:
                self._write_under(part, under, counted)
            elif part.is_off_the_map:
                part.record(self, node)
                if first_story is not None:
                    index.move_before("decomposedInto", self._nodes[id(part)], first_story)
        for story in epic.stories:
            # Two story tests may each write a story of one name here, so a story is known by its file too.
            if story.is_off_the_map and self._in_graph.node(_story_id(story)) is None:
                story.record(self, node)
        if is_counted:
            self._count_again(epic, node, near)

    def _count_again(self, epic: "Epic", node: Node, near: dict[str, bool]) -> None:
        """Give node, the node the graph holds of epic, what the parts of epic now give it: the facts it is sized by, the
        evidence it shows, and its id, since a top epic with a sub-epic is recorded in another folder than one with
        none; each story of epic whether one after it has nearly its name, as near says by the story's id; and node
        itself the nodes of its parts."""
        recorded = self.recorded_as(epic)
        _keep_changed(node, {**epic.map_facts, "evidence": list(epic.evidence)})
        if node.node_id != recorded.node_id:
            self._in_graph.release(node)
            node.node_id = recorded.node_id
            self._in_graph.hold(node)
        parts = self.graph.edges.direct_children(node)
        for part in parts:
            if part.node_id in near:
                _keep_changed(part, {"near_duplicate": near[part.node_id]})
        if isinstance(node, type(epic)):
            _hold(node, node.epics, [part for part in parts if part.type == "SubEpic"])
            _hold(node, node.stories, [part for part in parts if part.type == "Story"])

    def _files_read_again(self) -> set[str]:
        """The files the refresh under way reads, and those it names that are gone, each named from the folder the graph
        reads: a gone file gives no story anything now, so a story headed in a scenarios file renamed or deleted by hand
        takes its parts again from the files read (card 55f0218e9885)."""
        root = self._in_graph.source_root
        named = self.graph.scope.named if self.graph is not None else None
        if not root or not named:
            return set()
        base = Path(root).resolve()
        return {path.resolve().relative_to(base).as_posix() for path in named if base in path.resolve().parents}

    def scenario_owner(self, scenario: "Scenario", story: "Story | None") -> str:
        """What scenario's id, and its steps' ids, name it by: its name, after story's when another story of its file
        holds a scenario of that name, so each story's scenario is a node of its own (card d18279df00df). A scenario whose
        name no other story of its file holds keeps the id it always had, as do the links a UX map keeps to its steps.
        Every Story of one name, such as a story test's and the thin slice's, gives a scenario they share one owner."""
        file = file_of(scenario) or (file_of(story) if story is not None else "")
        if story is None or scenario.name not in self._scenario_names_shared().get(file, ()):
            return scenario.name
        return f"{story.name}/{scenario.name}"

    def example_owner(self, example: "Example", story: "Story", scenario: "Scenario | None", file: str) -> str:
        """What the id of example, a row of a table of file, names before its own name: the outline whose own row it is,
        always; the story, or the scenario, whose table it stands in when another table of file names a row as it does,
        so each is a node of its own with its own cells (card 2944b1d6112c); else nothing, so every other example keeps
        the id it always had, as do the states a UX map keeps by it. scenario is the one whose own table holds it, none
        for an example story's scenarios share."""
        shared = (file, example.name) in self._example_names_shared()
        if scenario is not None and (scenario.is_outline or (shared and not example.is_fixture)):
            return f"{self.scenario_owner(scenario, story)}:"
        return f"{story.name}/" if shared and scenario is None else ""

    def _example_names_shared(self) -> set[tuple[str, str]]:
        """The file and name of each example that more than one table names: stories' own tables, and those of their
        scenarios that are no outline, whose rows are always named by it. A fixture a code story test takes from its
        examples module, or an example a scenario holds only by its name, is no row of a table."""
        if self._examples_shared is None:
            tables: dict[tuple[str, str], set[str]] = {}
            for story in [*self.story_map.descendants.stories(), *self.story_map.unplaced_stories]:
                backgrounds, held_in = story.backgrounds_recorded()
                for name in (name for background in backgrounds for name in background.examples):
                    tables.setdefault((held_in, name), set()).add(story.name)
                for scenario in (each for each in story.scenarios if not each.is_outline):
                    for example in (each for each in scenario.examples.values() if each.outline_row and not each.is_fixture):
                        tables.setdefault((file_of(scenario) or file_of(story), example.name), set()).add(f"{story.name}/{scenario.name}")
            self._examples_shared = {row for row, held_by in tables.items() if len(held_by) > 1}
        return self._examples_shared

    def _scenario_names_shared(self) -> dict[str, set[str]]:
        """The names of the scenarios that stories of more than one name hold in one file, by the file."""
        if self._names_shared is None:
            owners: dict[tuple[str, str], set[str]] = {}
            for story in [*self.story_map.descendants.stories(), *self.story_map.unplaced_stories]:
                for scenario in story.scenarios:
                    owners.setdefault((file_of(scenario) or file_of(story), scenario.name), set()).add(story.name)
            self._names_shared = {}
            for (file, name), stories in owners.items():
                if len(stories) > 1:
                    self._names_shared.setdefault(file, set()).add(name)
        return self._names_shared

    def announce(self, story: "Story") -> None:
        self.story_at += 1
        if self.on_node is not None:
            self.on_node(f"{self.story_at}/{self.story_total} · {story.name}")

    def add(self, story_object: "StoryNode", node_id: str, lines: "Source") -> Node:
        """story_object added as the graph node node_id, called by its recorded name and of its recorded type, at
        lines; the node already called node_id when two objects share it."""
        if not self._in_graph.holds(node_id):
            story_object.name = story_object.recorded_name
            story_object.type = story_object.recorded_type
        node = self._in_graph.add(story_object, node_id, Location(lines.file or ".", lines.start_line, lines.end_line or lines.start_line))
        self._align(node, story_object)
        self._place_in_drawing(node)
        self._nodes[id(story_object)] = node
        return node

    def _place_in_drawing(self, node: Node) -> None:
        """Record that node, read from a markdown story map or thin slice, is drawn in the drawio and the whiteboard
        rendered beside it too (``Node.written_at``, on no line, since a drawing has none): the map is read once, from
        its markdown, and a view that lists only the drawings, as one choosing only the diagram formats does, still holds
        the map's nodes, and each drawing is placed at the fidelity the markdown is."""
        for drawing in self.drawings_of(node.source.file or ""):
            node.written_at(Location(drawing, 0, 0))

    def drawings_of(self, file: str) -> list[str]:
        """The drawings beside the markdown story map or thin slice at file, named as file is; none for any other file,
        or one with no drawing beside it."""
        if file not in self._drawings:
            drawn = file.endswith(".md") and (is_story_map_file(file) or PurePosixPath(file).name in THIN_SLICING_FILES)
            self._drawings[file] = self._drawings_beside(file) if drawn else []
        return self._drawings[file]

    def _drawings_beside(self, markdown: str) -> list[str]:
        """The drawio and whiteboard files beside the markdown at markdown, named as it is, each while it is there."""
        root = self._in_graph.source_root
        drawings = [PurePosixPath(markdown).with_suffix(suffix) for suffix in _DRAWING_SUFFIXES]
        return [drawing.as_posix() for drawing in drawings if root and (Path(root) / drawing).is_file()]

    def node_of(self, story_object: "StoryNode") -> Optional[Node]:
        """The graph node story_object was recorded as; none for one not recorded, such as a story of another map."""
        return self._nodes.get(id(story_object))

    def held_as(self, story_object: "StoryNode", node: Node) -> None:
        """Know story_object as node, the node the graph already holds of it, so a part recorded under it, such as a
        row added to an outline's Examples table, is recorded as a read of the whole file records it."""
        self._nodes[id(story_object)] = node

    def _align(self, node: Node, story_object: "StoryNode") -> None:
        """Move node, story_object's node, onto the lines that declare it, since the map read it by a nearby line: a
        step sits on its label's line, unless its story test said the lines of its call (``_on_its_call``); a scenario, story, or background runs to the close of its call; an example sits
        on its export, or on its row of the table a markdown scenarios file declares it in. Where an example is declared is the story object's to say: the graph may answer with a node it
        already held, such as one added for its file, which knows nothing of the example."""
        if node.type in _STEP_TYPES:
            if not _on_its_call(story_object):
                node.source.align_to_label(node.name)
        elif node.type in {"Scenario", "Story", "Background"}:
            node.source.widen_to_call_close()
            if node.type == "Scenario" and PurePosixPath(node.source.file or "").suffix.lower() == ".md":
                self._widen_to_examples(node)
        elif node.type == "Example" and PurePosixPath(node.source.file or "").suffix.lower() == ".md":
            # Two tables of a file may name a row alike, so a row is found by its name only when its reader kept no line.
            if not story_object.read_at:
                node.source.align_to_table_row(node.name)
        elif node.type == "Example" and story_object.declaration is not None:
            node.source.align_to_declaration(*story_object.declaration)
        elif node.type == "Example":
            declared_in = self._declaring_file(node.source.file or "", node.name)
            if declared_in is not None:
                node.source.align_to_example_export(node.name, declared_in)

    def _widen_to_examples(self, scenario: Node) -> None:
        """Have scenario, read from a scenarios file, run on through the Examples tables that follow it under a heading
        at its own level (``examples_end``), so an edit of it, its removal and its move take them with it."""
        # The markdown of a story map imports the story map's module, which imports this one.
        from cdd_guidance.practices.stories.model.markdown.scenario_file import examples_end

        lines = FileLines(Path(self._in_graph.source_root, scenario.source.file)).lines
        if 0 < scenario.source.start_line <= len(lines):
            scenario.source.end_line = examples_end(lines, scenario.source.start_line, scenario.source.end_line)

    def written_again(self, node: Node, again: "StoryNode", file: str) -> None:
        """Record that node, read from markdown, is written again in code as again, in the story test file
        (``Node.written_at``, or ``StoriesReading.keep_written_again`` for a second story test of a format): at the lines of file again was read from, else the line that holds its name, moved onto
        the lines that declare it as a node read from that file is (``_align``)."""
        lines = self.span_of(again, file, fallback_text=getattr(again, "text", "") or again.name)
        placed = Source.from_root(self._in_graph.source_root, Location(lines.file, lines.start_line, lines.end_line or lines.start_line))
        if node.type in _STEP_TYPES:
            if not _on_its_call(again):
                placed.align_to_label(again.recorded_name)
        else:
            placed.widen_to_call_close()
        place = Location(placed.file, placed.start_line, placed.end_line)
        node.written_at(place)
        if place.file not in {held.file for held in node.places.values()}:
            # The graph keeps one place for each format, and another story test of this one writes the node already.
            node.practice.reading.keep_written_again(node, place)

    def source_of(self, file: str) -> StorySource:
        """The file the map was read from at file; an empty one when it was read from none there."""
        return self.story_map.sources.of(file)

    def _declaring_file(self, file: str, name: str) -> Path | None:
        """The file that declares the example called name for the story file at file: the module file imports it from,
        found among the files the story map was read from, else file itself. Only a file the read already read is
        named, so a read of the files being edited opens no other; none when no such file was read."""
        root = self._in_graph.source_root
        if not root:
            return None
        story_file = self.source_of(file)
        module = story_file.imported_modules.get(name)
        candidates = imported_files(file, {name: module}) if module is not None else [file]
        read = {source.file for source in self.story_map.sources if source.declares_examples}
        found = next((candidate for candidate in candidates if candidate in read), None)
        return Path(root) / found if found is not None else None

    def example_facts(self, files: list[str], name: str) -> dict:
        """The facts of the example called name of the story written in files, the file that uses the example first. They
        save with the graph, so a reader in any process has them:

        - ``source_reads``: every name read as a member (``.name``) in the first of files, or of the module it imports
          name from, that declares name as its language declares an example (a TypeScript or JavaScript function or
          constant, a Python function or constant), so an example is linked to the properties it reads on the classes
          its code reaches; none when only another story's file declares one of that name, so a read of one story's
          files and a whole read agree (card 55f0218e9885);
        - ``export_names``: the names exported by the file the example comes from, when that is another file the map
          read (an examples module the story test imports); otherwise the story file's own apply."""
        file = files[0]
        declaring = next((found for each in files if (found := self._declaring_source(each, name)) is not None), None)
        text = declaring.text if declaring is not None else ""
        facts = {"source_reads": sorted(set(_MEMBER_READ.findall(text)))}
        origin = self.source_of(self.source_of(file).example_source(name))
        if origin.file != file and origin.text:
            facts["export_names"] = list(origin.exported_names)
        return facts

    def _declaring_source(self, file: str, name: str) -> StorySource | None:
        """The file the read read that declares the example called name for the story file at file: the module file
        imports it from, else file itself, whatever other file declares an example of that name, so a read of one story
        file and a whole read read the same declaration (card 3f1a7a65122c); none when no such file declares it."""
        module = self.source_of(file).imported_modules.get(name)
        candidates = imported_files(file, {name: module}) if module is not None else [file]
        return next((self.source_of(candidate) for candidate in candidates if name in self.source_of(candidate).declared_examples), None)

    def name_span(self, file: str, name: str, folder: str) -> "Source":
        """The line of file that names name; the folder alone when no line of file does."""
        line = next((index for index, text in enumerate(self.source_of(file).lines, start=1) if name and name in text), None)
        return source_at(file, line) if line is not None else source_at(folder or ".")

    def span_of(self, node: "StoryNode", file: str, fallback_text: str = "") -> "Source":
        """The lines of file node was read from, when its reader named them; else the next line of file that holds its
        text."""
        if node.has_source_file and node.source.start_line:
            return source_at(file, node.source.start_line, node.source.end_line or node.source.start_line)
        line = self._next_line(file, fallback_text or node.name)
        return source_at(file, line)

    def background_span(self, background: "Background", file: str) -> "Source":
        """The lines of file background was read from: where its reader named them; else, from its first step's line,
        the nearest line above that names it in whatever case the file writes its heading (``### Background``), or that
        step's line when the map kept no text of file; else the next line that holds its name."""
        first = next((step.source.start_line for step in background.steps if step.source is not None and step.source.start_line), 0)
        if not first or (background.has_source_file and background.source.start_line):
            return self.span_of(background, file)
        name = background.recorded_name.casefold()
        lines = self.source_of(file).lines
        heading = next((line for line in range(min(first, len(lines)) - 1, 0, -1) if name in lines[line - 1].casefold()), first)
        return source_at(file, heading)

    def _next_line(self, file: str, text: str) -> int:
        lines = self.source_of(file).lines
        start = self._cursor.get(file, 0)
        if not text:
            return 1
        # Search on from the last node found first, so a repeated name lands on its own entry; a diagram
        # need not list its cells in the map's order, so search from the top when that finds nothing.
        written = as_code_writes(text)
        for index in [*range(start, len(lines)), *range(0, start)]:
            if any(form in lines[index] for form in written):
                self._cursor[file] = index + 1
                return index + 1
        return 1

    def place(self, node: "StoryNode", lines: "Source") -> None:
        """Name the file and lines on a node that names no file yet."""
        if not file_of(node):
            node.source = source_at(lines.file or ".", lines.start_line, lines.end_line)


def _story_id(story: "Story") -> str:
    """The graph id a story is recorded under (``Story.recorded_as``): the file it was read from and its name."""
    return f"stories:Story:{file_of(story)}:{story.name}"


def _on_its_call(step: "StoryNode") -> bool:
    """Whether step was read from a story test in code with the lines its call is written on, which its words need not
    be on the first of: a formatter wraps a long call, and two scenarios may say one step in the same words."""
    return bool(step.source is not None and step.source.start_line) and PurePosixPath(file_of(step)).suffix.lower() not in ("", ".md")


def file_of(node: "StoryNode") -> str:
    """The file the node was read from; empty while it only holds the placeholder a new node starts with."""
    if not node.has_source_file:
        return ""
    return str(node.source.file).replace("\\", "/")
