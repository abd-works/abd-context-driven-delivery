"""Mamba spec for a DrawIO story map. Render creates the document. Parse reads it back."""

import sys
import xml.etree.ElementTree as ET
from pathlib import Path

_HERE = Path(__file__).resolve()
for _candidate in _HERE.parents:
    if (_candidate / "practices" / "stories" / "src" / "practices" / "stories").is_dir():
        if str(_candidate) not in sys.path:
            sys.path.insert(0, str(_candidate))
        break

from mamba import description, context, it, before
import re

from expects import contain, equal, have_len, be_true, be_false, expect, raise_error

from cdd_guidance.practices.stories.model.story_map import Story, StoryMap, StoryType
from cdd_guidance.practices.stories.model.story_map import Increment
from cdd_guidance.practices.stories.model.story_map import Scenario
from cdd_guidance.practices.stories.model.diagram_story_map import DiagramEpic, DiagramStory
from cdd_guidance.practices.stories.model.drawio.nodes import (
    DrawIOEpic,
    DrawIOIncrement,
    DrawIOStory,
    DrawIOStoryMap,
    DrawIOEpic,
)
from harness.drawio import UnreadableDrawio
from harness.graph.drawn_ids import DrawnPaths
from harness.guidance.kept_document import KeptDocument
from harness.guidance.practice_formats import Written
from harness.guidance.rewritten_lines import RewrittenLines
from harness.markdown.format import Format
from cdd_guidance.practices.stories.model.fixtures.round_trip_story_map import outline, round_trip_story_map
LEFT_MARGIN_X = DiagramEpic.left_margin
SUBEPIC_DEPTH_GAP = DiagramEpic.depth_gap
SUBEPIC_HEIGHT = DiagramEpic.bar_height


def _with_second_card(text: str, own: str, second: str, below: bool, own_now: str = "") -> str:
    """The drawing text with a second card of the story whose card is called own, a system story's card called second,
    one point above or below it; the story's own card called own_now instead, when given, as after it was moved."""
    start = text.index(f'<mxCell id="{own}" ')
    cell = text[start:text.index("</mxCell>", start) + len("</mxCell>")]
    top = float(re.search(r' y="([^"]+)"', cell).group(1))
    card = re.sub(r'style="story:\w+;', 'style="story:system;', cell.replace(f'id="{own}"', f'id="{second}"', 1), count=1)
    card = re.sub(r' y="[^"]+"', f' y="{top + (1 if below else -1):g}"', card, count=1)
    kept = cell.replace(f'id="{own}"', f'id="{own_now}"', 1) if own_now else cell
    return text.replace(cell, kept + card if below else card + kept)


def _box_of(text: str, cell: str) -> tuple:
    """The x, y, width and height of the cell called cell in the drawing text."""
    found = re.search(rf'<mxCell id="{re.escape(cell)}"[^>]*>\s*<mxGeometry ([^>]*)', text)
    return tuple(float(re.search(rf' {side}="([^"]+)"', f" {found.group(1)}").group(1)) for side in ("x", "y", "width", "height"))


def _overlap(one: tuple, other: tuple) -> bool:
    """Whether the boxes one and other, each its x, y, width and height, cover some of the same place."""
    return one[0] < other[0] + other[2] and other[0] < one[0] + one[2] and one[1] < other[1] + other[3] and other[1] < one[1] + one[3]


def _render_answer(story_map: StoryMap, held: str) -> tuple:
    """What a render of story_map over the drawing held names as dropped in its answer, the drawing it saves, and what
    it names as kept."""
    with RewrittenLines.gathering() as taken_off:
        drawn = DrawIOStoryMap().render(DrawIOStoryMap().copy_of(story_map), Written(previous=held))
    saved = KeptDocument(Format("drawio"), rewritten=tuple(taken_off)).onto(held, drawn)
    return saved.dropped, saved.text, saved.kept


# An id of the form the draw.io editor gives the cells a person draws.
_PERSONS_CARD = "AbCdEfGhIjKlMnOpQrSt-1"


def first_slug(story_map: StoryMap) -> str:
    """The id the first top epic's header cell is drawn under: its slug."""
    return story_map.epics[0].slug


class DrawIOStoryMapFixture:
    def with_4_epics_and_3_epics_and_1_story(self) -> StoryMap:
        story_map = DrawIOStoryMap()
        for i in range(1, 5):
            story_map.epics.append(DrawIOEpic(f"Epic {i}", i))
        first_epic = story_map.epics[0]
        for j in range(1, 4):
            sub = DrawIOEpic(f"Epic 1.{j}", j)
            story = DrawIOStory(f"Story 1.{j}.1", 1, StoryType.USER)
            story.scenarios.append(
                Scenario(name="scenario step", sequential_order=1)
            )
            sub.stories.append(story)
            first_epic.epics.append(sub)
        return story_map


def _thin_slice_boxes(text: str) -> dict:
    """Each header of a thin slice drawing by its words, as (x, y, width, height), and its cards under "cards" as
    (words, box)."""
    boxes = {"cards": []}
    for cell in ET.fromstring(text).findall(".//mxCell[@vertex='1']"):
        geo = cell.find("mxGeometry")
        box = tuple(float(geo.attrib.get(side, 0)) for side in ("x", "y", "width", "height"))
        style = cell.attrib.get("style", "")
        if style.startswith("increment-story;"):
            boxes["cards"].append((cell.attrib["value"], box))
        elif style.startswith(("epic", "subepic")):
            boxes[cell.attrib["value"]] = box
    return boxes


def _within(card: tuple, header: tuple) -> bool:
    return header[0] <= card[0] and card[0] + card[2] <= header[0] + header[2]


def _cards_outside_their_headers(boxes: dict, header_of: dict) -> list:
    return [name for name, card in boxes["cards"] if not _within(card, boxes[header_of[name]])]


