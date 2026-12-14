"""Claude Whiteboard UX channel - a mockup drawn as a board shows each screen and each control with the stories,
scenarios it serves, and a board read back keeps them. A step reaches a screen only in an interaction's When→Then
pair; a board that still lists steps on their own reads, as ux.json does, keeping each such field for the UX rules to
report and drawing it again as it was."""

import sys
from pathlib import Path

from expects import contain, equal, expect, raise_error
from mamba import before, context, description, it

_REPO = Path(__file__).resolve().parents[5]
if str(_REPO) not in sys.path:
    sys.path.insert(0, str(_REPO))

from harness.whiteboard.whiteboard import Box, UnreadableBoard, Whiteboard  # noqa: E402

from cdd_guidance.practices.ux.model.nodes import Control, Region, Screen, Transition  # noqa: E402
# Imported with the spec, not in the example, so the first load of the render action is not timed as the example.
from cdd_guidance.actions.render.rendered_file import RenderedFile  # noqa: E402
from harness.guidance.practice_formats import Rendered  # noqa: E402
from harness.markdown.format import Format  # noqa: E402
from cdd_guidance.practices.ux.model.ux_map import UxMap  # noqa: E402
from cdd_guidance.practices.ux.model.ux_map_spec_fixture import made  # noqa: E402
from cdd_guidance.practices.ux.model.whiteboard.nodes import WhiteboardUxMap  # noqa: E402
from harness.guidance.practice_formats import Written
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_STORY_LINK = "[Add Book To Cart](#shop/add-book-to-cart)"
_SCENARIO_LINK = "[Add Book To Cart › Add one book](#shop/add-book-to-cart/add-one-book)"
_STEP_LINK = "[Add Book To Cart › Add one book › the Customer adds 2 copies](#shop/add-book-to-cart/add-one-book/step-1)"
_VIEW_BOOK = "[View Book](#shop/view-book)"
_SECOND_BOOK = "[Add Book To Cart › Add a second book](#shop/add-book-to-cart/add-a-second-book)"


def mockup() -> UxMap:
    """Book Details, which serves a linked story, a named story and a scenario, and whose Add To Cart region
    holds Quantity, which serves a story, Add to cart, which serves a story and two scenarios, and Back to list, which
    serves nothing; and Checkout, reached by the top nav Check out."""
    ux_map = UxMap.create("Bookshop")
    details = made(Screen, "Book Details", 0, layout="split-screen")
    details.show_story(_STORY_LINK)
    details.show_story(_VIEW_BOOK)
    details.show_scenario(_SCENARIO_LINK)
    details.attach_domain_term("Book")
    details.attach_domain_term("Cart Line")
    details.append_region(made(Region, "Book Summary", 0, area="panel"))
    add = made(Region, "Add To Cart", 1, area="body")
    quantity = made(Control, "Quantity", 0, control_type="number")
    quantity.show_story(_VIEW_BOOK)
    add_to_cart = made(Control, "Add to cart", 1, control_type="button")
    add_to_cart.show_story(_STORY_LINK)
    add_to_cart.show_scenario(_SCENARIO_LINK)
    add_to_cart.show_scenario(_SECOND_BOOK)
    for control in (quantity, add_to_cart, made(Control, "Back to list", 2, control_type="button")):
        add.append_control(control)
    details.append_region(add)
    checkout = Screen("Checkout", 1)
    checkout.append_region(made(Region, "Payment", 0, area="body"))
    ux_map.append_screen(details)
    ux_map.append_screen(checkout)
    ux_map.transitions.append(made(Transition, "Check out", 0, from_screen=details, to_screen=checkout, trigger="Check out", nav_type="top nav"))
    ux_map.transitions.append(made(Transition, "Back", 1, from_screen=checkout, to_screen=details, trigger="Back", nav_type="action"))
    return ux_map


def served_by(node) -> tuple[list[str], list[str]]:
    return (node.story_keys, node.scenario_keys)


def text_of(board: Whiteboard, role: str, starting: str) -> str:
    """The words of the board's element of role whose words start with starting."""
    return next(element.text for element in board.elements if element.role == role and element.text.startswith(starting))


