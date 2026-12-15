"""What each call the cdd server answers does that a speed target of CDD's own holds, and those targets as the knowledge
graph holds them. The server's watch (harness/mcp/server_watch.py) holds each such call to its target while it runs."""
from __future__ import annotations

import re
from pathlib import Path

from cdd_guidance.practices.performance.graph_overlay import PerformanceOverlay
from cdd_guidance.practices.stories.model.story_map_files import is_story_map_file
from harness.agent_tools.tool_call import ToolCall, ToolRequest
from harness.mcp.server_watch import SERVER_WATCH
from harness.metrics.limit_break import WatchedWork
from harness.metrics.target import Target

# CDD's own checkout, whose scenarios write the targets.
CHECKOUT = Path(__file__).resolve().parents[3]

# The stories whose scenarios write them, each with its scenarios file, and the module whose operations hold the server's
# own. The limits stand in those files alone; what stands here is which scenario shows each size of work.
_EDIT = "map-work-into-knowledge-graph/record-graph-changes/keep-node-edit-in-change-log"
_REFRESH = "connect-sessions-across-channels-and-apps/check-work-in-generate/refresh-graph-after-generate"
_CHECK = "map-work-into-knowledge-graph/edit-each-practice-graph-using-agentic-operations/edit-and-validate-stories-nodes"
SCENARIOS_FILES = (
    f"story_tests/{_EDIT}/keep_node_edit_in_change_log_story.test.md",
    "story_tests/connect-sessions-across-channels-and-apps/check-work-in-generate/check_work_in_generate_story.test.md",
    f"story_tests/{_CHECK}/edit_and_validate_stories_nodes_story.test.md",
)
SERVER_WATCH_FILE = "harness/mcp/server_watch.py"

_ONE_EDIT = (f"{_EDIT}/a-single-node-edit-answers-the-person-before-the-formats-files-are-written/step-3", "cdd-stories-every-practice")
# The most edits of a batch each scenario holds.
_BATCHES = {edits: (f"{_EDIT}/a-batch-of-{edits}-node-edits-is-answered-with-its-files-written/step-3", "cdd-stories-250-node-scenarios-file") for edits in (5, 20, 50)}
# The most written files each scenario of a refresh or a check holds, {done} being "refreshed" or "checked".
_FILES = {
    1: ("one-written-python-story-test-is-{done}", "cdd-stories-one-python-story-test"),
    5: ("five-written-files-are-{done}-together", "cdd-stories-five-written-files"),
}
_STORY_MAP = ("the-written-story-map-is-{done}", "cdd-story-map")
_STORY_RENAMED = ("the-story-map-with-one-story-renamed-by-hand-is-{done}", "cdd-story-map-one-story-renamed")

# The node tools that change no node: they show a story map, open it or switch a format on.
_CHANGE_NO_NODE = ("show", "open_in_session", "activate_format")
_HEADING = re.compile(r"^(#+) (\([ES]\).*?)\s*$", re.MULTILINE)


class MapHeadings:
    """The epics and stories each story map file wrote when it was last refreshed or checked, so a story renamed or moved
    in the file by hand, whose tests are read again with it, is told from one added. A map not seen before counts as one
    whose story was renamed, since nothing says it was not."""

    def __init__(self) -> None:
        self._seen: dict[Path, set[str]] = {}

    def lost_any(self, map: Path) -> bool:
        """Whether an epic or a story map wrote the last time is no longer where it was."""
        try:
            now = self._headings(map.read_text(encoding="utf-8"))
        except OSError:
            return True
        before, self._seen[map] = self._seen.get(map), now
        return before is None or not before <= now

    @staticmethod
    def _headings(text: str) -> set[str]:
        """Each epic and story text writes, under those above it."""
        above: list[str] = []
        headings = set()
        for marks, words in _HEADING.findall(text):
            above = [*above[:len(marks) - 1], words]
            headings.add(" > ".join(above))
        return headings