def _with_geometry(text: str, moved: dict) -> str:
    """text with the geometry of each cell moved names set as it gives, as a drawing laid out before stands."""
    page = ET.fromstring(text)
    for cell in page.iter("mxCell"):
        for side, value in moved.get(cell.get("id"), {}).items():
            cell.find("mxGeometry").set(side, value)
    return ET.tostring(page, encoding="unicode")


with description("a DrawIO Story Map") as self:
    with before.each:
        self.drawio = DrawIOStoryMap()

    with context(
        "that holds a rendered diagram Story Map with 4 Epics and 3 Epics under the first Epic"
    ):
        with before.each:
            self.source = DrawIOStoryMapFixture().with_4_epics_and_3_epics_and_1_story()
            self.text = self.source.save()

        with it("should serialize as a valid DrawIO document"):
            tree = ET.fromstring(self.text)
            expect(tree.tag).to(equal("mxfile"))
            expect(tree.find(".//mxGraphModel") is not None).to(be_true)

        with context("every node"):
            with it("should appear as an mxCell in the document"):
                tree = ET.fromstring(self.text)
                cells = tree.findall(".//mxCell[@vertex='1']")
                expect(cells).to(have_len(10))

        with context("with an Epic appended and the DrawIO document re-rendered"):
            with before.each:
                self.source.epics.append(DrawIOEpic("Epic 5", 5))
                self.new_text = self.source.save()

            with context("the document"):
                with it(
                    "should contain one additional Epic shape carrying the new Epic's name"
                ):
                    expect("Epic 5" in self.new_text).to(be_true)
                    tree = ET.fromstring(self.new_text)
                    epic_cells = [
                        c
                        for c in tree.findall(".//mxCell[@vertex='1']")
                        if c.attrib.get("style", "").startswith("epic")
                    ]
                    expect(epic_cells).to(have_len(5))

        with context("with the first Epic renamed and the DrawIO document re-rendered"):
            with before.each:
                self.source.epics[0].name = "Epic 1 (renamed)"
                self.new_text = self.source.save()

            with context("the shape for the first Epic"):
                with it("should carry the new name as its label"):
                    expect("Epic 1 (renamed)" in self.new_text).to(be_true)

        with context("with a Epic deleted and the DrawIO document re-rendered"):
            with before.each:
                self.source.epics[0].epics.pop(0)
                self.new_text = self.source.save()

            with context("the document"):
                with it(
                    "should no longer contain the shape for the deleted Epic or any of its descendants"
                ):
                    expect('value="Epic 1.1"' in self.new_text).to(be_false)
                    expect('value="Story 1.1.1"' in self.new_text).to(be_false)

    with context("that has been rendered and parsed back without edits"):
        with before.each:
            self.original = DrawIOStoryMapFixture().with_4_epics_and_3_epics_and_1_story()
            self.parsed = self.drawio.parse(self.original.save())

        with it("should preserve Story structure - scenarios are NOT embedded in the story-map view"):
            first_story = self.parsed.epics[0].epics[0].stories[0]
            expect(first_story.scenarios).to(have_len(0))

        with it("should preserve the actor shown above a Story"):
            self.original.epics[0].epics[0].stories[0].actors = ["Customer"]
            parsed = self.drawio.parse(self.original.save())
            expect(parsed.epics[0].epics[0].stories[0].actors).to(
                equal(["Customer"])
            )

    # From the reviews of cards bc3891711224 and 48f28c2d4c45: a second card of one story under its bar is told from the
    # story's own card by its id, never by which sits first, and a render over it takes it off and names it in its answer
    # (what KeptDocument names as dropped, which the save makes the migrate entry of), with the edit made on it, its kind.
    with context("that holds, before a story's own card, a second card of it of another kind"):
        with before.each:
            self.drawn = DrawIOStoryMap().copy_of(round_trip_story_map())
            self.own = self.drawn.epics[0].epics[0].stories[0].drawn_id
            self.held = _with_second_card(self.drawn.save(), self.own, "stray-card", below=False)

        with it("should read the story from its own card"):
            expect(outline(self.drawio.parse(self.held), with_scenarios=False)).to(equal(outline(self.drawn, with_scenarios=False)))

        with it("should name the second card in a render's answer, with its kind and the card the story is drawn as"):
            expect(_render_answer(self.drawn, self.held)[0]).to(equal([f"stray-card 'Submit Payment' (story:system), a second card of the story drawn as {self.own}, taken off by the render"]))

        with it("should leave the second card off the drawing a render saves"):
            expect('id="stray-card"' in _render_answer(self.drawn, self.held)[1]).to(be_false)

    with context("that holds two cards of a story, neither under the story's id, as after its card was moved"):
        with before.each:
            self.drawn = DrawIOStoryMap().copy_of(round_trip_story_map())
            self.own = self.drawn.epics[0].epics[0].stories[0].drawn_id
            self.held = _with_second_card(self.drawn.save(), self.own, "stray-card", below=True, own_now="moved-card")

        with it("should name, in a render's answer, the card it took off, the card the story was read from, and the card it is drawn as"):
            expect(_render_answer(self.drawn, self.held)[0]).to(contain(f"stray-card 'Submit Payment' (story:system), a second card of the story read from moved-card and drawn as {self.own}, taken off by the render"))

    # From the review of card e1ef3740206b (card 4700fe424d01): a render deletes only what a render drew. A person's card
    # saying a story's words, under an id the draw.io editor gave it, is kept, set apart below the map, and the answer
    # says where.
    with context("that is rendered over a drawing holding a person's card with a story's words over the story's own card"):
        with before.each:
            self.drawn = DrawIOStoryMap().copy_of(round_trip_story_map())
            self.own = self.drawn.epics[0].epics[0].stories[0].drawn_id
            self.dropped, self.saved, self.kept = _render_answer(self.drawn, _with_second_card(self.drawn.save(), self.own, _PERSONS_CARD, below=False))

        with it("should keep the card, set apart below the map, and say where"):
            expect(self.kept).to(equal([f"{_PERSONS_CARD} 'Submit Payment', a person's card with the words of the story drawn as {self.own}, set apart below the map at x=85, y=435"]))

        with it("should stand the card where the answer says"):
            expect(_box_of(self.saved, _PERSONS_CARD)[:2]).to(equal((85.0, 435.0)))

        with it("should drop nothing"):
            expect(self.dropped).to(equal([]))

        with context("and rendered again over the drawing it saved"):
            with before.each:
                self.again = _render_answer(self.drawn, self.saved)[1]

            with it("should keep the card where the first render set it apart"):
                expect(_box_of(self.again, _PERSONS_CARD)[:2]).to(equal((85.0, 435.0)))

            with it("should hold the card once"):
                expect(self.again.count(f'id="{_PERSONS_CARD}"')).to(equal(1))

            with it("should read no new story from it"):
                expect(outline(self.drawio.parse(self.again), with_scenarios=False)).to(equal(outline(self.drawn, with_scenarios=False)))

    # When two stories of the map say the same words, a second card is a second card of the one drawn nearest it.
    with context("that is rendered over a drawing holding a second card of the one of two stories of the same words"):
        with before.each:
            story_map = round_trip_story_map()
            story = Story("Submit Payment", 2, StoryType.USER)
            story.actors = ["Customer"]
            story_map.epics[0].epics[1].stories.append(story)
            self.drawn = DrawIOStoryMap().copy_of(story_map)
            self.own = self.drawn.epics[0].epics[1].stories[1].drawn_id
            self.dropped = _render_answer(self.drawn, _with_second_card(self.drawn.save(), self.own, "stray-card", below=True))[0]

        with it("should name the card of the story the second card sits beside"):
            expect(self.dropped).to(equal([f"stray-card 'Submit Payment' (story:system), a second card of the story drawn as {self.own}, taken off by the render"]))

    # From the review of card 48f28c2d4c45: a renamed only epic's new bar takes the place of the old one, and the old bar,
    # with a cell of the person's beside it, moves aside, as the save of a render that placed the drawing's cells keeps them.
    with context("rendered over the drawing of a map whose one epic was renamed since, a cell of the person's beside its bar"):
        with before.each:
            drawn = DrawIOStoryMap().copy_of(round_trip_story_map())
            old = drawn.epics[0].drawn_id
            text = drawn.save()
            x, y, width, height = _box_of(text, old)
            note = f'<mxCell id="AbCdEfGhIjKlMnOpQrSt-1" value="A note" style="rounded=1;" vertex="1" parent="1"><mxGeometry x="{x + width + 10:g}" y="{y:g}" width="80" height="{height:g}" as="geometry" /></mxCell>'
            held = text.replace("</root>", f"{note}</root>")
            renamed = DrawIOStoryMap().copy_of(round_trip_story_map())
            renamed.epics[0].name = "Pay All Bills"
            with RewrittenLines.gathering() as taken_off:
                redrawn = DrawIOStoryMap().render(renamed, Written(previous=held))
            saved = KeptDocument(Format("drawio"), True, rewritten=tuple(taken_off)).onto(held, redrawn).text
            self.bar = _box_of(saved, renamed.epics[0].drawn_id)
            self.others = [_box_of(saved, old), _box_of(saved, "AbCdEfGhIjKlMnOpQrSt-1")]

        with it("should draw the new bar over neither the old bar nor the person's cell"):
            expect([_overlap(self.bar, other) for other in self.others]).to(equal([False, False]))

    with context("that holds a Story directly under a top-level Epic"):
        with before.each:
            self.source = DrawIOStoryMapFixture().with_4_epics_and_3_epics_and_1_story()
            story = DrawIOStory("Story 2.1", 1, StoryType.USER)
            story.actors = ["Customer"]
            self.source.epics[1].stories.append(story)
            self.parsed = self.drawio.parse(self.source.save())

        with it("should draw the Story under its Epic"):
            expect([story.name for story in self.parsed.epics[1].stories]).to(equal(["Story 2.1"]))

    with context("that holds several Stories directly under a top-level Epic"):
        with before.each:
            self.source = DrawIOStoryMapFixture().with_4_epics_and_3_epics_and_1_story()
            for order in range(1, 4):
                self.source.epics[1].stories.append(DrawIOStory(f"Story 2.{order}", order, StoryType.USER))

        with it("should start the next Epic after the last of those Stories"):
            last_story = self.source.epics[1].stories[-1]
            expect(self.source.epics[2].x >= last_story.x + DrawIOStory.size).to(be_true)

    with context("rendering the thin-slice view with a story directly under an epic"):
        with before.each:
            self.source = DrawIOStoryMapFixture().with_4_epics_and_3_epics_and_1_story()
            self.source.epics[1].stories.append(DrawIOStory("Story 2.1", 1, StoryType.USER))
            self.source.increments.append(Increment("Increment A", 1, [Story("Story 2.1", 1)]))
            cells = ET.fromstring(self.source.save_thin_slice()).findall(".//mxCell")
            self.stories = [c for c in cells if c.attrib.get("style", "").startswith("increment-story;")]

        with it("should place the story in its epic's column"):
            expect(self.stories).to(have_len(1))

    # Card de297ab137fd: a thin slice's epic headers were drawn for no node, so a rename of an epic replayed into the
    # thin slice's drawing could not tell which header it became (CellDrawnWithoutPath), and every synch failed.
    with context("rendering the thin-slice view of epics read at their paths"):
        with before.each:
            self.source = DrawIOStoryMapFixture().with_4_epics_and_3_epics_and_1_story()
            first = self.source.epics[0]
            first.read_path = "epic-1"
            first.epics[0].read_path = "epic-1/epic-1-1"
            stories = {story.name: story for story in self.source.descendants.stories()}
            self.source.increments.append(Increment("Increment A", 1, [stories["Story 1.1.1"]]))
            with DrawnPaths.gathering() as self.keys:
                self.source.save_thin_slice()

        with it("should say each epic's header draws the epic at its path"):
            expect(self.keys[first_slug(self.source)]).to(equal(("epic-1", "header")))

        with it("should say each sub-epic's header draws the sub-epic at its path"):
            expect(self.keys[self.source.epics[0].epics[0].cell_id]).to(equal(("epic-1/epic-1-1", "header")))

    with context("rendering the thin-slice view with a later increment that retires a story the first one delivers"):
        with before.each:
            self.source = DrawIOStoryMapFixture().with_4_epics_and_3_epics_and_1_story()
            stories = {story.name: story for story in self.source.descendants.stories()}
            self.source.increments.append(Increment("Built", 1, [stories["Story 1.1.1"], stories["Story 1.2.1"]]))
            change = Increment("Change", 2, [stories["Story 1.3.1"]])
            change.retires = [stories["Story 1.1.1"]]
            self.source.increments.append(change)
            cells = ET.fromstring(self.source.save_thin_slice()).findall(".//mxCell")
            self.fills = {c.attrib["value"]: c.attrib["style"].split("fillColor=")[1].split(";")[0]
                          for c in cells if c.attrib.get("style", "").startswith("increment-story;")}

        with it("should fill the retired story's card in the retired colour"):
            expect(self.fills["Story 1.1.1"]).to(equal(DrawIOIncrement.retired_fill))

        with it("should fill every other card as a story"):
            expect({self.fills["Story 1.2.1"], self.fills["Story 1.3.1"]}).to(equal({DiagramStory.fill}))

    with context("rendering the thin-slice view with one story name in two sub-epics"):
        with before.each:
            self.source = DrawIOStoryMapFixture().with_4_epics_and_3_epics_and_1_story()
            self.source.epics[0].epics[1].stories[0].name = "Story 1.1.1"
            self.source.increments.append(
                Increment("Increment A", 1, [Story("Story 1.1.1", 1), Story("Story 1.1.1", 2)])
            )
            cells = ET.fromstring(self.source.save_thin_slice()).findall(".//mxCell")
            self.stories = [c for c in cells if c.attrib.get("style", "").startswith("increment-story;")]
            self.ids = [c.attrib["id"] for c in cells]

        with it("should give every cell its own id"):
            expect(len(set(self.ids))).to(equal(len(self.ids)))

        with it("should place each story under its own sub-epic"):
            expect(len({c.find("mxGeometry").attrib["x"] for c in self.stories})).to(equal(2))

    with context("rendering the thin-slice view with sub-epics nested two deep under a sub-epic"):
        with before.each:
            self.source = DrawIOStoryMap()
            epic = DrawIOEpic("Create Hero", 1)
            compose = DrawIOEpic("Compose Powers", 1)
            compose.stories.append(DrawIOStory("Name Power", 1, StoryType.USER))
            attack = DrawIOEpic("Compose Attack Power", 1)
            attack.stories.append(DrawIOStory("Compose Damage Effect", 1, StoryType.USER))
            extras = DrawIOEpic("Apply Power Extra", 2)
            extras.stories.append(DrawIOStory("Apply Area Extra", 1, StoryType.USER))
            delivery = DrawIOEpic("Apply Delivery Extra", 1)
            delivery.stories.append(DrawIOStory("Apply Accurate Extra", 1, StoryType.USER))
            extras.epics.append(delivery)
            compose.epics.extend([attack, extras])
            epic.epics.append(compose)
            self.source.epics.append(epic)
            stories = {story.name: story for story in self.source.descendants.stories()}
            self.source.increments.append(Increment("Walking skeleton", 1, [stories[name] for name in stories]))
            self.source.increments.append(Increment("Ranged", 2, [stories["Apply Accurate Extra"], stories["Compose Damage Effect"]]))
            self.boxes = _thin_slice_boxes(self.source.save_thin_slice())
            self.row_pitch = SUBEPIC_HEIGHT + SUBEPIC_DEPTH_GAP

        with it("should draw a header for each nested sub-epic one row below the sub-epic it is nested in"):
            compose, attack = self.boxes["Compose Powers"], self.boxes["Compose Attack Power"]
            expect(attack[1] - compose[1]).to(equal(self.row_pitch))

        with it("should draw a header two deep one row further down"):
            extras, delivery = self.boxes["Apply Power Extra"], self.boxes["Apply Delivery Extra"]
            expect(delivery[1] - extras[1]).to(equal(self.row_pitch))

        with it("should put each story under the header of the sub-epic that holds it, in every lane"):
            expect(_cards_outside_their_headers(self.boxes, {
                "Name Power": "Compose Powers", "Compose Damage Effect": "Compose Attack Power",
                "Apply Area Extra": "Apply Power Extra", "Apply Accurate Extra": "Apply Delivery Extra",
            })).to(equal([]))

        with it("should keep a sub-epic's own stories out from under its nested sub-epics' headers"):
            nested = [self.boxes[name] for name in ("Compose Attack Power", "Apply Power Extra", "Apply Delivery Extra")]
            own = [card for card in self.boxes["cards"] if card[0] == "Name Power"]
            expect([card for card in own if any(_within(card[1], header) for header in nested)]).to(equal([]))

        with it("should lay no header over another of its row"):
            rows = {}
            for name in ("Compose Attack Power", "Apply Power Extra"):
                rows.setdefault(self.boxes[name][1], []).append(self.boxes[name])
            expect([pair for row in rows.values() for pair in zip(row, row[1:]) if pair[0][0] + pair[0][2] > pair[1][0]]).to(equal([]))

        with it("should start the first lane below the deepest header row"):
            deepest = self.boxes["Apply Delivery Extra"]
            expect(min(card[1][1] for card in self.boxes["cards"]) > deepest[1] + deepest[3]).to(be_true)

    with context("rendering the thin-slice view again over a drawing whose headers stand where the map no longer puts them"):
        with before.each:
            self.source = DrawIOStoryMapFixture().with_4_epics_and_3_epics_and_1_story()
            stories = {story.name: story for story in self.source.descendants.stories()}
            self.source.increments.append(Increment("Increment A", 1, [stories["Story 1.1.1"], stories["Story 1.3.1"]]))
            self.source.increments.append(Increment("Increment B", 2, [stories["Story 1.2.1"]]))
            self.clean = self.source.save_thin_slice()
            self.messed = _with_geometry(self.clean, {
                "epic-1": {"x": "5000", "width": "41850"},
                "epic-1/epic-1-2": {"x": "60000", "width": "19648"},
                "epic-4": {"x": "20"},
                "inc-lane/increment-a/story-1-3-1": {"x": "61000"},
            })
            self.drawn = DrawIOStoryMap().copy_of(self.source).render_thin_slice(Written(previous=self.messed))
            self.boxes = _thin_slice_boxes(self.drawn)

        with it("should draw every epic and sub-epic header where a clean render draws it"):
            clean = _thin_slice_boxes(self.clean)
            names = [f"Epic {i}" for i in range(1, 5)] + [f"Epic 1.{j}" for j in range(1, 4)]
            expect({name: self.boxes[name] for name in names}).to(equal({name: clean[name] for name in names}))

        with it("should keep every card under the header of the sub-epic that holds it"):
            expect(_cards_outside_their_headers(self.boxes, {
                "Story 1.1.1": "Epic 1.1", "Story 1.2.1": "Epic 1.2", "Story 1.3.1": "Epic 1.3",
            })).to(equal([]))

    with context("that holds a Story with an actor under a nested sub-epic"):
        with before.each:
            self.source = DrawIOStoryMap()
            epic = DrawIOEpic("Epic 1", 1)
            sub_epic = DrawIOEpic("Epic 1.1", 1)
            nested_sub_epic = DrawIOEpic("Epic 1.1.1", 1)
            story = DrawIOStory("Story 1.1.1.1", 1, StoryType.USER)
            story.actors = ["Customer"]
            nested_sub_epic.stories.append(story)
            sub_epic.epics.append(nested_sub_epic)
            epic.epics.append(sub_epic)
            self.source.epics.append(epic)
            self.text = self.source.save()

        with it("should draw the actor above the Story"):
            expect(self.drawio.parse(self.text).epics[0].epics[0].epics[0].stories[0].actors).to(equal(["Customer"]))

    # draw.io saves cells back to front, so bringing one forward or back moves it in the file without moving it on screen.
    with context("that has been rendered and saved with its cells in reverse order"):
        with before.each:
            self.original = DrawIOStoryMapFixture().with_4_epics_and_3_epics_and_1_story()
            first_sub_epic = self.original.epics[0].epics[0]
            first_sub_epic.stories.append(DrawIOStory("Story 1.1.2", 2, StoryType.USER))
            first_sub_epic.stories[1].actors = ["Customer"]
            tree = ET.fromstring(self.original.save())
            root = tree.find(".//root")
            cells = list(root)[2:]
            for cell in cells:
                root.remove(cell)
            root.extend(reversed(cells))
            self.parsed = self.drawio.parse(ET.tostring(tree, encoding="unicode"))

        with it("should read every Epic in left-to-right order"):
            expect([epic.name for epic in self.parsed.epics]).to(equal(["Epic 1", "Epic 2", "Epic 3", "Epic 4"]))

        with it("should read each sub-epic under the Epic it sits beneath"):
            expect([sub.name for sub in self.parsed.epics[0].epics]).to(equal(["Epic 1.1", "Epic 1.2", "Epic 1.3"]))

        with it("should read each Story under the sub-epic it sits beneath, left to right"):
            expect([story.name for story in self.parsed.epics[0].epics[0].stories]).to(equal(["Story 1.1.1", "Story 1.1.2"]))

        with it("should keep the actor shown above a Story"):
            expect(self.parsed.epics[0].epics[0].stories[1].actors).to(equal(["Customer"]))

    with context("that is not a valid DrawIO document"):
        with context("the parse"):
            with it("should be rejected"):
                expect(lambda: self.drawio.parse("<not-drawio/>")).to(
                    raise_error(UnreadableDrawio)
                )

    with context("rendering the thin-slice view for a StoryMap with 2 increments"):
        with before.each:
            self.source = DrawIOStoryMapFixture().with_4_epics_and_3_epics_and_1_story()
            stories = {story.name: story for story in self.source.descendants.stories()}
            inc_a = Increment(
                "Increment A - first outcome",
                1,
                [stories["Story 1.1.1"], stories["Story 1.2.1"]],
            )
            inc_b = Increment("Increment B - second outcome", 2, [stories["Story 1.3.1"]])
            self.source.increments.append(inc_a)
            self.source.increments.append(inc_b)
            self.text = self.source.save_thin_slice()

        with it("should serialize as a valid DrawIO document with mxfile envelope"):
            root_el = ET.fromstring(self.text)
            expect(root_el.tag).to(equal("mxfile"))
            graph_model = root_el.find(".//mxGraphModel")
            expect(graph_model is not None).to(be_true)

        with it("should render epic column headers, inc-lane label + bg cells, and story cells"):
            all_cells = [c for c in ET.fromstring(self.text).findall(".//mxCell[@vertex='1']")]
            epic_cells = [
                c for c in all_cells if c.attrib.get("style", "").startswith("epic")
            ]
            inc_labels = [
                c for c in all_cells if c.attrib.get("style", "").startswith("inc-lane-label;")
            ]
            inc_bgs = [
                c for c in all_cells if c.attrib.get("style", "").startswith("inc-lane;")
            ]
            increment_stories = [
                c for c in all_cells if c.attrib.get("style", "").startswith("increment-story;")
            ]
            expect(len(epic_cells) > 0).to(be_true)
            expect(inc_labels).to(have_len(2))
            expect(inc_bgs).to(have_len(2))
            expect(increment_stories).to(have_len(3))

        with it("should widen a sub-epic to hold its fullest lane's stories on one row"):
            stories = {story.name: story for story in self.source.descendants.stories()}
            self.source.increments.append(Increment("Increment C - crowded", 3, [stories["Story 1.1.1"]] * 4))
            cells = ET.fromstring(self.source.save_thin_slice()).findall(".//mxCell[@vertex='1']")
            crowded = [c for c in cells if c.attrib.get("id", "").startswith("inc-lane/increment-c-crowded/story")]
            expect(len({c.find("mxGeometry").attrib["y"] for c in crowded})).to(equal(1))

        with it("should start the first increment lane below the sub-epic headers"):
            cells = ET.fromstring(self.text).findall(".//mxCell[@vertex='1']")
            header_bottom = max(
                int(c.find("mxGeometry").attrib["y"]) + int(c.find("mxGeometry").attrib["height"])
                for c in cells if c.attrib.get("style", "").startswith(("epic", "subepic"))
            )
            first_lane_y = min(
                int(c.find("mxGeometry").attrib["y"])
                for c in cells if c.attrib.get("style", "").startswith("inc-lane;")
            )
            expect(first_lane_y > header_bottom).to(be_true)

        with it("should position the second increment lane below the first"):
            tree = ET.fromstring(self.text)
            labels = sorted(
                (
                    c for c in tree.findall(".//mxCell[@vertex='1']")
                    if c.attrib.get("style", "").startswith("inc-lane-label;")
                ),
                key=lambda c: int(c.find("mxGeometry").attrib["y"]),
            )
            expect(labels).to(have_len(2))
            first_y = int(labels[0].find("mxGeometry").attrib["y"])
            second_y = int(labels[1].find("mxGeometry").attrib["y"])
            expect(second_y > first_y).to(be_true)

        with it("should position label cells to the left of the story grid"):
            tree = ET.fromstring(self.text)
            label = next(
                c for c in tree.findall(".//mxCell[@vertex='1']")
                if c.attrib.get("style", "").startswith("inc-lane-label;")
            )
            label_x = int(label.find("mxGeometry").attrib["x"])
            expect(label_x < LEFT_MARGIN_X).to(be_true)

        with context("read back into a map holding the same stories"):
            with before.each:
                self.read = DrawIOStoryMapFixture().with_4_epics_and_3_epics_and_1_story().load_thin_slice(self.text)

            with it("should recover both increments by name"):
                expect([increment.name for increment in self.read.increments]).to(
                    equal(["Increment A - first outcome", "Increment B - second outcome"])
                )

            with it("should deliver the map's own stories"):
                own = self.read.descendants.stories()
                expect(all(any(story is mine for mine in own) for increment in self.read.increments for story in increment.stories)).to(be_true)

            with it("should leave each story under its own epic"):
                expect([story.parent.name for story in self.read.increments[0].stories]).to(equal(["Epic 1.1", "Epic 1.2"]))

    with context("that stacks nested sub-epics by depth (parent above children)"):
        with before.each:
            self.source = DrawIOStoryMap()
            epic = DrawIOEpic("Create Hero", 1)
            compose = DrawIOEpic("Compose Powers", 1)
            attack = DrawIOEpic("Compose Attack Power", 1)
            attack.stories.append(DrawIOStory("Compose Damage Effect", 1, StoryType.USER))
            extras = DrawIOEpic("Apply Power Extra", 2)
            extras.stories.append(DrawIOStory("Apply Area Extra", 1, StoryType.USER))
            delivery = DrawIOEpic("Apply Delivery Extra", 1)
            delivery.stories.append(DrawIOStory("Apply Accurate Extra", 1, StoryType.USER))
            extras.epics.append(delivery)
            compose.epics.append(attack)
            compose.epics.append(extras)
            epic.epics.append(compose)
            self.source.epics.append(epic)
            self.text = self.source.save()
            self.tree = ET.fromstring(self.text)
            self.row_pitch = SUBEPIC_HEIGHT + SUBEPIC_DEPTH_GAP

            self.compose_geo = None
            self.attack_geo = None
            self.extras_geo = None
            self.delivery_geo = None
            for c in self.tree.findall(".//mxCell[@vertex='1']"):
                cid = c.attrib.get("id", "")
                style = c.attrib.get("style", "")
                if not style.startswith("subepic:"):
                    continue
                geo = c.find("mxGeometry")
                if cid.endswith("/compose-powers") and cid.count("/") == 1:
                    self.compose_geo = geo
                elif cid.endswith("/compose-attack-power"):
                    self.attack_geo = geo
                elif cid.endswith("/apply-power-extra") and "delivery" not in cid:
                    self.extras_geo = geo
                elif cid.endswith("/apply-delivery-extra"):
                    self.delivery_geo = geo

        with it("should place depth-0 sub-epics above depth-1 children"):
            expect(self.compose_geo is not None).to(be_true)
            expect(self.attack_geo is not None).to(be_true)
            expect(int(self.compose_geo.attrib["y"])).to(
                equal(int(self.attack_geo.attrib["y"]) - self.row_pitch)
            )

        with it("should place depth-1 sub-epics above depth-2 children"):
            expect(self.extras_geo is not None).to(be_true)
            expect(self.delivery_geo is not None).to(be_true)
            expect(int(self.extras_geo.attrib["y"])).to(
                equal(int(self.delivery_geo.attrib["y"]) - self.row_pitch)
            )

        with it("should span parent width across own stories plus nested children"):
            # Apply Power Extra: 1 own story + Apply Delivery Extra (1 story) = 2 cols
            # width = 2 * 60 - 10 = 110
            expect(int(self.extras_geo.attrib["width"])).to(equal(110))

        with it("should place own stories left of nested child sub-epics"):
            expect(int(self.extras_geo.attrib["x"])).to(
                equal(int(self.delivery_geo.attrib["x"]) - 60)
            )

        with it("should round-trip nested hierarchy"):
            parsed = self.drawio.parse(self.text)
            compose = parsed.epics[0].epics[0]
            expect(compose.name).to(equal("Compose Powers"))
            expect(compose.epics).to(have_len(2))
            extras = compose.epics[1]
            expect(extras.name).to(equal("Apply Power Extra"))
            expect([s.name for s in extras.stories]).to(equal(["Apply Area Extra"]))
            expect(extras.epics).to(have_len(1))
            expect(extras.epics[0].name).to(equal("Apply Delivery Extra"))

    with context("that renders a shaping outline with estimates and no phantom stories"):
        with before.each:
            self.source = DrawIOStoryMap()
            epic = DrawIOEpic("Move money", 1)
            epic.estimate = "approx 22-27 total stories"
            compose = DrawIOEpic("Compose transfer", 1)
            compose.stories.append(DrawIOStory("Draft transfer details", 1, StoryType.USER))
            compose.estimate = "approx 2-3 more stories (validation)"
            approve = DrawIOEpic("Approve transfer", 2)
            approve.estimate = "approx 4-6 more stories (review)"
            epic.epics.append(compose)
            epic.epics.append(approve)
            self.source.epics.append(epic)
            self.text = self.source.save()
            self.tree = ET.fromstring(self.text)

        with it("should render * estimate labels below sub-epics beside stories"):
            estimate_cells = [
                c for c in self.tree.findall(".//mxCell[@vertex='1']")
                if c.attrib.get("style", "").startswith("estimate")
            ]
            expect(estimate_cells).to(have_len(2))
            expect(estimate_cells[0].attrib.get("value", "").startswith("* ")).to(be_true)

        with it("should place epic estimate as plain text above the epic bar"):
            epic_estimate = [
                c for c in self.tree.findall(".//mxCell[@vertex='1']")
                if c.attrib.get("id", "").endswith("/epic-estimate")
            ]
            expect(epic_estimate).to(have_len(1))
            expect(epic_estimate[0].attrib.get("style", "").startswith("text;")).to(be_true)
            expect(epic_estimate[0].attrib.get("value")).to(
                equal("* approx 22-27 total stories")
            )
            geo = epic_estimate[0].find("mxGeometry")
            expect(int(geo.attrib["y"])).to(equal(100))

        with it("should not invent stories that are not on the model"):
            story_cells = [
                c for c in self.tree.findall(".//mxCell[@vertex='1']")
                if c.attrib.get("style", "").startswith("story:")
            ]
            expect(story_cells).to(have_len(1))

        with context("parsed back from the diagram"):
            with before.each:
                self.parsed = self.drawio.parse(self.text)

            with it("should round-trip estimates on epic and sub-epics"):
                expect(self.parsed.epics[0].estimate).to(
                    equal("approx 22-27 total stories")
                )
                expect(self.parsed.epics[0].epics[0].estimate).to(
                    equal("approx 2-3 more stories (validation)")
                )
                expect(self.parsed.epics[0].epics[1].estimate).to(
                    equal("approx 4-6 more stories (review)")
                )