with description("a mockup drawn as a Claude Whiteboard board"):
    with before.all:
        self.text = WhiteboardUxMap.create().render(mockup())
        self.board = Whiteboard.from_text(self.text)

    with it("should draw each screen as a section titled with its name"):
        expect([section.text for section in self.board.sections if section.role == "screen"]).to(equal(["Book Details", "Checkout"]))

    with it("should draw each region as a section titled with its name"):
        expect([section.text for section in self.board.sections if section.role == "region"]).to(
            equal(["Book Summary", "Add To Cart", "Payment"])
        )

    with it("should show under a screen the stories it serves, a linked one as a markdown link"):
        expect(text_of(self.board, "serves", "**Serves**")).to(contain(f"Stories: {_STORY_LINK} · {_VIEW_BOOK}"))

    with it("should show under a screen the scenarios it serves, and no step on its own"):
        served = text_of(self.board, "serves", "**Serves**")
        expect((f"Scenarios: {_SCENARIO_LINK}" in served, "Steps:" in served)).to(equal((True, False)))

    with it("should show a control with its type and the story it serves"):
        expect(text_of(self.board, "control", "**Quantity**")).to(equal(f"**Quantity**\n*number*\nStories: {_VIEW_BOOK}"))

    # Card a9b751363a0e: an older board that lists steps on their own reads, as ux.json does, for the UX rules to report.
    with it("should keep the steps an older board lists under Steps as the control's step_keys held alone"):
        lone = self.text.replace(f"Stories: {_VIEW_BOOK}", f"Steps: {_STEP_LINK}", 1)
        quantity = WhiteboardUxMap.create().parse(lone).find_screen("Book Details").regions[1].controls[0]
        expect(quantity.steps_served_alone).to(equal({"step_keys": [_STEP_LINK]}))

    with it("should show a control that serves nothing with its name and type alone"):
        expect(text_of(self.board, "control", "**Back to list**")).to(equal("**Back to list**\n*button*"))

    with it("should draw each control inside its region, and each region inside its screen"):
        screen = next(section for section in self.board.sections if section.text == "Book Details")
        region = next(section for section in self.board.sections if section.text == "Add To Cart")
        cards = [element for element in self.board.shapes if element.role == "control"]
        expect((screen.holds(region), [region.holds(card) for card in cards])).to(equal((True, [True, True, True])))

    with it("should draw each transition as an arrow labelled with its trigger, and its kind of navigation when it is no action"):
        expect([arrow.label for arrow in self.board.arrows]).to(equal(["[top nav] Check out", "Back"]))

    with context("that is read back"):
        with before.all:
            self.parsed = WhiteboardUxMap.create().parse(self.text)
            self.details = self.parsed.find_screen("Book Details")
            self.controls = {control.name: control for control in self.details.regions[1].controls}

        # Card cb71fb2804bd: a board read back under the map path 'ux-map', not the map's name, so its nodes stood at
        # other paths than the same nodes in ux.json.
        with it("should read back the map's name"):
            expect(self.parsed.name).to(equal("Bookshop"))

        with it("should read back each screen at the path it has in the map drawn"):
            expect(self.details.node_path).to(equal(mockup().find_screen("Book Details").node_path))

        with it("should read back the screens"):
            expect([screen.name for screen in self.parsed.screens]).to(equal(["Book Details", "Checkout"]))

        with it("should read back each screen's regions with the area each fills"):
            expect([(region.name, region.area) for region in self.details.regions]).to(equal([("Book Summary", "panel"), ("Add To Cart", "body")]))

        with it("should read back a region's controls with their types"):
            expect([(control.name, control.control_type) for control in self.details.regions[1].controls]).to(
                equal([("Quantity", "number"), ("Add to cart", "button"), ("Back to list", "button")])
            )

        with it("should read back what the screen serves, each linked one with its target"):
            expect(served_by(self.details)).to(equal(([_STORY_LINK, _VIEW_BOOK], [_SCENARIO_LINK])))

        with it("should read back the domain terms the screen names"):
            expect(self.details.domain_terms).to(equal(["Book", "Cart Line"]))

        with it("should read back the story a control serves"):
            expect(served_by(self.controls["Quantity"])).to(equal(([_VIEW_BOOK], [])))

        with it("should read back the story and the scenarios another control serves"):
            expect(served_by(self.controls["Add to cart"])).to(
                equal(([_STORY_LINK], [_SCENARIO_LINK, _SECOND_BOOK]))
            )

        with it("should give a control that serves nothing no story or scenario"):
            expect(served_by(self.controls["Back to list"])).to(equal(([], [])))

        with it("should give a screen that serves nothing no story"):
            expect(served_by(self.parsed.find_screen("Checkout"))).to(equal(([], [])))

        with it("should read back each transition with the screens it joins and its kind of navigation"):
            expect([(t.trigger, t.from_screen.name, t.to_screen.name, t.nav_type) for t in self.parsed.transitions]).to(
                equal([("Check out", "Book Details", "Checkout", "top nav"), ("Back", "Checkout", "Book Details", "action")])
            )

        with it("should draw the same board again from what it read"):
            expect(WhiteboardUxMap.create().render(self.parsed)).to(equal(self.text))

    with context("whose screen and control still serve steps alone, that is read back"):
        with before.all:
            source = mockup()
            source.screens[0].steps_served_alone = {"step_keys": [_STEP_LINK]}
            source.screens[0].regions[1].controls[1].steps_served_alone = {"step_states": {_STEP_LINK: {"copies": 2}}}
            self.alone = WhiteboardUxMap.create().parse(WhiteboardUxMap.create().render(source))

        with it("should keep the field the screen holds alone"):
            expect(self.alone.screens[0].steps_served_alone).to(equal({"step_keys": [_STEP_LINK]}))

        with it("should keep the field the control holds alone, a mapping as it was"):
            expect(self.alone.screens[0].regions[1].controls[1].steps_served_alone).to(equal({"step_states": {_STEP_LINK: {"copies": 2}}}))

    with context("on which a person moved a control's card to another region and wrote a story on it"):
        with before.all:
            board = Whiteboard.from_text(self.text)
            summary = next(section for section in board.sections if section.text == "Book Summary")
            card = next(element for element in board.elements if element.role == "control" and element.text.startswith("**Back to list**"))
            card.box = Box(summary.box.x + 8, summary.box.y + 8, 40, 40)
            card.text = f"**Back to list**\n*button*\nStories: {_STORY_LINK}"
            self.parsed = WhiteboardUxMap.create().parse(board.save())
            self.summary = self.parsed.find_screen("Book Details").regions[0]

        with it("should read the control in the region its card now sits in"):
            expect([control.name for control in self.summary.controls]).to(equal(["Back to list"]))

        with it("should read the story the person wrote on the card"):
            expect(self.summary.controls[0].story_keys).to(equal([_STORY_LINK]))

    with context("that is drawn again over a board on which a person moved a screen"):
        with before.all:
            board = Whiteboard.from_text(self.text)
            moved = next(section for section in board.sections if section.text == "Checkout")
            moved.box = Box(5000, 900, moved.box.w, moved.box.h)
            self.again = Whiteboard.from_text(WhiteboardUxMap.create().render(mockup(), Written(board.save())))

        with it("should leave the screen where the person put it"):
            checkout = next(section for section in self.again.sections if section.text == "Checkout")
            expect((checkout.box.x, checkout.box.y)).to(equal((5000, 900)))


with description("a board that draws no UX screen"):
    with it("should be refused as a board no UX map is read from"):
        story_map = Whiteboard("Story Map").save()
        expect(lambda: WhiteboardUxMap.create().parse(story_map)).to(raise_error(UnreadableBoard))

    with it("should not be taken for a UX map's file"):
        expect(WhiteboardUxMap.create().reads_file(Path("story-map.whiteboard"), Whiteboard("Story Map").save())).to(equal(False))


def _saved_as(name: str, text: str) -> Whiteboard:
    """text saved by a render as the whiteboard file called name, read back."""
    file = Path(SPEC_FOLDERS.made(prefix="board-title-")) / name
    RenderedFile(file, Format("claude_artifact")).save(Rendered(Format("claude_artifact"), text))
    return Whiteboard.from_text(file.read_text(encoding="utf-8"))


with description("a UX mockup's board saved as its file") as self:
    with it("should be titled with the file's name, the user goal it draws"):
        expect(_saved_as("fill-cart.whiteboard", WhiteboardUxMap.create().render(mockup())).title).to(equal("fill-cart"))
