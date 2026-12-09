from __future__ import annotations

import json
from pathlib import Path

from expects import equal, expect

from harness.agent_tools.agent_tools import ToolsetReference
from harness.agent_tools.tool_call import ToolCall, ToolRequest
from harness.installation.data_class import data_of
from harness.installation.repository_toolsets import RepositoryToolsets

RepositoryToolsets(Path(__file__).resolve().parents[4]).ensure_import_path()

import cdd_guidance.practices  # noqa: E402,F401 - registers the practices with the practice catalogue
from harness.mcp.mcp_server import ProjectToolsets  # noqa: E402
from space.session.spec_support.throwaway_project import ThrowawayProject  # noqa: E402
from story_test import and_, given, scenario, story, then, when  # noqa: E402

# Epic: Map Work Into Knowledge Graph
# Sub-epic: Write Edits To Active Formats
# Map: ../../../../.context/story-map.md
# Scenarios: write_node_edit_to_markdown_story.test.md#story-write-node-edit-to-markdown
# The Scenario Outline runs once for each practice whose nodes write their own markdown lines; the practices still to
# come (UX, BDD) join it as each is built (Increment 12 of the thin slice).

SESSION = "write-markdown"
SESSION_FILE = f".sessions/{SESSION}/session.json"
TOOLSETS = (
    "space.session.sessions:Sessions",
    "space.session.practices.practice_session_output:FidelitySessionOutput",
    "harness.graph.graph:Graph",
    "cdd_guidance.practices.stories.model.story_map:StoryMap",
    "cdd_guidance.practices.stories.model.story_map:Story",
    "cdd_guidance.practices.clean_engineering.model.base_class_model:OoadClass",
    "cdd_guidance.practices.ddd.model.nodes:Aggregate",
    "cdd_guidance.practices.bdd.model.bdd_model:BddModel",
)
STORY_MAP = ".context/story-map.md"
STORY_MAP_TEXT = """# (E) Sell Books
## (E) Fill Cart
### (S) Shopper --> Add Book
### (S) Shopper --> Remove Book
"""
CLASS_MODEL = "harness/graph/.context/change-log-persistence-model.md"
CLASS_MODEL_TEXT = """# Change Log Persistence Model

## ChangeLog

The session's record of every edit, see [ChangeLog](#changelog).

+ append(change: NodeChange): NodeChange
- _write(change: NodeChange): None

## NodeChange <<Value Object>>

One edit to the model.

+ position: int
"""
DOMAIN_MODEL = ".context/domain-model.md"
# The bookshop's domain model, whose Ordering context holds the aggregate Order under its `### Order` heading.
DOMAIN_MODEL_TEXT = (Path(__file__).resolve().parents[4] / "cdd_guidance/practices/ddd/model/_examples/trip/domain-model.md").read_text(encoding="utf-8")


BDD_REALIZATION = ".context/change-log-bdd-realization.md"
# The realization of the change log's spec, the spec's source until it is written in code; its title names the spec.
BDD_REALIZATION_TEXT = """# BDD Realization — change log

Fidelity: realization

The spec tree of `harness/graph/change_log_spec.py`, each `it should` with the operations it calls. `->` is a call.

## behavior driven development:

<!-- spec: harness/graph/change_log_spec.py -->

### the change log a graph keeps its edits in

#### that an edit is appended

```
-> ChangeLog.append(change)
it should give the change the next position
```
"""


class MarkdownProject:
    """A throwaway project holding one practice's markdown file, whose node tools run on a cdd server's toolsets as an
    agent's chat calls them, with markdown chosen for the fidelity that writes the file."""

    def __init__(self, file: str, text: str, practice: str, fidelity: str) -> None:
        self.root = ThrowawayProject().root
        (self.root / ".git").mkdir()
        session = self.root / ".sessions" / SESSION
        session.mkdir(parents=True)
        (session / "session.json").write_text(json.dumps({"name": SESSION}), encoding="utf-8")
        self.file = file
        self.text = text
        (self.root / file).parent.mkdir(parents=True, exist_ok=True)
        (self.root / file).write_text(text, encoding="utf-8")
        self.server = ProjectToolsets(project=self.root)
        self.server.start([ToolsetReference.parsed(reference) for reference in TOOLSETS])
        self.server.invoke("sessions.switch", {"name": SESSION, "create": True})
        self.server.invoke("fidelity-session-output.choose_format", {"session": SESSION_FILE, "practice": practice, "fidelity": fidelity, "format": "markdown", "is_chosen": True})

    def call_from_chat(self, tool: str, **arguments: str) -> dict:
        """tool called as an agent in a chat calls it, as the cdd server answers a chat's call."""
        answered = self.server.answer(tool, ToolCall(arguments, self.root, ToolRequest(tool=tool, answers_a_chat=True)))
        return json.loads(json.dumps(answered, default=data_of))

    @property
    def written(self) -> str:
        return (self.root / self.file).read_text(encoding="utf-8")

    @property
    def markdown_passed(self) -> int:
        """The last change of the session's change log the markdown format has written."""
        return ToolCall({}, self.root).session.graph.changes.position_of("markdown")

    @property
    def last_change(self) -> int:
        return ToolCall({}, self.root).session.graph.changes.last_position

    def lines_changed(self) -> list[tuple[str, str]]:
        """Each line of the file that differs from what it was written with, as it was and as it is."""
        return [(before, after) for before, after in zip(self.text.splitlines(), self.written.splitlines()) if before != after]


