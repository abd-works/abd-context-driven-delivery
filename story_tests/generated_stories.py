"""The project the speed targets of editing, refreshing and checking Stories are measured on: a story map of 640 stories,
as many as this repository's has, and the scenarios and Python story tests of a few of its sub-epics, all generated, in a
throwaway project of its own, served by the cdd server's toolsets as a chat calls them, its session's graph current and
its drawings off.

Nothing of this repository is copied into it, so it is made in seconds and times the same on every machine. It holds far
fewer story tests than this repository does: what a figure costs on a real project is told by the cdd server, which
watches each of these actions on every project it serves (harness/mcp/server_watch.py).

No limit stands here or in the heavy specs that use it: each is read from the scenario that writes it
(*WrittenTargets*). A figure is the time CDD worked on one action, from the call to its answer, after one of the same kind
as a warm-up, as on a server that has run."""

from __future__ import annotations

import json
import re
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import cdd_guidance.actions  # noqa: F401 - registers the actions with the action catalogue
import cdd_guidance.patterns  # noqa: F401 - registers the patterns with the graph's overlays
import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
from harness.agent_tools.agent_tools import ToolsetReference
from harness.agent_tools.tool_call import ToolCall, ToolRequest
from harness.graph.file_lines import long_path
from harness.graph.refused_writes_spec_support import files_held_open
from harness.installation.data_class import data_of
from harness.mcp.mcp_server import McpHost, ProjectToolsets
from space.session.spec_support.throwaway_project import ThrowawayProject

STORY_MAP = ".context/story-map.md"
_SESSION = "budgets"
_SESSION_FILE = f".sessions/{_SESSION}/session.json"
_TOOLSETS = (
    "space.session.sessions:Sessions",
    "space.session.practices.practice_session_output:FidelitySessionOutput",
    "harness.graph.graph:Graph",
    "cdd_guidance.practices.stories.model.story_map:Step",
    "cdd_guidance.practices.stories.model.story_map:Story",
    "cdd_guidance.actions.validate.validate:Validate",
)
_CHOSEN = {"story_map": "markdown", "scenarios": "markdown", "acceptance_tests": "python"}

# The story map: 8 epics of 8 sub-epics of 10 stories, each name its own, as "Check Out Books" holds "Pay By Card For Check
# Out Books".
_EPICS = {"Sell Books": "Books", "Order Stock": "Stock", "Keep Accounts": "Accounts", "Serve Readers": "Readers", "Run Events": "Events", "Lend Games": "Games", "Post Parcels": "Parcels", "Plan Shifts": "Shifts"}
_SUB_EPICS = ("Check Out", "Find", "Return", "Announce", "Price", "Count", "Move", "Close")
_STORIES = ("Pay By Card", "Pay By Voucher", "Pay By Invoice", "Pay On Pickup", "Pay In Two Parts", "Pay By Bank", "Pay By Phone", "Pay At Desk", "Pay By Gift", "Pay Next Month")
# The sub-epics of the first epic whose stories hold scenarios, each in one scenarios file with its Python story tests:
# 5 stories of 7 scenarios of 6 steps, 250 nodes.
_TESTED_EPIC = "Sell Books"
_TESTED = tuple(f"{_sub_epic} Books" for _sub_epic in _SUB_EPICS[:3])
_STORIES_WITH_SCENARIOS = 5
_SCENARIOS = 7
# The sub-epic whose stories only Python story tests hold, and how many scenarios each holds: its scenarios file renders
# to the tests and is then taken away.
_ONLY_IN_CODE = "Announce Books"
_SCENARIOS_ONLY_IN_CODE = {"Pay By Card": 60, "Pay By Voucher": 50}

# The line of each file ``write_again`` changes, and what it then says.
_FIRST_LINE = {
    ".py": (re.compile(r'^( +)with when\("[^"]*"\)', re.M), '{0}with when("{words}")'),
    ".md": (re.compile(r"^\*When\* .*$", re.M), "*When* {words}  "),
    STORY_MAP: (re.compile(r"^(#+)( \(S\) .*)$", re.M), "{0}{1}\n\n{0} (S) Person --> {words}"),
}


def _slug(name: str) -> str:
    return name.lower().replace(" ", "-")


def _folder(sub_epic: str) -> str:
    return f"story_tests/{_slug(_TESTED_EPIC)}/{_slug(sub_epic)}"


def _scenarios_file(sub_epic: str) -> str:
    return f"{_folder(sub_epic)}/{sub_epic.lower().replace(' ', '_')}_story.test.md"


SCENARIOS_FILE = _scenarios_file(_TESTED[0])


@dataclass(frozen=True)
class TimedCall:
    """One tool's answer, as its JSON text, and the seconds CDD worked on it."""

    seconds: float
    answer: str


