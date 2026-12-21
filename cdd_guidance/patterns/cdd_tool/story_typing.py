"""How the CDD tool overlay types the tests of a story, on the Stories practice, as the pattern's schema names them
(practices/stories/model/schema.yaml): each story whose tests are written in code is a CDD tool story, and each of its
test files is one tier of it, a domain, heavy, shared, client, server or e2e story, by how the file's name ends.

A story's test files are found through what the Stories reading wrote, never by a name: the code files its heading is
written in (``headed_in``) and those of its scenarios, and the files beside a shared story that replay it, which name
the shared story's own file with their tier in place of ``shared`` (``keep-shelf.story.domain.spec.py`` beside
``keep-shelf.story.shared.py``), so the file's path joins them."""

from __future__ import annotations

import os
from pathlib import Path, PurePosixPath
from typing import TYPE_CHECKING

from harness.graph.graph import Graph, Node, PracticeNodes
from harness.graph.schema_conformance import UNREAD_FACT
from harness.graph.location import Location
from harness.graph.saved_graph import NodeIdentity

from cdd_guidance.practices.clean_engineering.clean_engineering import CleanEngineering
from cdd_guidance.practices.stories.model.story_folders import StoryFolders
from cdd_guidance.practices.stories.model.story_map import HEADED_IN_FACT
from cdd_guidance.practices.stories.model.story_map_files import STORY_TESTS_FOLDER
from cdd_guidance.practices.tdd.tiers import tier_of

if TYPE_CHECKING:
    from cdd_guidance.patterns.cdd_tool.graph_overlay import ToolTyping

# Each test file a story has, by how its name ends: the node type it is, and the place of the CDD tool story that holds
# it. Longest first, so a heavy domain spec is not read as a domain spec. The Python server tier starts a cdd server on
# a throwaway project and calls its MCP tools, so it is the heavy story; the browser tiers, Playwright in TypeScript or
# in Python, are the e2e story; a page's own components under vitest are the client story.
_TIER_FILES: tuple[tuple[str, str, str], ...] = (
    (".story.domain_heavy_spec.py", "CddHeavyStory", "heavyStory"),
    (".story.server_heavy_spec.py", "CddHeavyStory", "heavyStory"),
    (".story.ui_e2e_spec.py", "CddE2eStory", "e2eStory"),
    (".story.domain.spec.py", "CddDomainStory", "domainStory"),
    (".story.server.spec.py", "CddHeavyStory", "heavyStory"),
    (".story.server.test.ts", "CddServerStory", "serverStory"),
    (".story.shared.py", "CddSharedStory", "sharedStory"),
    (".story.shared.ts", "CddSharedStory", "sharedStory"),
    (".story.ui.test.tsx", "CddClientStory", "clientStory"),
    (".story.ui.spec.ts", "CddE2eStory", "e2eStory"),
    ("_story.test.py", "CddDomainStory", "domainStory"),
)
# The places of a CDD tool story, in the order the schema lists them, which the explorer tree shows them in.
PLACES = ("domainStory", "heavyStory", "sharedStory", "clientStory", "serverStory", "e2eStory")
# The scenario type of each tier story's scenarios: Python's tiers write their own, the shared story writes each once,
# and the TypeScript tiers run the shared story's.
_SCENARIO_TYPES = {
    "CddDomainStory": "CddPythonScenario", "CddHeavyStory": "CddPythonScenario", "CddSharedStory": "CddSharedScenario",
    "CddClientStory": "CddTierScenario", "CddServerStory": "CddTierScenario", "CddE2eStory": "CddTierScenario",
}
_LANGUAGES = {".py": "python", ".ts": "typescript", ".tsx": "typescript"}
_SHARED = ".story.shared."
# How the explorer tree draws a link to a node of another hierarchy, as against one it owns.
_RELATIONSHIP = "relationship"


