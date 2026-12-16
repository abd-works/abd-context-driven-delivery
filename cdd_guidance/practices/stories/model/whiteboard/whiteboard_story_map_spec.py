"""Mamba spec: a story map drawn on a Claude Whiteboard reads back as the same map.

A whiteboard story map holds epics, stories, their kind, and their actors; scenarios live in the story files, as they
do for drawio and miro."""

from dataclasses import replace
from pathlib import Path
from unittest.mock import patch
from expects import be_a, be_below, equal, expect, raise_error
from mamba import after, before, context, description, it

from harness.guidance.kept_document import KeptDocument
from harness.guidance.practice_formats import Rendered, Written
from harness.markdown.format import Format
# Imported with the spec, not in its first example, which would otherwise pay the render action's import time.
from cdd_guidance.actions.render.rendered_file import RenderedFile
from harness.guidance.rewritten_lines import RewrittenLines
from harness.whiteboard.whiteboard import ElementId, UnreadableBoard, Whiteboard
from cdd_guidance.practices.stories.model.fixtures.round_trip_story_map import outline, round_trip_story_map
from cdd_guidance.practices.stories.model.diagram_story_map import DiagramIncrement
from cdd_guidance.practices.stories.model.story_map import Story, StoryType
from cdd_guidance.practices.stories.model.whiteboard.nodes import WhiteboardStory, WhiteboardStoryMap
from space.session.spec_support.spec_folders import SPEC_FOLDERS


def _render_answer(story_map, held: str) -> tuple:
    """What a render of story_map over the board held names as dropped in its answer, and the board it saves."""
    with RewrittenLines.gathering() as taken_off:
        drawn = WhiteboardStoryMap().render(WhiteboardStoryMap().copy_of(story_map), Written(previous=held))
    saved = KeptDocument(Format("claude_artifact"), rewritten=tuple(taken_off)).onto(held, drawn)
    return saved.dropped, saved.text


