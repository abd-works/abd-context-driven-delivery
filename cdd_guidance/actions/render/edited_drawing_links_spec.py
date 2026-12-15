"""A drawing the Render action drew with its links, drawn again by edits of the model it shows: every cell keeps its
link, one added has its own, and one renamed leads to its new place. Each edit drew the drawing again with no link at
all: this repository's story map went from 1,050 links to 115, and two class diagrams from 84 and 33 to none (card
300fb6bcbc31)."""

import json
import re
import xml.etree.ElementTree as ET

from expects import contain, equal, expect
from mamba import before, context, description, it

from cdd_guidance.actions.render.render import Render
from cdd_guidance.practices.stories.model.fixtures.boards_project import MAP_FILE, SCENARIOS_FILE, TWO_STORIES, BoardsProject
from harness.agent_tools.agent_tools import ToolsetReference
from harness.agent_tools.tool_call import CALLS_BEING_ANSWERED, ToolCall, ToolRequest
from harness.graph.writes_after_answer import WRITES_AFTER_ANSWER
from harness.installation.data_class import data_of
from harness.mcp.mcp_server import ProjectToolsets
from space.session.spec_support.throwaway_project import ThrowawayProject

_MODEL = "cart/.context/cart-model.md"
_CLASS_DIAGRAM = "cart/.context/cart-model.drawio"
_STORY_MAP_DRAWING = ".context/story-map.drawio"
_SUB_EPIC = "show-boards/open-boards"
_SCENARIOS_LINK = f"../{SCENARIOS_FILE}"
_SHOP = {
    "cart/.context/module-context.md": "# cart\n",
    _MODEL: "# cart\n\n## Cart\n\nThe cart of the shop.\n\n------\n----\n+ show(): str\n\n## Voucher\n\nA voucher of the shop.\n\n------\n----\n+ show(): str\n",
    ".sessions/main/session.json": json.dumps({"name": "main"}),
}


def _links(drawing: str) -> dict[str, str]:
    """The link of each cell of drawing that has one, by the words the cell shows."""
    linked = [cell for cell in ET.fromstring(drawing).iter("UserObject") if cell.get("link")]
    return {re.findall(r"[^<>]+(?=<|$)", cell.get("label") or "")[0].strip(): cell.get("link") for cell in linked}


class _EditedShop:
    """A throwaway shop of one module, whose class diagram the Render action drew from its model markdown, and whose
    classes are edited as a chat edits them."""

    def __init__(self) -> None:
        self.root = ThrowawayProject().root
        (self.root / ".git").mkdir()
        for file, text in _SHOP.items():
            (self.root / file).parent.mkdir(parents=True, exist_ok=True)
            (self.root / file).write_text(text, encoding="utf-8")
        self._server = ProjectToolsets(project=self.root)
        self._server.start([ToolsetReference.parsed(text) for text in ("cdd_guidance.practices.clean_engineering.model.base_class_model:OoadClass", "harness.graph.graph:Graph")])
        Render().for_call(ToolCall({}, self.root)).render("clean-engineering-model", format="drawio", paths=[_MODEL], source="markdown")
        ToolCall({}, self.root).session.graph.active_formats = ["markdown", "drawio"]

    def edited(self, tool: str, read_path: str, **arguments: str) -> dict[str, str]:
        """The links of the class diagram once tool, called from a chat on the class at read_path, has drawn it again."""
        given = {"file": _MODEL, "read_path": read_path, **arguments}
        call = ToolCall(given, self.root, ToolRequest(tool=tool, answers_a_chat=True))
        with CALLS_BEING_ANSWERED.answering(call):
            json.dumps(self._server.answer(tool, call), default=data_of)
        WRITES_AFTER_ANSWER.of(call.session.graph.changes).write_waiting()
        return self.links

    @property
    def links(self) -> dict[str, str]:
        return _links((self.root / _CLASS_DIAGRAM).read_text(encoding="utf-8"))


