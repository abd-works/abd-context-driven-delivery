"""What a call the cdd server answers does that one of CDD's own targets holds, by its size."""
import re
import sys
from importlib import import_module
from pathlib import Path
from types import SimpleNamespace

_REPO = Path(__file__).resolve().parents[3]
if str(_REPO) not in sys.path:
    sys.path.insert(0, str(_REPO))

from expects import be_none, contain, equal, expect
from mamba import after, before, context, description, it

from cdd_guidance.practices.performance.watched_work import _BATCHES, _FILES, _ONE_EDIT, _STORY_MAP, _STORY_RENAMED, CHECKOUT, SCENARIOS_FILES, CallsWork
from harness.agent_tools.chat_pointer import ChatPointer
from harness.agent_tools.tool_call import ToolCall, ToolRequest
from harness.annotations.name import Name
from harness.mcp.mcp_annotations import LongCall
from space.session.spec_support.spec_folders import SPEC_FOLDERS

STORY_MAP = ".context/story-map.md"
MAP_TEXT = "# (E) Sell Books\n\n## (E) Check Out\n\n### (S) Customer --> Pay By Card\n\n### (S) Customer --> Pay By Voucher\n"


class _Server:
    """The host answering the calls, which knows the node tools of one practice class and one tool of no practice."""

    def __init__(self) -> None:
        node, other = (SimpleNamespace(toolset=SimpleNamespace(practice_class=each)) for each in (object, None))
        tools = {"story.rename": node, "story-map.show": node, "board.show": other}
        self.checkout_toolsets = SimpleNamespace(enrolled=tools.get)


# The tools whose ordinary work can take more than 10 seconds, by the class that gives each: one opens a worktree, reads
# many files, walks an application, or writes every drawing a change reached.
_TAKES_MINUTES = {
    "cdd_guidance.actions.validate.validate:Validate": ("validate",),
    "cdd_guidance.actions.render.render:Render": ("render",),
    "cdd_guidance.context_setup.context_setup:ContextSetup": ("convert", "smoke_test", "scout_app", "complete_capture"),
    "cdd_guidance.context_setup.context_index:ContextIndex": ("embed",),
    "harness.catalog_generator.catalog_generator:Catalog": ("generate_catalog",),
    "harness.graph.graph:Graph": ("synch", "load_files", "refresh", "load_working_copy"),
    "space.session.sessions:Sessions": ("switch",),
    "space.kanban.backlog_item:BacklogItem": ("start", "start_under"),
    "space.kanban.ticket:Ticket": ("activate", "close", "archive", "delete"),
}


with description("a tool of CDD whose ordinary work takes minutes"):
    # The judge, 2026-12-15: a first validate of this repository took 223 s and would have been told as slow at 30 s.
    with it("should say so, so it is told as slow only after minutes"):
        unsaid = [f"{name}.{operation}" for name, operations in _TAKES_MINUTES.items() for operation in operations if not LongCall.annotates(getattr(getattr(import_module(name.split(":")[0]), name.split(":")[1]), operation))]
        expect(unsaid).to(equal([]))


with description("a scenario whose Then step writes a target the cdd server is held to"):
    # One edit was held to no target of its own from the day its scenario was renamed.
    with it("should be in its scenarios file under the name the work names"):
        written = {Name(heading).kebab for file in SCENARIOS_FILES for heading in re.findall(r"^#### Scenario(?: Outline)?: (.+?)\s*$", (CHECKOUT / file).read_text(encoding="utf-8"), re.MULTILINE)}
        named = {path.split("/")[-2] for path, _ in (_ONE_EDIT, *_BATCHES.values())}
        named |= {scenario.format(done=done) for scenario, _ in (*_FILES.values(), _STORY_MAP, _STORY_RENAMED) for done in ("refreshed", "checked")}
        expect(named - written).to(equal(set()))