with description("a story map drawn on a Claude whiteboard") as self:
    with before.all:
        self.made_describe = SPEC_FOLDERS.since()

    with before.each:
        self.story_map = WhiteboardStoryMap().copy_of(round_trip_story_map())
        self.read = WhiteboardStoryMap().parse(self.story_map.save())

    with it("should read back every epic, story held by any epic, kind, and actor"):
        expect(outline(self.read, with_scenarios=False)).to(equal(outline(self.story_map, with_scenarios=False)))

    with it("should copy itself as a whiteboard story map"):
        expect(self.read.clone()).to(be_a(WhiteboardStoryMap))

    with context("with a story under a sub-epic"):
        with before.each:
            self.sub_epic = self.story_map.epics[0].epics[0]
            self.story = self.sub_epic.stories[0]
            self.card = self.story_map.board().element(self.story.board_elements()[-1].id)
            self.bar = self.story_map.board().element(self.sub_epic.board_elements()[0].id)

        with it("should draw the story as a card below its sub-epic's bar"):
            expect(self.bar.box.y + self.bar.box.h).to(be_below(self.card.box.y))

        with it("should write the story's actor in italics above its name on the card"):
            expect(self.card.text).to(equal(f"*{self.story.actors[0]}*\n{self.story.name}"))

    with context("that is drawn on a board"):
        with before.each:
            self.cards = [element for element in self.story_map.board().elements if element.role == "story"]

        with it("should leave no two story cards overlapping"):
            boxes = sorted((card.box for card in self.cards), key=lambda box: (box.y, box.x))
            touching = [(first, second) for first, second in zip(boxes, boxes[1:])
                        if first.y == second.y and second.x < first.x + first.w + 24]
            expect(touching).to(equal([]))

        with it("should size each card for its actor and a name of three lines of small text"):
            letters_per_line = (WhiteboardStory.card_width - 24) // 7.5
            lines_room = (WhiteboardStory.size - 24) // 21
            expect(all(len(story.name) <= 3 * letters_per_line and lines_room >= 4 for story in self.story_map.descendants.stories())).to(equal(True))

    # Drawn onto no board, every element is laid out afresh, so reading it back to check the layout only costs time:
    # on a map the size of this repository's it took a tenth of a second of every edit's one-second budget.
    with context("that is rendered onto no previous board"):
        with before.each:
            with patch.object(WhiteboardStoryMap, "parse", autospec=True, side_effect=WhiteboardStoryMap.parse) as self.parse:
                self.rendered = WhiteboardStoryMap().render(round_trip_story_map())

        with it("should not read the board back"):
            expect(self.parse.call_count).to(equal(0))

        with it("should draw the board that reads back as the map"):
            expect(outline(WhiteboardStoryMap().parse(self.rendered), with_scenarios=False)).to(equal(outline(self.story_map, with_scenarios=False)))

    with context("that is drawn twice"):
        with it("should give each epic and story the same element id both times"):
            again = WhiteboardStoryMap().copy_of(round_trip_story_map())
            expect(again.board().order).to(equal(self.story_map.board().order))

    # A board in Claude can hold a second card for one story beside its own, under another id that still names a story:
    # this repository's board did once, and every render of the whole map over it failed, since the map read back held
    # two stories at one path and drawing it put one id on the board twice (card bc3891711224).
    with context("that is read from a board holding a second card of one story under its bar"):
        with before.each:
            board = self.story_map.board()
            story = self.story_map.epics[0].epics[0].stories[0]
            card = board.element(story.board_elements()[0].id)
            board.add(replace(card, id=ElementId("story", "user", "0123456789"), box=replace(card.box, y=card.box.y + 2 * WhiteboardStory.pitch)))
            self.held = board.save()

        with it("should read the two cards back as one story"):
            expect(outline(WhiteboardStoryMap().parse(self.held), with_scenarios=False)).to(equal(outline(self.story_map, with_scenarios=False)))

        with it("should draw the map with a new story over that board"):
            grown = WhiteboardStoryMap().copy_of(round_trip_story_map())
            grown.epics[0].epics[0].stories.append(Story("Refund Payment", 3, StoryType.USER))
            drawn = WhiteboardStoryMap().render(grown, Written(previous=self.held))
            expect("Refund Payment" in [story.name for story in WhiteboardStoryMap().parse(drawn).descendants.stories()]).to(equal(True))

    # From the review of card bc3891711224: which of the two cards is the story's is told by its id, never by which
    # sits first, and the other is said, so an edit made on it does not vanish unseen.
    with context("that is read from a board holding, before a story's own card, a second card of it of another kind"):
        with before.each:
            board = self.story_map.board()
            story = self.story_map.epics[0].epics[0].stories[0]
            card = board.element(story.board_elements()[0].id)
            board.add(replace(card, id=ElementId("story", "system", "0123456789"), box=replace(card.box, y=card.box.y - 1)))
            self.held = board.save()

        with it("should read the story from its own card"):
            expect(outline(WhiteboardStoryMap().parse(self.held), with_scenarios=False)).to(equal(outline(self.story_map, with_scenarios=False)))

        with it("should take the second card off the board, naming it in what the render says it took off"):
            with RewrittenLines.gathering() as taken_off:
                WhiteboardStoryMap().parse(self.held)
            expect(taken_off).to(equal(["story.system.0123456789"]))

    # From the review of card 48f28c2d4c45: a render over a board holding a second card of a story leaves it off and says
    # so in its answer (the migrate entry the save makes of what KeptDocument names as dropped), the card's kind, the edit
    # made on it, in its id, so an edit on it is not lost unseen.
    with context("that is rendered over a board holding, before a story's own card, a second card of it of another kind"):
        with before.each:
            board = self.story_map.board()
            story = self.story_map.epics[0].epics[0].stories[0]
            self.own = story.board_elements()[0]
            board.add(replace(self.own, id=ElementId("story", "system", "0123456789"), box=replace(self.own.box, y=self.own.box.y - 1)))
            self.held = board.save()
            self.dropped, self.drawn = _render_answer(self.story_map, self.held)

        with it("should name the second card in its answer, with its kind and the card the story is drawn as"):
            expect(self.dropped).to(equal([f"story.system.0123456789 '{self.own.text}' (story:system), a second card of the story drawn as {self.own.id}, taken off by the render"]))

        with it("should leave the second card off the board"):
            expect(Whiteboard.from_text(self.drawn).element("story.system.0123456789")).to(equal(None))

    # A story's card renamed or moved has an id that is no longer the story's, so neither card says which is the story's:
    # the read takes the first, and the answer names both and the one read.
    with context("that is rendered over a board holding two cards of a story, neither under the story's id"):
        with before.each:
            board = self.story_map.board()
            story = self.story_map.epics[0].epics[0].stories[0]
            self.own = story.board_elements()[0]
            self.read = replace(self.own, id=ElementId("story", "user", "9876543210"))
            board.taken_off([str(self.own.id)])
            board.add(self.read)
            board.add(replace(self.own, id=ElementId("story", "system", "0123456789"), box=replace(self.own.box, y=self.own.box.y + 1)))
            self.dropped, _ = _render_answer(self.story_map, board.save())

        with it("should name the card it took off, the card the story was read from, and the card it is drawn as"):
            expect(self.dropped[0]).to(equal(f"story.system.0123456789 '{self.own.text}' (story:system), a second card of the story read from {self.read.id} and drawn as {self.own.id}, taken off by the render"))

    # From the review of card e1ef3740206b (card 4700fe424d01): a render deletes only what a render drew. A person's card
    # saying a story's words, under its id of the person's, is kept, set apart below the map, and the answer says where.
    with context("that is rendered over a board holding a person's card with a story's words over the story's own card"):
        with before.each:
            board = self.story_map.board()
            self.own = self.story_map.epics[0].epics[0].stories[0].board_elements()[0]
            board.add(replace(self.own, id=ElementId("story", "user", "mine"), box=replace(self.own.box, y=self.own.box.y - 1)))
            with RewrittenLines.gathering() as taken_off:
                drawn = WhiteboardStoryMap().render(WhiteboardStoryMap().copy_of(round_trip_story_map()), Written(previous=board.save()))
            self.saved = KeptDocument(Format("claude_artifact"), rewritten=tuple(taken_off)).onto(board.save(), drawn)

        with it("should keep the card, set apart below the map, and say where"):
            expect(self.saved.kept).to(equal([f"story.user.mine '{self.own.text}', a person's card with the words of the story drawn as {self.own.id}, set apart below the map at x={self.own.box.x:g}, y=472"]))

        with it("should stand the card where the answer says"):
            card = Whiteboard.from_text(self.saved.text).element("story.user.mine")
            expect((card.box.x, card.box.y)).to(equal((self.own.box.x, 472)))

        with it("should drop nothing"):
            expect(self.saved.dropped).to(equal([]))

        with context("and rendered again over the board it saved"):
            with before.each:
                with RewrittenLines.gathering() as taken_off:
                    drawn = WhiteboardStoryMap().render(WhiteboardStoryMap().copy_of(round_trip_story_map()), Written(previous=self.saved.text))
                self.again = KeptDocument(Format("claude_artifact"), rewritten=tuple(taken_off)).onto(self.saved.text, drawn).text

            with it("should keep the card where the first render set it apart"):
                card = Whiteboard.from_text(self.again).element("story.user.mine")
                expect((card.box.x, card.box.y)).to(equal((self.own.box.x, 472)))

            with it("should hold the card once"):
                expect(Whiteboard.from_text(self.again).order.count("story.user.mine")).to(equal(1))

            with it("should read no new story from it"):
                expect(outline(WhiteboardStoryMap().parse(self.again), with_scenarios=False)).to(equal(outline(self.story_map, with_scenarios=False)))

    # When two stories of the map say the same words, a second card is a second card of the one drawn nearest it.
    with context("that is rendered over a board holding a second card of the one of two stories of the same words"):
        with before.each:
            story_map = round_trip_story_map()
            story = Story("Submit Payment", 2, StoryType.USER)
            story.actors = ["Customer"]
            story_map.epics[0].epics[1].stories.append(story)
            drawn = WhiteboardStoryMap().copy_of(story_map)
            board = drawn.board()
            self.own = drawn.epics[0].epics[1].stories[1].board_elements()[0]
            board.add(replace(self.own, id=ElementId("story", "system", "0123456789"), box=replace(self.own.box, y=self.own.box.y + 1)))
            self.dropped, _ = _render_answer(drawn, board.save())

        with it("should name the card of the story the second card sits beside"):
            expect(self.dropped).to(equal([f"story.system.0123456789 '{self.own.text}' (story:system), a second card of the story drawn as {self.own.id}, taken off by the render"]))

    # Found on card 48f28c2d4c45: a new bar with no bar before it, after it or over it, as the one epic of a map renamed,
    # had no place to start from, and the render failed on an AttributeError.
    with context("that is rendered over the board of a map whose one epic was renamed since"):
        with before.each:
            renamed = WhiteboardStoryMap().copy_of(round_trip_story_map())
            renamed.epics[0].name = "Pay All Bills"
            self.drawn = WhiteboardStoryMap().render(renamed, Written(previous=self.story_map.save()))

        # The bar of the old name stays beside it, as everything a render no longer draws does, for the agent to decide.
        with it("should draw the epic under its new name where the epic stood"):
            expect(WhiteboardStoryMap().parse(self.drawn).epics[0].name).to(equal("Pay All Bills"))

    # From the review of card 48f28c2d4c45: the new bar takes the place of the old one, and the old bar, with a card of
    # the person's beside it, moves aside, as the save of a render that placed the board's cards itself keeps them.
    with context("that is rendered over the board of a map whose one epic was renamed since, a card of the person's beside its bar"):
        with before.each:
            board = self.story_map.board()
            self.old = self.story_map.epics[0].board_elements()[0]
            beside = self.old.box
            board.add(replace(self.old, id=ElementId.read("note.person"), text="A note", box=replace(beside, x=beside.x + beside.w + 10, w=120)))
            renamed = WhiteboardStoryMap().copy_of(round_trip_story_map())
            renamed.epics[0].name = "Pay All Bills"
            with RewrittenLines.gathering() as taken_off:
                drawn = WhiteboardStoryMap().render(renamed, Written(previous=board.save()))
            saved = Whiteboard.from_text(KeptDocument(Format("claude_artifact"), True, rewritten=tuple(taken_off)).onto(board.save(), drawn).text)
            self.bar = saved.element(str(renamed.epics[0].board_elements()[0].id)).box
            self.others = [saved.element(str(self.old.id)).box, saved.element("note.person").box]

        with it("should draw the new bar over neither the old bar nor the person's card"):
            expect([self.bar.overlaps(other) for other in self.others]).to(equal([False, False]))

    with context("that is read from a board with no story-map elements"):
        with it("should refuse the board"):
            expect(lambda: WhiteboardStoryMap().parse(Whiteboard("Empty").save())).to(raise_error(UnreadableBoard))

    with after.all:
        made = getattr(self, "made_describe", None)
        if made is not None:
            made.remove()