_LINKED_MAP = """# (E) Onboard A Customer
## (E) Get Sim
### (S) Customer --> Select Sim
### (S) Customer --> Activate Sim
"""

# The same map as a person writes it before any identity is given, read from its text alone.
_UNMARKED_MAP = """# (E) Onboard A Customer
## (E) Get Sim
### (S) Customer --> Select Sim
### (S) Customer --> Activate Sim
"""


def _story_test(story: str, identity: str) -> str:
    """A Python story test that writes story's one scenario, the story carrying identity."""
    return (
        "from story_test import given, scenario, story\n\n"
        f"with story(\"{story}\"):  # id:{identity}\n"
        "    with scenario(\"Get a sim\"):\n"
        "        with given(\"a shop\"):\n"
        "            pass\n"
    )


class _GraphDrawn:
    """files beside a story map holding _LINKED_MAP, read into a knowledge graph, and that story map drawn from the
    graph's nodes into the folder it sits in."""

    def __init__(self, files: dict, map_file: str = "story-map.md") -> None:
        from cdd_guidance.practices.stories.model.graph_story_map import GraphStoryMap
        from cdd_guidance.practices.stories.stories import Stories
        from harness.graph.rule_fixture import RuleFixture

        self._fixture = RuleFixture(Stories, {map_file: _LINKED_MAP, **files})
        root = self._fixture.root
        story_map = GraphStoryMap(self._fixture.practice.reading.story_tree, [root / map_file], root).story_map()
        self.text = DrawIOStoryMap().render(story_map, Written(folder=(root / map_file).parent))