class _EditedBoards(BoardsProject):
    """The boards project with its story map drawn by the Render action, its stories edited as a chat edits them."""

    def __init__(self) -> None:
        super().__init__(TWO_STORIES, shown_first=MAP_FILE, toolsets=("cdd_guidance.practices.stories.model.story_map:Epic",))
        Render().for_call(ToolCall({}, self.root)).render("stories-story-map", format="drawio", paths=[MAP_FILE], source="markdown")
        ToolCall({}, self.root).session.graph.active_formats = ["markdown", "drawio"]

    def edited(self, tool: str, read_path: str, **arguments: str) -> dict[str, str]:
        """The links of the story map's drawing once tool, called from a chat on the node at read_path, has drawn it again."""
        self.call_from_chat(tool, file=MAP_FILE, read_path=read_path, **arguments)
        return self.links

    @property
    def links(self) -> dict[str, str]:
        return _links(self.text_of(_STORY_MAP_DRAWING))


with description("a class diagram the Render action drew, each class linked to its card") as self:
    with before.all:
        self.shop = _EditedShop()
        self.rendered = self.shop.links

    with it("should link each class to its own heading"):
        expect(self.rendered).to(equal({"Cart": "cart-model.md#cart-1", "Voucher": "cart-model.md#voucher"}))

    with context("whose class is given a member"):
        with before.all:
            self.drawn = self.shop.edited("ooad-class.new_member", "cart/cart", declaration="+ open(): bool")

        with it("should keep every class's link"):
            expect(self.drawn).to(equal(self.rendered))

        with context("then a class is added beside it"):
            with before.all:
                self.drawn = self.shop.edited("ooad-class.new_class_after", "cart/cart", name="Receipt")

            with it("should link the new class to its card and keep the others' links"):
                expect(self.drawn).to(equal({**self.rendered, "Receipt": "cart-model.md#receipt"}))

            with context("then one is renamed"):
                with before.all:
                    self.drawn = self.shop.edited("ooad-class.rename", "cart/voucher", name="Coupon")

                with it("should link the renamed class to its new heading"):
                    expect(self.drawn).to(equal({"Cart": "cart-model.md#cart-1", "Receipt": "cart-model.md#receipt", "Coupon": "cart-model.md#coupon"}))


with description("a story map's drawing the Render action drew, in a session whose graph has read no scenarios file") as self:
    with before.all:
        self.boards = _EditedBoards()
        self.rendered = self.boards.links

    with it("should link each story to its heading in the scenarios file that holds it"):
        expect({story: link for story, link in self.rendered.items() if story.endswith("Board")}).to(equal(
            {"Open Any Board": f"{_SCENARIOS_LINK}#story-open-any-board", "Close Any Board": f"{_SCENARIOS_LINK}#story-close-any-board"}))

    with it("should link each epic to its heading on the story map"):
        expect({epic: link for epic, link in self.rendered.items() if epic.endswith("Boards")}).to(equal(
            {"Show Boards": "story-map.md#e-show-boards", "Open Boards": "story-map.md#e-open-boards"}))

    with context("whose story is given a description"):
        with before.all:
            self.drawn = self.boards.edited("story.edit_description", f"{_SUB_EPIC}/open-any-board", description="Opens a board.")

        with it("should keep every link"):
            expect(self.drawn).to(equal(self.rendered))

        with context("then a story is added beside it"):
            with before.all:
                self.drawn = self.boards.edited("epic.new_story", _SUB_EPIC, name="Print Board", actor="Person")

            with it("should link the new story to its heading on the story map, which alone writes it"):
                expect(self.drawn).to(equal({**self.rendered, "Print Board": "story-map.md#s-person----print-board"}))

            with context("then a story is renamed"):
                with before.all:
                    self.drawn = self.boards.edited("story.rename", f"{_SUB_EPIC}/open-any-board", name="Open Every Board")

                with it("should link the renamed story to its new heading"):
                    expect(self.drawn["Open Every Board"]).to(equal(f"{_SCENARIOS_LINK}#story-open-every-board"))

                with it("should keep the other stories' links"):
                    expect((self.drawn["Close Any Board"], "Open Any Board" in self.drawn)).to(equal((self.rendered["Close Any Board"], False)))