_LINKED_MAP = """# (E) Onboard A Customer
## (E) Get Sim
### (S) Customer --> Select Sim
### (S) Customer --> Activate Sim
"""


class _GraphCheckout:
    """files read into a knowledge graph in a folder made a git checkout on branch main whose origin is
    github.com/org/shop, and the story map of its story-map.md as the graph's nodes hold it."""

    def __init__(self, files: dict) -> None:
        from cdd_guidance.practices.stories.model.graph_story_map import GraphStoryMap
        from cdd_guidance.practices.stories.stories import Stories
        from harness.graph.rule_fixture import RuleFixture

        self._fixture = RuleFixture(Stories, files)
        self.root = _checkout_of(self._fixture.root)
        self.story_map = GraphStoryMap(self._fixture.practice.reading.story_tree, [self.root / "story-map.md"], self.root).story_map()


def _checkout_of(root: Path) -> Path:
    """root made a git checkout on branch main whose origin is github.com/org/shop."""
    import subprocess

    subprocess.run(["git", "init", "-q", "-b", "main", str(root)], check=True)
    subprocess.run(["git", "-C", str(root), "remote", "add", "origin", "https://github.com/org/shop.git"], check=True)
    return root


with description("a story map drawn from the knowledge graph on a Claude whiteboard in a folder of a git checkout") as self:
    with before.all:
        self.made_describe = SPEC_FOLDERS.since()
        checkout = _GraphCheckout({
            "story-map.md": _LINKED_MAP,
            "story_tests/onboard-a-customer/get-sim/select_sim_story.test.md": "## Story: Select Sim\n",
        })
        self.text = WhiteboardStoryMap().render(checkout.story_map, Written(folder=checkout.root))
        self.cards = {line.splitlines()[-1]: line for line in (element.text for element in Whiteboard.from_text(self.text).elements if element.role == "story")}

    with after.all:
        made = getattr(self, "made_describe", None)
        if made is not None:
            made.remove()

    # A board opens only a web address, so a story's file is linked where its checkout's origin shows it.
    with it("should link a story's name on its card to its scenario file where the checkout's origin shows it"):
        expect(self.cards["[Select Sim](https://github.com/org/shop/blob/main/story_tests/onboard-a-customer/get-sim/select_sim_story.test.md)"]).to(equal(
            "*Customer*\n[Select Sim](https://github.com/org/shop/blob/main/story_tests/onboard-a-customer/get-sim/select_sim_story.test.md)"))

    with it("should leave the name of a story with no file of its own as words"):
        expect("Activate Sim" in self.cards).to(equal(True))

    with it("should read a linked card back as its story's name"):
        stories = WhiteboardStoryMap().parse(self.text).epics[0].epics[0].stories
        expect([story.name for story in stories]).to(equal(["Select Sim", "Activate Sim"]))

    with context("whose stories a UX map on its graph shows on screens"):
        with before.all:
            from cdd_guidance.practices.stories.model.fixtures.shown_story_map import ShownStoryMap

            shown = ShownStoryMap()
            self.shown_map = shown
            _checkout_of(shown.root)
            self.shown = WhiteboardStoryMap().render(shown.story_map, Written(folder=shown.root))
            elements = Whiteboard.from_text(self.shown).elements
            self.screens = [element for element in elements if element.role == "screen"]
            self.select_card = next(element for element in elements if element.role == "story" and "Select Sim" in element.text)

        with after.all:
            # Closed only when before.all made it, so a failing before.all shows its own error.
            shown_map = getattr(self, "shown_map", None)
            if shown_map is not None:
                shown_map.close()

        # A card's name links to its story's file already, so each screen that shows the story is a card of its own.
        with it("should draw a card under a story for each screen with a prototype in the checkout, linked where the origin shows it"):
            expect([screen.text for screen in self.screens]).to(equal([
                "[Select Sim Screen](https://github.com/org/shop/blob/main/ux/design-canvas/version-1/project/screens/select-sim.dc.html)"]))

        with it("should place the screen's card under its story's card"):
            screen, card = self.screens[0].box, self.select_card.box
            expect((screen.x == card.x, screen.y >= card.y + card.h)).to(equal((True, True)))

        with it("should read the board back without the screen cards"):
            stories = WhiteboardStoryMap().parse(self.shown).epics[0].epics[0].stories
            expect([story.name for story in stories]).to(equal(["Select Sim", "Activate Sim"]))