def _links_by_label(text: str) -> dict:
    tree = ET.fromstring(text)
    return {
        holder.attrib["label"]: (holder.attrib.get("link", ""), holder.attrib.get("entry", ""))
        for holder in tree.iter("UserObject")
    }


def _boxes_by_label(text: str) -> dict:
    """Each labelled vertex's box, x, y, width and height, by its label."""
    tree = ET.fromstring(text)
    boxes = {}
    for cell in tree.iter("mxCell"):
        geometry = cell.find("mxGeometry")
        label = cell.attrib.get("value") or next((holder.attrib["label"] for holder in tree.iter("UserObject") if cell in list(holder)), "")
        if geometry is not None and label:
            boxes[label] = tuple(float(geometry.attrib.get(side, 0)) for side in ("x", "y", "width", "height"))
    return boxes


def _code_links_by_label(text: str) -> dict:
    """Each linked cell's file and line as the draw.io editor of VS Code and Cursor reads them."""
    tree = ET.fromstring(text)
    return {
        holder.attrib["label"]: (holder.attrib.get("hedietLinkedDataV1_path", ""), holder.attrib.get("hedietLinkedDataV1_start_line_x-num", ""))
        for holder in tree.iter("UserObject")
    }


with description("a DrawIO Story Map drawn from the knowledge graph in a workspace") as self:
    with context("beside a story-map.md and one story's own markdown file"):
        with before.all:
            self.text = _GraphDrawn({"story_tests/onboard-a-customer/get-sim/select_sim_story.test.md": "## Story: Select Sim\n"}).text
            self.links = _links_by_label(self.text)

        with it("should link an epic cell to its story-map.md entry"):
            expect(self.links["Onboard A Customer"][0]).to(equal("story-map.md#e-onboard-a-customer"))

        with it("should link a sub-epic cell to its story-map.md entry"):
            expect(self.links["Get Sim"][0]).to(equal("story-map.md#e-get-sim"))

        with it("should link a story cell to its own file and keep its story-map.md entry"):
            expect(self.links["Select Sim"]).to(equal((
                "story_tests/onboard-a-customer/get-sim/select_sim_story.test.md",
                "story-map.md#s-customer----select-sim",
            )))

        with it("should link a story with no file to its story-map.md entry"):
            expect(self.links["Activate Sim"][0]).to(equal("story-map.md#s-customer----activate-sim"))

        with it("should open a sub-epic cell at its story-map.md heading in the draw.io editor of VS Code and Cursor"):
            expect(_code_links_by_label(self.text)["Get Sim"]).to(equal(("../story-map.md", "1")))

        with it("should open a story cell with no file at its story-map.md heading in that editor"):
            expect(_code_links_by_label(self.text)["Activate Sim"]).to(equal(("../story-map.md", "3")))

        with it("should open a story cell with its own file at that file's first line in that editor"):
            expect(_code_links_by_label(self.text)["Select Sim"]).to(equal(("../story_tests/onboard-a-customer/get-sim/select_sim_story.test.md", "0")))

        with it("should read linked cells back into the same hierarchy"):
            parsed = DrawIOStoryMap().parse(self.text)
            stories = parsed.epics[0].epics[0].stories
            expect([story.name for story in stories]).to(equal(["Select Sim", "Activate Sim"]))
            expect(stories[0].actors).to(equal(["Customer"]))

    with context("beside a story-map.md, one story's acceptance test and another's scenarios and acceptance test"):
        with before.all:
            self.links = _links_by_label(_GraphDrawn({
                "story_tests/onboard-a-customer/get-sim/select_sim_story.test.py": _story_test("Select Sim", "st-t5egxg"),
                "story_tests/onboard-a-customer/get-sim/activate_sim_story.test.md": "## Story: Activate Sim\n",
                "story_tests/onboard-a-customer/get-sim/activate_sim_story.test.py": _story_test("Activate Sim", "st-a6qxqt"),
            }).text)

        # A story with no scenario file of its own is still told in its acceptance test.
        with it("should link a story with no scenario file to its acceptance test"):
            expect(self.links["Select Sim"][0]).to(equal("story_tests/onboard-a-customer/get-sim/select_sim_story.test.py"))

        with it("should link a story with both to its scenario file"):
            expect(self.links["Activate Sim"][0]).to(equal("story_tests/onboard-a-customer/get-sim/activate_sim_story.test.md"))

    with context("whose stories a UX map on its graph shows on screens"):
        with before.all:
            from cdd_guidance.practices.stories.model.fixtures.shown_story_map import ShownStoryMap

            shown = ShownStoryMap()
            self.shown_map = shown
            self.text = DrawIOStoryMap().render(shown.story_map, Written(folder=shown.root))
            self.links = _links_by_label(self.text)
            self.boxes = _boxes_by_label(self.text)

        with after.all:
            # Closed only when before.all made it, so a failing before.all shows its own error.
            shown_map = getattr(self, "shown_map", None)
            if shown_map is not None:
                shown_map.close()

        # A story cell holds one link already, so each screen that shows the story is a cell of its own.
        with it("should draw a cell under a story for a screen that shows it, linked to the screen's prototype"):
            expect(self.links["Select Sim Screen"][0]).to(equal("ux/design-canvas/version-1/project/screens/select-sim.dc.html"))

        with it("should place the screen's cell under its story"):
            story, screen = self.boxes["Select Sim"], self.boxes["Select Sim Screen"]
            expect((screen[0] == story[0], screen[1] >= story[1] + story[3])).to(equal((True, True)))

        with it("should draw no cell for a screen whose prototype is no file"):
            expect("Pick Plan" in self.boxes).to(be_false)

        with it("should draw no cell for a screen whose prototype is outside the folder"):
            expect("Far Screen" in self.boxes).to(be_false)

        with it("should read the map back without the screen cells"):
            stories = DrawIOStoryMap().parse(self.text).epics[0].epics[0].stories
            expect([story.name for story in stories]).to(equal(["Select Sim", "Activate Sim"]))

    with context("whose story map is kept in the folder's .context under a prefixed name"):
        with it("should link an epic cell to that story map's entry"):
            text = _GraphDrawn({}, map_file=".context/sims-story-map.md").text
            expect(_links_by_label(text)["Onboard A Customer"][0]).to(equal("sims-story-map.md#e-onboard-a-customer"))

    with context("read from its file, which no node of the graph made"):
        with it("should draw every cell without a link"):
            from cdd_guidance.practices.stories.model.markdown.nodes import MarkdownStoryMap

            text = DrawIOStoryMap().render(MarkdownStoryMap().parse(_UNMARKED_MAP), Written(folder=Path(".")))
            expect(_links_by_label(text)).to(equal({}))
            expect("link=" in text).to(be_false)
            expect("hedietLinkedDataV1" in text).to(be_false)
