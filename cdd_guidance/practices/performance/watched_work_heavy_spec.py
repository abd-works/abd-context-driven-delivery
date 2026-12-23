"""The targets CDD's own scenarios and its server write, read as the cdd server reads them when it starts: each size of
work the server watches is held by one, so a scenario renamed or moved without its watch is found here."""
import sys
from pathlib import Path
from types import SimpleNamespace

_REPO = Path(__file__).resolve().parents[3]
if str(_REPO) not in sys.path:
    sys.path.insert(0, str(_REPO))

from expects import be_below, equal, expect
from mamba import before, context, description, it

from harness.installation.repository_toolsets import RepositoryToolsets

RepositoryToolsets(_REPO).ensure_import_path()

import cdd_guidance.practices  # noqa: E402,F401 - registers the practices with the practice catalogue
from cdd_guidance.practices.performance.watched_work import CallsWork, written_targets  # noqa: E402
from harness.agent_tools.tool_call import ToolCall, ToolRequest  # noqa: E402
from harness.mcp.server_watch import SERVER_WATCH, ServerWatch  # noqa: E402
from harness.process.process_memory import own_private_megabytes  # noqa: E402

STORY_MAP = ".context/story-map.md"
# The most reading the targets may add to the server's memory: read in it, they added about 180 MB (2026-12-23).
_MOST_MEGABYTES_ADDED = 20


# A host whose every tool is a practice's node tool.
_NODE_TOOLS = SimpleNamespace(checkout_toolsets=SimpleNamespace(enrolled=lambda tool: SimpleNamespace(toolset=SimpleNamespace(practice_class=object))))


def _call(tool: str, **arguments: object) -> ToolCall:
    return ToolCall(arguments, _REPO, ToolRequest(tool=tool, mcp_host=_NODE_TOOLS, answers_a_chat=True))


with description("the targets the cdd server reads as it starts") as self:
    with before.all:
        # As the server reads them, first, before this process builds a graph of its own.
        before_reading = own_private_megabytes()
        reader = ServerWatch()
        held = []
        reader.hold_to = held.extend
        reader.reads_targets_with(SERVER_WATCH._read_targets)
        reader._started()
        self.megabytes_added = own_private_megabytes() - before_reading
        self.read_by_server = held
        self.targets = {(target.node_path, target.dataset) for target in held}

        def without_target(works: list) -> list[str]:
            return [work.node_path for work in works if (work.node_path, work.dataset) not in self.targets]

        self.without_target = without_target

    with context("for the work of a chat's call, at each size that is watched"):
        with it("should hold one node edit, and each batch of them"):
            calls = [_call("story.rename", read_path="sell-books"), *(_call("graph.batch", edits=[{}] * edits) for edits in (5, 20, 50))]
            expect(self.without_target([CallsWork().of(call) for call in calls])).to(equal([]))

        with it("should hold each refresh and each check of written files"):
            files = [["cart.py"], ["cart.py"] * 5]
            works = CallsWork()
            # The first time the map is named it counts as one with a story renamed, the second as the map as it was.
            calls = [_call("graph.refresh", paths=paths) for paths in (*files, [STORY_MAP], [STORY_MAP])]
            calls += [_call("validate.validate", guidance="stories-scenarios", paths=paths) for paths in (*files, [STORY_MAP])]
            expect(self.without_target([works.of(call) for call in calls])).to(equal([]))

    with context("for the server's threads"):
        with it("should hold the seconds a call, short or long, may run Python"):
            watch, call = ServerWatch(), _call("board.show")
            expect(self.without_target([watch.thread_held(call), watch.long_thread_held(call)])).to(equal([]))

    with context("for the answer of a call with no target of its own"):
        with it("should hold the seconds it takes, short or long, its waits included"):
            watch, call = ServerWatch(), _call("board.show")
            expect(self.without_target([watch.answered(call), watch.long_answered(call)])).to(equal([]))

    with context("for the server's memory"):
        with it("should hold what it keeps for each repository"):
            expect(self.without_target([ServerWatch().repository_memory()])).to(equal([]))

    with context("read in a process of their own"):
        with it("should leave the server's memory as it was"):
            expect(self.megabytes_added).to(be_below(_MOST_MEGABYTES_ADDED))

        with it("should be the targets the scenarios and the server's operations write"):
            expect(self.read_by_server).to(equal(written_targets()))