def tier_file(file: str) -> tuple[str, str] | None:
    """The node type and place of the test file file, by how its name ends; none for a file that is no story test."""
    name = PurePosixPath(file).name
    return next(((node_type, place) for suffix, node_type, place in _TIER_FILES if name.endswith(suffix)), None)


class StoryTyping:
    """One read of the CDD tool story types onto the Stories part of one graph."""

    def __init__(self, tool: ToolTyping, graph: Graph, nodes: PracticeNodes) -> None:
        self.tool = tool
        self.graph = graph
        self.nodes = nodes
        # The folders of the stories of each story map, by the folder the map sits in, each listed once for each read.
        self._folders: dict[Path, StoryFolders] = {}

    def read(self) -> None:
        """Type every story whose tests are written in code, each time the graph is read: a story's tests are found
        from its path and from what the Stories reading wrote on the story and its scenarios, which a refresh of a
        test file changes without reading the story again."""
        for story in self.nodes.nodes("Story"):
            files = self._test_files(story)
            if files:
                self._story(story, files)
        self._tested_unread()

    def _tested_unread(self) -> None:
        """Say of each domain class no domain story tests that its testedBy is not read while a domain story's file is
        unread (``UNREAD_FACT``): on a graph opened by names, the story tests a person has not opened are not read, and
        any of them may invoke the class's operations, so it is not known to be missing."""
        root = Path(self.graph.folder or ".")
        unread = any(not self.graph.reads.has_read(root / tier.get_fact("file")) for tier in self.nodes.nodes("CddDomainStory"))
        code = self.graph.practices.loaded(CleanEngineering)
        for domain in self.graph.practices.part_of(code).nodes("CddDomainClass") if code is not None else []:
            lacking = not self.tool.edges_to("testedBy", domain)
            domain.set_fact(UNREAD_FACT, ["testedBy"] if lacking and unread else [])

    def _test_files(self, story: Node) -> list[str]:
        """The story test files of story: each in its own folder, ``story_tests/<epic>/<sub-epic>/<story>/``; each in
        its sub-epic's folder its heading or its scenarios' are written in; and those beside each shared story among
        them that replay it."""
        beside = self._files_beside(story)
        own = f"{STORY_TESTS_FOLDER}/{story.path}/"
        found = [file for file in beside if own in f"/{file}"]
        found += [file for file in self._headed_in(story) if file not in found]
        for shared in [file for file in found if _SHARED in PurePosixPath(file).name]:
            stem = shared[: shared.index(_SHARED)] + ".story."
            found += [file for file in beside if file.startswith(stem) and _SHARED not in file and file not in found]
        return [file for file in found if tier_file(file) is not None]

    def _headed_in(self, story: Node) -> list[str]:
        """The files story's heading and its scenarios' are written in."""
        written = [file for file, _line in story.get_fact(HEADED_IN_FACT, None) or []]
        for scenario in self.tool.edges_to("scenarios", story):
            written += [file for file, _line in scenario.get_fact(HEADED_IN_FACT, None) or []]
            if scenario.source is not None:
                written.append(scenario.source.file)
        return list(dict.fromkeys(written))

    def _files_beside(self, story: Node) -> list[str]:
        """The files in story's own folder and in its sub-epic's, by story's path (*StoryFolders*), named from the
        graph's folder."""
        reading = self.nodes.practice.reading
        map_folder = reading.map_folder(story)
        if map_folder not in self._folders:
            self._folders[map_folder] = StoryFolders(map_folder)
        root = Path(self.graph.folder or ".").resolve()
        return [_relative(file, root) for file in self._folders[map_folder].files_of(story.path) if tier_file(file.name) is not None]

    def _story(self, story: Node, files: list[str]) -> None:
        """The CDD tool story refining story, holding one tier story for each of files, each stating story; the tier
        stories beside a shared story execute it, and a heavy story proves the story's domain story."""
        tool_story = self.tool.root("CddToolStory", story, {"path": _common_folder(files)})
        tiers: dict[str, list[Node]] = {}
        for file in sorted(files, key=lambda each: PLACES.index(tier_file(each)[1])):
            node_type, place = tier_file(file)
            tier = self._tier(node_type, story, file)
            tiers.setdefault(place, []).append(tier)
            self.tool.link(place, tool_story, tier)
            self.tool.link("states", tier, story)
            self._scenarios(story, tier, file)
        for shared in tiers.get("sharedStory", []):
            stem = shared.name[: shared.name.index(_SHARED)] + ".story."
            for place in ("domainStory", "heavyStory", "clientStory", "serverStory", "e2eStory"):
                for tier in tiers.get(place, []):
                    if tier.name.startswith(stem):
                        self.tool.link("executes", tier, shared)
                        self.tool.link("executedBy", shared, tier)
        for heavy in tiers.get("heavyStory", []):
            for domain in tiers.get("domainStory", []):
                self.tool.link("proves", heavy, domain)
                self.tool.link("provenBy", domain, heavy)
        for domain in tiers.get("domainStory", []):
            for tested in self._domain_classes_invoked(domain):
                self.tool.link("tests", domain, tested, _RELATIONSHIP)
                self.tool.link("testedBy", tested, domain, _RELATIONSHIP)

    def _domain_classes_invoked(self, domain: Node) -> list[Node]:
        """The domain classes whose operations the scenarios domain writes invoke: each scenario's ``invokes`` edges,
        which the Stories reading joined to the operations its steps call, to the class each operation belongs to, and
        the domain class refining it, which has that class's identity (``ToolTyping.typed_as``)."""
        found: dict[int, Node] = {}
        for typed in self.tool.edges_to("scenarios", domain):
            for scenario in self.tool.edges_to("states", typed):
                for operation in self.tool.edges_to("invokes", scenario):
                    holder = self.graph.edges.belongs_to(operation)
                    tested = self.tool.typed_as("CddDomainClass", holder) if holder is not None else None
                    if tested is not None:
                        found[id(tested)] = tested
        return list(found.values())

    def _scenarios(self, story: Node, tier: Node, file: str) -> None:
        """Each scenario of story written in file, its own or headed there (``headed_in``), typed as a scenario of tier,
        which states it."""
        for scenario in self.tool.edges_to("scenarios", story):
            written = [each for each, _line in scenario.get_fact(HEADED_IN_FACT, None) or []]
            if scenario.source is not None:
                written.append(scenario.source.file)
            if file not in written:
                continue
            typed = self.tool.typed(_SCENARIO_TYPES[tier.type], scenario, {})
            self.tool.link("scenarios", tier, typed)
            self.tool.link("states", typed, scenario)

    def _tier(self, node_type: str, story: Node, file: str) -> Node:
        """The tier story of node_type for story written in file, at the top of file: one for each story a file holds,
        joined to the story by the story's identity and the file's path."""
        _practice, _, rest = story.node_id.partition(":")
        _type, _, identity = rest.partition(":")
        node_id = f"{self.nodes.practice.key}:{node_type}:{file}#{identity}"
        tier = self.nodes.node(node_id)
        if tier is None:
            name = PurePosixPath(file).name
            tier = self.nodes.add(Node(self.nodes.practice, NodeIdentity(type=node_type, node_id=node_id, name=name), story.source), node_id, Location(file, 1, 1))
        tier.set_fact("file", file)
        tier.set_fact("language", _LANGUAGES.get(PurePosixPath(file).suffix, ""))
        tier.set_fact("tier", tier_of(file) or "")
        return tier


def _relative(file: Path, root: Path) -> str:
    """file named from root, as the graph names its files."""
    return os.path.relpath(file.resolve(), root).replace(os.sep, "/")


def _common_folder(files: list[str]) -> str:
    """The folder that holds every one of files, ending in a slash."""
    folders = [PurePosixPath(file).parent.parts for file in files]
    common = []
    for parts in zip(*folders):
        if len(set(parts)) != 1:
            break
        common.append(parts[0])
    return "/".join(common) + "/"