with description("a story map's thin slice drawn on a Claude whiteboard") as self:
    with before.all:
        self.made_describe = SPEC_FOLDERS.since()

    with before.each:
        self.story_map = WhiteboardStoryMap().copy_of(round_trip_story_map())
        stories = self.story_map.descendants.stories()
        self.story_map.increments.append(DiagramIncrement("Walking Skeleton", 1, [stories[0], stories[-1]]))
        self.story_map.increments.append(DiagramIncrement("Next Slice", 2, stories[1:3]))
        self.board = Whiteboard.from_text(self.story_map.save_thin_slice())
        self.lanes = [element for element in self.board.elements if element.role == "lane"]

    with it("should draw one lane per increment, each below the one before it, its name in a label at its left"):
        labels = [element for element in self.board.elements if element.role == "increment"]
        expect([(label.text, lane.holds(label), label.box.x < min(card.box.x for card in self.board.elements if card.role == "story"))
                for lane, label in zip(self.lanes, labels)]).to(equal([("Walking Skeleton", True, True), ("Next Slice", True, True)]))
        expect(self.lanes[0].box.y + self.lanes[0].box.h).to(be_below(self.lanes[1].box.y))

    with it("should put each lane's stories inside it"):
        cards = [element for element in self.board.elements if element.role == "story"]
        expect(sorted(sum(1 for card in cards if lane.holds(card)) for lane in self.lanes)).to(equal([2, 2]))

    with context("whose later increment retires a story the first one delivers"):
        with before.each:
            self.story_map.increments[1].retires = [self.story_map.descendants.stories()[0]]
            board = Whiteboard.from_text(self.story_map.save_thin_slice())
            self.colors = {(card.text.splitlines()[-1], card.color) for card in board.elements if card.role == "story"}
            self.retired = self.story_map.descendants.stories()[0].name

        with it("should draw the retired story's card in the retired colour"):
            expect({color for text, color in self.colors if text == self.retired}).to(equal({"red"}))

        with it("should draw every other card yellow"):
            expect({color for text, color in self.colors if text != self.retired}).to(equal({"yellow"}))

    with it("should read back each increment with the stories its lane holds"):
        read = WhiteboardStoryMap().copy_of(round_trip_story_map()).load_thin_slice(self.board.save())
        expect([(increment.name, [story.name for story in increment.stories]) for increment in read.increments]).to(equal(
            [(increment.name, [story.name for story in increment.stories]) for increment in self.story_map.increments]
        ))

    with after.all:
        made = getattr(self, "made_describe", None)
        if made is not None:
            made.remove()