def write_stories(root: Path) -> None:
    """Write the story map and the scenarios files into the project at root."""
    files = {STORY_MAP: "\n".join(_map_lines()) + "\n"}
    for sub_epic in _TESTED:
        stories = (line for name in _STORIES[:_STORIES_WITH_SCENARIOS] for line in _story_lines(f"{name} For {sub_epic}"))
        files[_scenarios_file(sub_epic)] = "\n".join([f"# Sub-epic: {sub_epic}", "", *stories])
    files[_scenarios_file(_ONLY_IN_CODE)] = "\n".join([f"# Sub-epic: {_ONLY_IN_CODE}", "", *(line for name, count in _SCENARIOS_ONLY_IN_CODE.items() for line in _story_lines(f"{name} For {_ONLY_IN_CODE}", count))])
    for file, text in files.items():
        (root / file).parent.mkdir(parents=True, exist_ok=True)
        (root / file).write_text(text, encoding="utf-8")


def _map_lines() -> list[str]:
    """The story map, each story that holds scenarios linked to them."""
    lines: list[str] = []
    for epic, sold in _EPICS.items():
        lines += [f"# (E) {epic}", ""]
        for sub_epic in (f"{each} {sold}" for each in _SUB_EPICS):
            lines += [f"## (E) {sub_epic}", ""]
            for at, name in enumerate(f"{each} For {sub_epic}" for each in _STORIES):
                linked = f"[{name}](../{_scenarios_file(sub_epic)}#story-{_slug(name)})" if sub_epic in _TESTED and at < _STORIES_WITH_SCENARIOS else name
                lines += [f"### (S) Customer --> {linked}", "", f"The Customer is done once {name.lower()} is kept.", ""]
    return lines


def _story_lines(name: str, scenarios: int = _SCENARIOS) -> list[str]:
    """One story of a scenarios file, each of its scenarios with 6 steps."""
    lines = [f"## Story: {name}", ""]
    for books in range(1, scenarios + 1):
        lines += [
            f"#### Scenario: {name} for {books} books", "",
            f"*Given* a basket of {books} books for {name}  ",
            f"  *And* the Customer has an account for {name} of {books} books  ",
            f"*When* the Customer pays the basket of {books} books for {name}  ",
            f"*Then* the Customer sees the receipt for {name} of {books} books  ",
            f"  *And* the basket for {name} holds none of the {books} books  ",
            f"  *And* the order for {name} lists {books} books", "",
        ]
    return lines


