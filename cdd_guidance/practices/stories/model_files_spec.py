"""Stories' model files are changed only through its node tools: each fidelity names the node tools that change the node
types it writes, and a hand edit of the story map or a scenarios file is refused, naming those tools."""

import json
import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[3]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from expects import be_empty, contain, equal, expect
from mamba import after, before, context, description, it

from cdd_guidance.practices.bdd.bdd import Bdd
from cdd_guidance.practices.clean_engineering.clean_engineering import CleanEngineering
from cdd_guidance.practices.ddd.ddd import Ddd
from cdd_guidance.practices.stories.stories import Stories
from harness.hooks.hook_server import HookPayload
from space.session.spec_support.spec_folders import SPEC_FOLDERS

STORY_MAP = ".context/story-map.md"
SCENARIOS = "story_tests/sell-books/fill-cart/add-book-to-cart/add_book_to_cart_story.test.md"
STORY_TEST = "story_tests/sell-books/fill-cart/add-book-to-cart/add_book_to_cart_story.test.py"


def _project(refuses: bool) -> str:
    """A project of its own whose `.context/config.json` refuses hand edits, or says nothing of them."""
    root = Path(SPEC_FOLDERS.made())
    (root / ".context").mkdir()
    (root / ".context" / "config.json").write_text(json.dumps({"refuse_hand_edits": True} if refuses else {}), encoding="utf-8")
    return str(root)


def _edit_of(path: str, project: str, tool: str = "Edit") -> HookPayload:
    return HookPayload({"hook_event_name": "preToolUse", "tool_name": tool, "cwd": project, "tool_input": {"file_path": path, "old_string": "a", "new_string": "b"}})


with description("Stories model files"):
    with before.all:
        self.made = SPEC_FOLDERS.since()
        self.refusing = _project(refuses=True)
        self.allowing = _project(refuses=False)
        self.stories = Stories()

    with after.all:
        made = getattr(self, "made", None)
        if made is not None:
            made.remove()

    with context("with the story map fidelity"):
        with before.all:
            self.tools = self.stories.node_tools.of_fidelity("story_map")

        with it("should name the tools that add, rename, move and remove a story"):
            expect(self.tools).to(contain("epic.new_story", "story.rename", "story.move_before", "story.remove"))

        with it("should name the tools that add an epic and a sub-epic"):
            expect(self.tools).to(contain("story-map.new_epic", "epic.new_epic"))

        with it("should name no scenario or step tool"):
            expect([tool for tool in self.tools if tool.startswith(("scenario.", "step."))]).to(be_empty)

    with context("with the scenarios fidelity"):
        with before.all:
            self.tools = self.stories.node_tools.of_fidelity("scenarios")

        with it("should name the scenario, step and example tools"):
            expect(self.tools).to(contain("story.new_scenario", "scenario.new_step", "step.new_continuation", "example.rename"))

        with it("should name no tool that adds a story"):
            expect(self.tools).not_to(contain("epic.new_story"))

    with context("that is asked about a hand edit"):
        with it("should refuse the story map, naming it as the Stories practice's model"):
            expect(self.stories.hand_edit_refusal(STORY_MAP)).to(contain(STORY_MAP, "Stories"))

        with it("should list the story map's node tools in the refusal"):
            expect(self.stories.hand_edit_refusal(STORY_MAP)).to(contain("epic.new_story", "story.rename", "story.move_before", "story.remove"))

        with it("should refuse the story map named by an absolute Windows path"):
            expect(self.stories.hand_edit_refusal("C:\\work\\shop\\.context\\story-map.md")).to(contain("epic.new_story"))

        with it("should refuse a scenarios file, listing the scenario tools"):
            expect(self.stories.hand_edit_refusal(SCENARIOS)).to(contain("scenario.new_step", "step.new_continuation"))

        with it("should allow a file no practice declares"):
            expect(self.stories.hand_edit_refusal("README.md")).to(equal(""))

        with it("should allow a story test, whose bodies are code written by hand"):
            expect(self.stories.hand_edit_refusal(STORY_TEST)).to(equal(""))

        with it("should allow the story map drawing, which a render writes"):
            expect(self.stories.hand_edit_refusal(".context/story-map.drawio")).to(equal(""))

    with context("that hears the agent's edit before it runs, in a project that says nothing of hand edits"):
        with it("should let an Edit of the story map run, since hand edits are refused only when the project asks"):
            expect(self.stories.refuse_hand_edit(_edit_of(STORY_MAP, self.allowing))).to(equal({}))

    with context("that hears the agent's edit before it runs, in a project that refuses hand edits"):
        with it("should deny an Edit of the story map"):
            expect(self.stories.refuse_hand_edit(_edit_of(STORY_MAP, self.refusing))["permission"]).to(equal("deny"))

        with it("should tell the agent the node tools to use"):
            expect(self.stories.refuse_hand_edit(_edit_of(STORY_MAP, self.refusing, "Write"))["agent_message"]).to(contain("epic.new_story"))

        with it("should let an Edit of a file no practice declares run"):
            expect(self.stories.refuse_hand_edit(_edit_of("README.md", self.refusing))).to(equal({}))

        with it("should let a Read of the story map run"):
            expect(self.stories.refuse_hand_edit(_edit_of(STORY_MAP, self.refusing, "Read"))).to(equal({}))

    with context("with the instructions of its fidelities"):
        with it("should list the story map's node tools in the story map fidelity's instructions"):
            expect(self.stories.fidelities["story_map"].instructions).to(contain("epic.new_story"))

        with it("should list the scenario tools in the scenarios fidelity's instructions"):
            expect(self.stories.fidelities["scenarios"].instructions).to(contain("scenario.new_step"))

        with it("should tell the agent to send more than one edit in one batch"):
            expect(self.stories.fidelities["story_map"].instructions).to(contain("one call of `graph.batch`"))