# Story: Write Node Edit To Markdown
# Actor: Agent
with story("Write Node Edit To Markdown"):
    with scenario("Each practice writes its node's edit on the node's own lines in its markdown file | Stories | story Add Book | .context/story-map.md"):
        with given("the markdown format is active for the Stories practice"):
            self.project = MarkdownProject(STORY_MAP, STORY_MAP_TEXT, "stories", "story_map")
        with and_(".context/story-map.md holds the story Add Book on its own lines"):
            pass
        with when("the Agent renames the story Add Book through its node tool"):
            # Agent -> story.rename -> StoryNode.persist(change) -> OutlineNodeLines.renamed -> ChangeLog.passed("markdown")
            self.project.call_from_chat("story.rename", file=STORY_MAP, read_path="sell-books/fill-cart/add-book", name="Add One Book")
        with then(".context/story-map.md holds the new name on the story Add Book's own lines"):
            expect(self.project.written.splitlines()[2]).to(equal("### (S) Shopper --> Add One Book"))
        with and_("every other line of .context/story-map.md is as it was"):
            expect(self.project.lines_changed()).to(equal([("### (S) Shopper --> Add Book", "### (S) Shopper --> Add One Book")]))
        with and_("the markdown format has passed the rename in the Change Log"):
            expect(self.project.markdown_passed).to(equal(self.project.last_change))

    with scenario("Each practice writes its node's edit on the node's own lines in its markdown file | Clean Engineering | class ChangeLog | harness/graph/.context/change-log-persistence-model.md"):
        with given("the markdown format is active for the Clean Engineering practice"):
            self.project = MarkdownProject(CLASS_MODEL, CLASS_MODEL_TEXT, "clean_engineering", "model")
        with and_("harness/graph/.context/change-log-persistence-model.md holds the class ChangeLog on its own lines"):
            pass
        with when("the Agent renames the class ChangeLog through its node tool"):
            # Agent -> ooad-class.rename -> PersistentNode.persist(change) -> MarkdownOoadClass.renamed_on_own_lines
            #   -> NodeLines.first_written_over -> NodeNames.call -> ChangeLog.passed("markdown")
            self.project.call_from_chat("ooad-class.rename", file=CLASS_MODEL, read_path="change-log", name="ChangeJournal")
        with then("harness/graph/.context/change-log-persistence-model.md holds the new name on the class ChangeLog's own lines"):
            expect(self.project.written.splitlines()[2]).to(equal("## ChangeJournal"))
        with and_("every other line of harness/graph/.context/change-log-persistence-model.md is as it was"):
            expect(self.project.lines_changed()).to(equal([("## ChangeLog", "## ChangeJournal")]))
        with and_("the markdown format has passed the rename in the Change Log"):
            expect(self.project.markdown_passed).to(equal(self.project.last_change))

    with scenario("Each practice writes its node's edit on the node's own lines in its markdown file | DDD | aggregate Order | .context/domain-model.md"):
        with given("the markdown format is active for the DDD practice"):
            self.project = MarkdownProject(DOMAIN_MODEL, DOMAIN_MODEL_TEXT, "ddd", "model")
        with and_(".context/domain-model.md holds the aggregate Order on its own lines"):
            pass
        with when("the Agent renames the aggregate Order through its node tool"):
            # Agent -> aggregate.rename -> PersistentNode.persist(change) -> Aggregate.renamed_on_own_lines
            #   -> NodeLines.heading_renamed -> NodeNames.call -> ChangeLog.passed("markdown")
            self.project.call_from_chat("aggregate.rename", file=DOMAIN_MODEL, read_path="ordering/order", name="Purchase")
        with then(".context/domain-model.md holds the new name on the aggregate Order's own lines"):
            expect(self.project.lines_changed()).to(equal([("### Order", "### Purchase")]))
        with and_("every other line of .context/domain-model.md is as it was"):
            expect(len(self.project.written.splitlines())).to(equal(len(DOMAIN_MODEL_TEXT.splitlines())))
        with and_("the markdown format has passed the rename in the Change Log"):
            expect(self.project.markdown_passed).to(equal(self.project.last_change))

    with scenario("Each practice writes its node's edit on the node's own lines in its markdown file | BDD | spec change log | .context/change-log-bdd-realization.md"):
        with given("the markdown format is active for the BDD practice"):
            self.project = MarkdownProject(BDD_REALIZATION, BDD_REALIZATION_TEXT, "bdd", "realization")
        with and_(".context/change-log-bdd-realization.md holds the spec change log on its own lines"):
            pass
        with when("the Agent renames the spec change log through its node tool"):
            # Agent -> spec.rename -> PersistentNode.persist(change) -> BddModel.renamed_on_own_lines
            #   -> NodeLines.heading_renamed -> NodeNames.call -> ChangeLog.passed("markdown")
            self.project.call_from_chat("spec.rename", file=BDD_REALIZATION, read_path="change-log", name="graph change log")
        with then(".context/change-log-bdd-realization.md holds the new name on the spec change log's own lines"):
            expect(self.project.lines_changed()).to(equal([("# BDD Realization — change log", "# BDD Realization — graph change log")]))
        with and_("every other line of .context/change-log-bdd-realization.md is as it was"):
            expect(len(self.project.written.splitlines())).to(equal(len(BDD_REALIZATION_TEXT.splitlines())))
        with and_("the markdown format has passed the rename in the Change Log"):
            expect(self.project.markdown_passed).to(equal(self.project.last_change))