class GeneratedStories:
    """The generated project, served as the cdd server serves one."""

    def __init__(self) -> None:
        self.project = ThrowawayProject()
        self.root = self.project.root
        self._changes = 0
        write_stories(self.root)
        self._write_story_tests()
        (self.root / ".git").mkdir()
        (self.root / _SESSION_FILE).parent.mkdir(parents=True)
        (self.root / _SESSION_FILE).write_text(json.dumps({"name": _SESSION}), encoding="utf-8")
        self._server = ProjectToolsets(project=self.root)
        self._server.start([ToolsetReference.parsed(reference) for reference in _TOOLSETS])
        self._host = McpHost(self._server)
        self._server.invoke("sessions.switch", {"name": _SESSION, "create": True})
        for fidelity, format in _CHOSEN.items():
            self._server.invoke("fidelity-session-output.choose_format", {"session": _SESSION_FILE, "practice": "stories", "fidelity": fidelity, "format": format, "is_chosen": True})
        ToolCall({}, self.root).session.session_graph.current()

    def call(self, tool: str, **arguments: object) -> TimedCall:
        """tool called with arguments as a chat calls it."""
        started = time.perf_counter()
        answered = self._server.answer(tool, ToolCall(arguments, self.root, ToolRequest(tool=tool, mcp_host=self._host, answers_a_chat=True)))
        seconds = time.perf_counter() - started
        return TimedCall(seconds, json.dumps(answered, default=data_of))

    @property
    def python_story_tests(self) -> list[str]:
        """The Python story tests, the largest first."""
        return self._largest_first("*_story.test.py")

    @property
    def scenarios_files(self) -> list[str]:
        """The scenarios files, the largest first."""
        return self._largest_first("*_story.test.md")

    @property
    def five_written_files(self) -> list[str]:
        """Three scenarios files and the two Python story tests that alone hold their stories."""
        return [*self.scenarios_files[:3], *self.python_story_tests[:2]]

    def write_again(self, *files: str) -> str:
        """Write each of files again as a generate leaves it: its first When reworded or, on the story map, a story added
        under its first. Answers the new words, the same in each file, which break a rule of the file's fidelity: a step
        that is one code name, a story test's When that calls no code, a story whose name starts with no verb."""
        self._changes += 1
        words = f"Customer Cart {self._changes}" if STORY_MAP in files else f"writtenAgain{self._changes}"
        for file in files:
            line, written = _FIRST_LINE[Path(file).suffix if file != STORY_MAP else STORY_MAP]
            self._write(file, line.sub(lambda found: written.format(*found.groups(), words=words), self.text(file), count=1))
        return words

    def rename_a_story_by_hand(self) -> str:
        """Change the name of a story that holds scenarios in the story map's file alone, as a person editing it does.
        Answers the new name, which starts with no verb and so breaks a rule of the story map."""
        self._changes += 1
        name = f"Customer Cart {self._changes}"
        self._write(STORY_MAP, re.sub(r"^(### \(S\) Customer --> \[)[^\]]*", rf"\g<1>{name}", self.text(STORY_MAP), count=1, flags=re.M))
        return name

    def edit_waiting_behind_a_hand_edit(self, file: str, edits: list[dict[str, Any]]) -> str:
        """Make edits of file in one batch while another program holds it open, so the file waits with them, and add a
        line to it by hand meanwhile, as a person whose editor had it open does; the file is let go, for graph.synch to
        write the edits joined with that line. A hand edit alone no longer holds an edit back: one in other lines is
        joined with it at once (card 8821c7a75dd6). Answers the words of the last edit."""
        self._changes += 1
        with files_held_open(self.root / file):
            self.call("graph.batch", edits=edits)
            self._write(file, f"{self.text(file)}\n{self.by_hand}\n")
        return edits[-1]["arguments"]["name"]

    @property
    def by_hand(self) -> str:
        """The line the last hand edit added."""
        return f"Written by hand {self._changes}."

    def nodes_saying(self, words: str) -> list[str]:
        """The files of the Stories nodes the graph holds that say words, each once, in order of name."""
        return sorted({node.source.file for node in self._nodes() if node.source is not None and words in (node.name, node.get_fact("text"))})

    def nodes_outside(self, *files: str) -> int:
        """How many Stories nodes the graph holds that are read from none of files."""
        return sum(1 for node in self._nodes() if node.source is not None and node.source.file not in files)

    def step_edits(self, count: int) -> list[dict[str, Any]]:
        """The edits of a batch that changes the words of the first count steps of the scenarios file."""
        self._changes += 1
        self._scenarios_file_opened()
        steps = [node for node in self._nodes() if node.type in ("Given", "When", "Then") and node.source.file == SCENARIOS_FILE]
        return [{"tool": "step.rename", "arguments": {"file": SCENARIOS_FILE, "read_path": step.path, "name": f"the basket is changed {self._changes} at place {at}"}} for at, step in enumerate(steps[:count])]

    def story_edits(self, count: int) -> list[dict[str, Any]]:
        """The edits of a batch that renames the last count stories of the map."""
        self._changes += 1
        stories = [node for node in self._nodes() if node.type == "Story" and node.source is not None and node.source.file == STORY_MAP][-count:]
        return [{"tool": "story.rename", "arguments": {"file": STORY_MAP, "read_path": story.path, "name": f"Pay Later {self._changes} {at}"}} for at, story in enumerate(stories)]

    @property
    def nodes_of_the_scenarios_file(self) -> int:
        """How many stories, scenarios and steps the graph holds from the scenarios file."""
        self._scenarios_file_opened()
        under = f"{_slug(_TESTED_EPIC)}/{_slug(_TESTED[0])}/"
        stories = tuple(under + _slug(f"{name} For {_TESTED[0]}") for name in _STORIES[:_STORIES_WITH_SCENARIOS])
        return sum(1 for node in self._nodes() if node.type in ("Story", "Scenario", "Given", "When", "Then") and node.path.startswith(stories))

    def written_in(self, words: str) -> tuple[int, int]:
        """How many times words are in the scenarios file, and in its story test code."""
        code = "".join(long_path(path).read_text(encoding="utf-8") for path in (self.root / _folder(_TESTED[0])).rglob("*.py"))
        return self.text(SCENARIOS_FILE).count(words), code.count(words)

    def text(self, file: str) -> str:
        return long_path(self.root / file).read_text(encoding="utf-8")

    def close(self) -> None:
        self.project.close()

    def _write(self, file: str, text: str) -> None:
        long_path(self.root / file).write_text(text, encoding="utf-8")

    def _scenarios_file_opened(self) -> None:
        """Have the graph, opened by names, hold the scenarios file's nodes, as a node tool naming the file opens it."""
        ToolCall({}, self.root).session.graph.reads.open_files([self.root / SCENARIOS_FILE])

    def _nodes(self) -> list[Any]:
        return list(ToolCall({}, self.root).session.graph.practices.opened["stories"].reading.in_graph.nodes())

    def _largest_first(self, pattern: str) -> list[str]:
        """The story test files pattern names, the largest first."""
        ordered = sorted((self.root / "story_tests").rglob(pattern), key=lambda path: (-long_path(path).stat().st_size, path.as_posix()))
        return [path.relative_to(self.root).as_posix() for path in ordered]

    def _write_story_tests(self) -> None:
        """Write the Python story tests the scenarios files render to."""
        from cdd_guidance.practices.stories.stories import Stories
        from space.session.sessions import Sessions

        written = Stories(fidelity="scenarios")
        written.work_in(Sessions(self.root).named("main").practices["stories"])
        folders = [_folder(sub_epic) for sub_epic in (*_TESTED, _ONLY_IN_CODE)]
        for path, text in written.fidelities.current.render_files("python", folders, "markdown").content.items():
            (self.root / path).parent.mkdir(parents=True, exist_ok=True)
            (self.root / path).write_text(text, encoding="utf-8")
        (self.root / _scenarios_file(_ONLY_IN_CODE)).unlink()