class CallsWork:
    """The work of a call that edits, refreshes or checks nodes, by its size: the step that writes the target of that
    size, and the dataset. A refresh or a check that names files no scenario holds, such as more of them than the
    largest shows, is held to the 30 seconds of any call (*ServerWatch* ``answered``), though its tool may take minutes
    over a whole repository (the person, 2026-12-15); any other call larger than the largest size has no target, so none
    is named."""

    def __init__(self) -> None:
        self._maps = MapHeadings()

    def of(self, call: ToolCall) -> WatchedWork | None:
        tool = call.request.tool
        if tool == "graph.batch":
            edits = len(call.arguments.get("edits") or ())
            return self._work(call, self._holding(_BATCHES, edits), "node edits", f"{tool} of {_counted(edits, 'edit')}")
        if tool == "graph.refresh":
            return self._of_files(call, _REFRESH, "refreshed", "graph refreshes") or self._of_any_files(call)
        if tool == "graph.load_files":
            return self._of_any_files(call)
        if tool in ("validate.validate", "session.check_changed_artifact"):
            alone = self._of_files(call, _CHECK, "checked", "checks of written files") if self._checks_files_alone(call) else None
            return alone or self._of_any_files(call)
        if self._is_node_edit(call):
            return self._work(call, _ONE_EDIT, "node edits", f"{tool} of {call.arguments.get('read_path') or call.arguments.get('file') or 'one node'}")
        return None

    def _of_files(self, call: ToolCall, story: str, done: str, area: str) -> WatchedWork | None:
        """A refresh or a check of the files call names, as the scenario of story that shows so many files holds it."""
        files = self._files_named(call)
        if not files:
            return None
        if len(files) == 1 and is_story_map_file(files[0]) and files[0].suffix == ".md":
            shown = _STORY_RENAMED if self._maps.lost_any(files[0]) else _STORY_MAP
        else:
            shown = self._holding(_FILES, len(files))
        if shown is None:
            return None
        scenario, dataset = shown
        names = ", ".join(file.name for file in files)
        return self._work(call, (f"{story}/{scenario.format(done=done)}/step-3", dataset), area, f"{call.request.tool} of {_counted(len(files), 'file')} ({names})")

    @staticmethod
    def _files_named(call: ToolCall) -> list[Path]:
        """The files call names; none when it names none, or a folder, which holds any number of files."""
        named = call.arguments.get("paths") or call.arguments.get("files") or call.arguments.get("path") or []
        files = [call.project / path for path in ([named] if isinstance(named, str) else named)]
        return files if all(file.suffix for file in files) else []

    def _of_any_files(self, call: ToolCall) -> WatchedWork | None:
        """What any call is held to, for one that names files; none for one that names none, which may take as long as its
        tool says."""
        return SERVER_WATCH.answered(call) if self._files_named(call) else None

    @staticmethod
    def _holding(sizes: dict[int, tuple[str, str]], size: int) -> tuple[str, str] | None:
        """What shows the smallest of sizes that holds size; none for no size, or one larger than all."""
        return next((shown for most, shown in sorted(sizes.items()) if 0 < size <= most), None)

    @staticmethod
    def _work(call: ToolCall, shown: tuple[str, str] | None, area: str, action: str) -> WatchedWork | None:
        return WatchedWork(shown[0], shown[1], area, action=action, asked_by=call.chat_id) if shown is not None else None

    @staticmethod
    def _checks_files_alone(call: ToolCall) -> bool:
        """Whether a check reads the files it names and nothing else, for one practice: one that walks a saved graph, the
        whole working copy or several practices is a larger piece of work, which no scenario shows."""
        arguments = call.arguments
        if call.request.tool == "session.check_changed_artifact":
            return True
        guidance = arguments.get("guidance")
        return bool(arguments.get("paths")) and not arguments.get("graph") and not arguments.get("judge_all") and (not isinstance(guidance, list) or len(guidance) == 1)

    @staticmethod
    def _is_node_edit(call: ToolCall) -> bool:
        host, tool = call.request.mcp_host, call.request.tool
        enrolled = host.checkout_toolsets.enrolled(tool) if host is not None else None
        return enrolled is not None and getattr(enrolled.toolset, "practice_class", None) is not None and tool.rpartition(".")[2] not in _CHANGE_NO_NODE


def _counted(count: int, of: str) -> str:
    return f"{count} {of}" if count == 1 else f"{count} {of}s"


def written_targets() -> list[Target]:
    """The targets CDD's own scenarios and its server's operations write, read through a knowledge graph of those few
    files, in a worker process, so the server goes on answering every chat meanwhile."""
    from harness.graph.graph import Graph

    call = ToolCall(project=CHECKOUT, request=ToolRequest(answers_a_chat=True))
    targets: list[Target] = []
    for practice, files in (("stories", SCENARIOS_FILES), ("clean_engineering", (SERVER_WATCH_FILE,))):
        graph = Graph()
        try:
            graph.load_files(str(CHECKOUT), [practice], [file for file in files if (CHECKOUT / file).is_file()], call=call)
            targets.extend(target for _, target in PerformanceOverlay.targets_in(graph))
        finally:
            graph.build.stop_worker()
    return targets