with description("A practice whose code fidelity's files no node tool refuses"):
    with before.all:
        self.practice = CleanEngineering()

    with it("should name no node tools for refusing a hand edit of its code"):
        expect(self.practice.node_tools.of_fidelity("code")).to(be_empty)

    with it("should refuse no hand edit of its code"):
        expect(self.practice.hand_edit_refusal("harness/guidance/guidance.py")).to(equal(""))


with description("An implementation fidelity's instructions"):
    with before.all:
        self.clean_engineering = CleanEngineering()
        self.stories = Stories()
        self.bdd = Bdd()
        self.ddd = Ddd()

    with it("should name the class tools at the Clean Engineering code fidelity"):
        expect(self.clean_engineering.fidelities["code"].instructions).to(contain("ooad-class.new_member", "ooad-class.set_bases", "module.set_dependencies"))

    with it("should name the scenario and step tools at the Stories acceptance tests fidelity"):
        expect(self.stories.fidelities["acceptance_tests"].instructions).to(contain("scenario.new_step", "story.rename"))

    with it("should name the describe tools at the BDD development fidelity"):
        expect(self.bdd.fidelities["development"].instructions).to(contain("context.new_observation", "observation.rename"))

    with it("should name the domain class tools at the DDD tactics fidelity"):
        expect(self.ddd.fidelities["tactics"].instructions).to(contain("domain-class.new_member"))

    with it("should tell the agent to write by hand only what no node tool writes"):
        expect(self.clean_engineering.fidelities["code"].instructions).to(contain("by hand only"))


# A node class is matched to its schema type by the keys it edits (schema_types), since the schema names Clean
# Engineering's class `class`, not `ooadClass`, and DDD's building blocks by their kinds; matched by its class name, the
# model fidelities named no class tool at all.
with description("A model fidelity's instructions"):
    with before.all:
        self.clean_engineering = CleanEngineering()
        self.ddd = Ddd()

    with it("should name the class tools at the Clean Engineering model fidelity"):
        expect(self.clean_engineering.fidelities["model"].instructions).to(contain("ooad-class.new_member", "ooad-class.rename"))

    with it("should name the domain class tools at the DDD model fidelity"):
        expect(self.ddd.fidelities["model"].instructions).to(contain("domain-class.new_member", "domain-class.set_stereotypes"))