def _saved_as(name: str, text: str) -> Whiteboard:
    """text saved by a render as the whiteboard file called name, read back."""

    file = Path(SPEC_FOLDERS.made(prefix="board-title-")) / name
    RenderedFile(file, Format("claude_artifact")).save(Rendered(Format("claude_artifact"), text))
    return Whiteboard.from_text(file.read_text(encoding="utf-8"))


with description("a story map's board saved as its file") as self:
    with before.all:
        self.made_describe = SPEC_FOLDERS.since()

    with it("should be titled with the file's name, story-map"):
        expect(_saved_as("story-map.whiteboard", WhiteboardStoryMap().copy_of(round_trip_story_map()).save()).title).to(equal("story-map"))

    with it("should keep a versioned file's version in its title"):
        expect(_saved_as("story-map.version-2.whiteboard", WhiteboardStoryMap().copy_of(round_trip_story_map()).save()).title).to(equal("story-map.version-2"))

    with it("should title the thin slice with its file's name, thin-slice"):
        expect(_saved_as("thin-slice.whiteboard", WhiteboardStoryMap().copy_of(round_trip_story_map()).save_thin_slice()).title).to(equal("thin-slice"))

    with after.all:
        made = getattr(self, "made_describe", None)
        if made is not None:
            made.remove()