with description("the work of a call the cdd server answers") as self:
    with before.each:
        self.made = SPEC_FOLDERS.since()
        self.project = Path(SPEC_FOLDERS.made(prefix="watched-"))
        self.works = CallsWork()

        def work(tool: str, **arguments: object):
            return self.works.of(ToolCall(arguments, self.project, ToolRequest(tool=tool, chat=ChatPointer("ada"), mcp_host=_Server(), answers_a_chat=True)))

        def scenario(tool: str, **arguments: object) -> str | None:
            """The scenario whose Then step writes the target of the call; none when no target holds it."""
            named = work(tool, **arguments)
            return named.node_path.split("/")[-2] if named is not None else None

        self.work, self.scenario = work, scenario

    with after.each:
        self.made.remove()

    with context("that edits nodes"):
        with it("should be held to the target of one edit for a node tool"):
            expect(self.scenario("story.rename", read_path="sell-books/pay")).to(equal("a-single-node-edit-answers-the-person-before-its-drawings-are-drawn"))

        with it("should name the tool, the node and the chat that asked"):
            named = self.work("story.rename", read_path="sell-books/pay")
            expect([named.action, named.asked_by, named.area]).to(equal(["story.rename of sell-books/pay", "ada", "node edits"]))

        with it("should be held to the target of the smallest batch that holds its edits"):
            expect([(self.scenario("graph.batch", edits=[{}] * edits) or "none").split("-node")[0] for edits in (1, 5, 6, 20, 21, 50, 51)]).to(
                equal(["a-batch-of-5", "a-batch-of-5", "a-batch-of-20", "a-batch-of-20", "a-batch-of-50", "a-batch-of-50", "none"]))

    with context("that refreshes written files"):
        with it("should be held to the target of as many files"):
            expect([self.scenario("graph.refresh", paths=["cart.py"] * files) for files in (1, 2, 5)]).to(
                equal(["one-written-python-story-test-is-refreshed", "five-written-files-are-refreshed-together", "five-written-files-are-refreshed-together"]))

        with it("should be held to none for a folder, which holds any number of files"):
            expect(self.work("graph.refresh", paths=["src"])).to(be_none)

    with context("that refreshes the story map"):
        with before.each:
            self.map = self.project / STORY_MAP
            self.map.parent.mkdir()
            self.map.write_text(MAP_TEXT, encoding="utf-8")
            self.first = self.scenario("graph.refresh", paths=[STORY_MAP])

            def written(text: str) -> str | None:
                self.map.write_text(text, encoding="utf-8")
                return self.scenario("graph.refresh", paths=[STORY_MAP])

            self.written = written

        with it("should be held the first time to the target of a map with a story renamed, since nothing says none was"):
            expect(self.first).to(equal("the-story-map-with-one-story-renamed-by-hand-is-refreshed"))

        with it("should be held to the story map's own target once a story is added to it"):
            expect(self.written(MAP_TEXT + "\n### (S) Customer --> Pay By Phone\n")).to(equal("the-written-story-map-is-refreshed"))

        with it("should be held to the target of a story renamed once one is"):
            expect(self.written(MAP_TEXT.replace("Pay By Card", "Pay With Card"))).to(equal("the-story-map-with-one-story-renamed-by-hand-is-refreshed"))

        with it("should be held to that target once a story is moved under another epic"):
            moved = MAP_TEXT.replace("\n### (S) Customer --> Pay By Voucher\n", "\n## (E) Give Books\n\n### (S) Customer --> Pay By Voucher\n")
            expect(self.written(moved)).to(equal("the-story-map-with-one-story-renamed-by-hand-is-refreshed"))

    with context("that checks written files"):
        with it("should be held to the target of as many files"):
            expect([self.scenario("validate.validate", guidance="stories-scenarios", paths=["cart.md"] * files) for files in (1, 3)]).to(
                equal(["one-written-python-story-test-is-checked", "five-written-files-are-checked-together"]))

        with it("should be held to the target of one file for the check after an edit"):
            expect(self.work("session.check_changed_artifact", path="cart.md").action).to(contain("1 file (cart.md)"))

        # The person, 2026-12-15: a call that takes 10 seconds or more is a failure, whatever its tool may take over a
        # whole repository.
        with it("should be held to the 10 seconds of any call when it names files no scenario holds"):
            wider = ({"paths": ["cart.md"] * 6}, {"paths": ["cart.md"], "judge_all": True}, {"paths": ["cart.md"], "guidance": ["stories", "ddd"]})
            held = [self.work("validate.validate", **{"guidance": "stories-scenarios", **each}) for each in wider]
            held += [self.work("graph.refresh", paths=["cart.md"] * 6), self.work("graph.load_files", files=["cart.py"])]
            expect([each.node_path for each in held]).to(equal(["harness/mcp/server-watch/answered"] * 5))

        with it("should be held to none when it names no file or a folder, which may take as long as its tool says"):
            over_all = [self.work("validate.validate", guidance="stories-scenarios", paths=paths) for paths in (None, ["src"])]
            expect([*over_all, self.work("graph.refresh", paths=["src"])]).to(equal([None] * 3))

    with context("that edits, refreshes and checks nothing"):
        with it("should be held to no target of its own"):
            expect([self.work(tool) for tool in ("board.show", "story-map.show", "graph.inventory")]).to(equal([None] * 3))
