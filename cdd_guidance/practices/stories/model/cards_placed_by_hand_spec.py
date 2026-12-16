"""A story map drawn again in draw.io and on a whiteboard over a drawing whose cards a person moved: one story's card far
below its line, and a whole epic moved right and down, or cards moved sideways, with notes and a frame of the person's own
beside them. Each edit of the map is drawn over that drawing by itself."""

import json
import xml.etree.ElementTree as ET

from expects import be_empty, equal, expect
from mamba import before, context, description, it

from cdd_guidance.practices.stories.model.drawio.nodes import DrawIOStoryMap
from cdd_guidance.practices.stories.model.fixtures.round_trip_story_map import outline
from cdd_guidance.practices.stories.model.markdown.nodes import MarkdownStoryMap
from cdd_guidance.practices.stories.model.whiteboard.nodes import WhiteboardStoryMap
from harness.drawio import DrawioFile
from harness.guidance.kept_document import KeptDocument
from harness.guidance.practice_formats import Written
from harness.markdown.format import Format
from harness.whiteboard import Box, Whiteboard

STORY_MAP = """# (E) Sell Books
## (E) Fill Cart
### (S) Customer --> Add Book
### (S) Customer --> Change Quantity
### (S) Customer --> Empty Cart
## (E) Check Out
### (S) Customer --> Pay For Cart
## (E) Return Books
### (S) Clerk --> Refund Book
## (E) Give Gifts
# (E) Run Shop
## (E) Count Stock
### (S) Clerk --> Count Books
"""
ADD_BOOK, EMPTY_CART, PAY, COUNT = (f"### (S) {line}\n" for line in ("Customer --> Add Book", "Customer --> Empty Cart", "Customer --> Pay For Cart", "Clerk --> Count Books"))
WRAP = "### (S) Clerk --> Wrap Gift\n"
EDITS = {
    "added last, beside a sub-epic": STORY_MAP.replace(EMPTY_CART, EMPTY_CART + WRAP),
    "added last, beside nothing": STORY_MAP + WRAP,
    "added between": STORY_MAP.replace(EMPTY_CART, WRAP + EMPTY_CART),
    "added first": STORY_MAP.replace(ADD_BOOK, WRAP + ADD_BOOK),
    "estimate": STORY_MAP.replace("## (E) Check Out\n", "## (E) Check Out\n\n* approx 4 more stories\n\n"),
    "estimate of a sub-epic with no story": STORY_MAP.replace("## (E) Give Gifts\n", "## (E) Give Gifts\n\n* approx 4 more stories\n\n"),
    "moved": STORY_MAP.replace(EMPTY_CART, "").replace(ADD_BOOK, EMPTY_CART + ADD_BOOK),
}
COUNT_STOCK_ESTIMATED = STORY_MAP.replace("## (E) Count Stock\n", "## (E) Count Stock\n\n* approx 4 more stories\n\n")
ESTIMATE = "* approx 4 more stories"
EXCHANGE = "## (E) Exchange Books\n### (S) Clerk --> Check Receipt\n### (S) Clerk --> Swap Book\n"
BUY_STOCK = "# (E) Buy Stock\n" + EXCHANGE
GIFTS, SHOP = "## (E) Give Gifts\n", "# (E) Run Shop\n"
# Each edit that adds a bar, with the bar it goes after and the first bar right of it.
BARS_ADDED = {
    "sub-epic between two": (STORY_MAP.replace("## (E) Return Books\n", EXCHANGE + "## (E) Return Books\n"), "Exchange Books", "Check Out", "Return Books"),
    "sub-epic first": (STORY_MAP.replace("## (E) Fill Cart\n", EXCHANGE + "## (E) Fill Cart\n"), "Exchange Books", "", "Fill Cart"),
    "sub-epic last": (STORY_MAP.replace(GIFTS, GIFTS + EXCHANGE), "Exchange Books", "Give Gifts", "Run Shop"),
    "epic between two": (STORY_MAP.replace(SHOP, BUY_STOCK + SHOP), "Buy Stock", "Sell Books", "Run Shop"),
    "epic first": (BUY_STOCK + STORY_MAP, "Buy Stock", "", "Sell Books"),
}
# The widest space a layout leaves between two bars side by side: between two epics on a whiteboard.
WIDEST_GAP = 18
# The person's own: a note under the card of Refund Book, one that reaches from Check Out over Return Books, and a frame
# round both of these.
NOTE, REACHING, FRAME = "Ask finance", "Before the summer", "Counter"
# How far a person moved the card of Change Quantity down, and the epic Run Shop right and down.
CARD_DOWN, EPIC_RIGHT, EPIC_DOWN = 900, 700, 60


class Drawn:
    """A story map drawn in one format, read by where each bar, card and estimate stands."""

    def __init__(self, story_map_class: type, text: str) -> None:
        self._format = story_map_class
        self.text = text

    @classmethod
    def in_each_format(cls) -> "list[Drawn]":
        return [cls(format, format().render(MarkdownStoryMap().parse(STORY_MAP))) for format in (DrawIOStoryMap, WhiteboardStoryMap)]

    def again(self, markdown: str) -> "Drawn":
        """The story map markdown writes, drawn over this drawing and saved onto it, the person's own elements kept."""
        rendered = self._format().render(MarkdownStoryMap().parse(markdown), Written(self.text))
        return Drawn(self._format, KeptDocument(Format("drawio" if self._format is DrawIOStoryMap else "whiteboard"), layout_kept=True).onto(self.text, rendered).text)

    @property
    def outline(self) -> list:
        return outline(self._format().parse(self.text), with_scenarios=False)

    @property
    def boxes(self) -> dict:
        """The box of each bar, story card and estimate, by its words."""
        if self._format is DrawIOStoryMap:
            return {cell.label.strip(): cell.box for cell in DrawioFile.from_text(self.text).whole.cells if cell.is_vertex and cell.label and not cell.id.endswith("/actor")}
        return {element.record["text"].splitlines()[-1]: Box(*(element.record[side] for side in "xywh")) for element in Whiteboard.from_text(self.text).whole_elements}

    @property
    def cards(self) -> dict:
        bars = ("Sell Books", "Fill Cart", "Check Out", "Return Books", "Give Gifts", "Run Shop", "Count Stock", "Exchange Books", "Buy Stock")
        return {words: box for words, box in self.boxes.items() if words not in (*bars, FRAME)}

    def moved_from(self, held: "Drawn") -> dict:
        """How far right and down each bar, card and element of the person's stands from where held has it."""
        return {words: (round(self.boxes[words].x - box.x, 3), round(self.boxes[words].y - box.y, 3)) for words, box in held.boxes.items()}

    def wider_than(self, held: "Drawn", words: str) -> float:
        return round(self.boxes[words].w - held.boxes[words].w, 3)

    def laid_out_by_hand(self) -> "Drawn":
        """This drawing once the person moved one card down and the second epic right and down."""
        first, card = self.boxes["Run Shop"].x, self.boxes["Change Quantity"]
        return Drawn(self._format, (self._drawing_moved if self._format is DrawIOStoryMap else self._board_moved)(lambda x: self._moved_by(x, first, card)))

    def moved_sideways(self) -> "Drawn":
        """This drawing once the person put the cards of Fill Cart one below another, moved the card of Count Books past
        the right of its bar, and drew two notes and a frame of their own."""
        boxes = self.boxes
        add, change, empty = boxes["Add Book"], boxes["Change Quantity"], boxes["Empty Cart"]
        moves = {"Change Quantity": (add.x - change.x, CARD_DOWN), "Empty Cart": (add.x - empty.x, 2 * CARD_DOWN), "Count Books": (3 * add.w, 0)}
        refund, first, last = boxes["Refund Book"], boxes["Check Out"], boxes["Return Books"]
        own = {
            NOTE: Box(refund.x + 4, refund.y + refund.h + 120, refund.w - 8, 30),
            REACHING: Box(first.x + 4, boxes["Sell Books"].y - 300, _right(last) - first.x - 8, 30),
            FRAME: Box(first.x - 2, first.y - 2, _right(last) - first.x + 4, refund.y + refund.h + 200 - first.y),
        }
        return self.with_cards_moved(moves, own)

    def with_cards_moved(self, moves: dict, own: "dict | None" = None) -> "Drawn":
        """This drawing once the person moved each card moves names right and down, and drew own, each of their words in
        its box."""
        return Drawn(self._format, (self._drawing_with if self._format is DrawIOStoryMap else self._board_with)(moves, own or {}))

    def _drawing_with(self, moves: dict, own: dict) -> str:
        drawing = DrawioFile.from_text(self.text)
        for cell in drawing.whole.cells:
            words = next((words for words in moves if cell.label.strip() == words or cell.id.removesuffix("/actor").endswith(words.lower().replace(" ", "-"))), None)
            if words is not None:
                place = cell.element.find("mxGeometry")
                for side, by in zip("xy", moves[words]):
                    place.set(side, str(float(place.get(side)) + by))
        for words, box in own.items():
            drawing.pages[0].add(f"own-{words.split()[0].lower()}", words, "shape=note;whiteSpace=wrap;", box)
        return drawing.save()

    def _board_with(self, moves: dict, own: dict) -> str:
        board = json.loads(self.text)
        for element in board["elements"].values():
            right, down = moves.get(element["text"].splitlines()[-1] if element["text"] else "", (0, 0))
            element.update(x=element["x"] + right, y=element["y"] + down)
        for words, box in own.items():
            name = f"own-{words.split()[0].lower()}"
            board["elements"][name] = {"type": "container" if words == FRAME else "note", "text": words, "x": box.x, "y": box.y, "w": box.w, "h": box.h}
            board["order"].append(name)
        return json.dumps(board)

    def _moved_by(self, x: float, first: float, card) -> tuple:
        return (EPIC_RIGHT, EPIC_DOWN) if x >= first else (0, CARD_DOWN if x == card.x else 0)

    def _drawing_moved(self, by) -> str:
        document = ET.fromstring(self.text)
        for cell in document.iter("mxCell"):
            place = cell.find("mxGeometry")
            if place is not None and cell.get("vertex"):
                right, down = by(float(place.get("x")))
                place.set("x", str(float(place.get("x")) + right))
                place.set("y", str(float(place.get("y")) + down))
        return ET.tostring(document, encoding="unicode")

    def _board_moved(self, by) -> str:
        board = json.loads(self.text)
        for element in board["elements"].values():
            right, down = by(element["x"])
            element.update(x=element["x"] + right, y=element["y"] + down)
        return json.dumps(board)


def _right(box) -> float:
    return box.x + box.w


SMALL_SHOP = """# (E) Sell Books
## (E) Fill Cart
### (S) Customer --> Add Book
## (E) Check Out
### (S) Customer --> Pay For Cart
## (E) Return Books
### (S) Clerk --> Refund Book
# (E) Run Shop
## (E) Count Stock
### (S) Clerk --> Count Books
### (S) Clerk --> Order Books
"""
# What the map held before and holds no more: a story among the others, and an epic at the end.
OLD_STORY, OLD_EPIC = "### (S) Clerk --> Lend Book\n", "# (E) Post Books\n## (E) Send Parcel\n### (S) Clerk --> Weigh Parcel\n"
OLD = {"Lend Book", "Post Books", "Send Parcel", "Weigh Parcel"}
EXCHANGED = SMALL_SHOP.replace(SHOP, "## (E) Exchange Books\n" + SHOP)
COPY = "Count Books Again"
# The id the draw.io editor gives a cell a person copies.
COPY_ID = "Xk2mQ9ZtLr4WvB7nHs1P-12"


def _arrow(cell_id: str, points: "dict[str, tuple]", **ends: str) -> ET.Element:
    """An arrow drawn by hand in draw.io, joined to the cells ends names, through bends, its loose ends at points."""
    cell = ET.Element("mxCell", attrib={"id": cell_id, "style": "endArrow=classic;", "edge": "1", "parent": "1", **ends})
    geometry = ET.SubElement(cell, "mxGeometry", attrib={"relative": "1", "as": "geometry"})
    for name in ("sourcePoint", "targetPoint"):
        if name in points:
            ET.SubElement(geometry, "mxPoint", attrib={"x": str(points[name][0]), "y": str(points[name][1]), "as": name})
    bends = ET.SubElement(geometry, "Array", attrib={"as": "points"})
    for x, y in points.get("bends", ()):
        ET.SubElement(bends, "mxPoint", attrib={"x": str(x), "y": str(y)})
    return cell


def _points_of(drawing: str, cell_id: str) -> list:
    cell = next(cell for cell in ET.fromstring(drawing).iter("mxCell") if cell.get("id") == cell_id)
    return [(float(point.get("x")), float(point.get("y"))) for point in cell.iter("mxPoint")]


with description("the drawings of a story map whose cards a person moved, drawn again after an edit") as self:
    with before.all:
        self.laid_out = Drawn.in_each_format()
        self.by_hand = [drawn.laid_out_by_hand() for drawn in self.laid_out]
        self.after = {edit: [drawn.again(markdown) for drawn in self.by_hand] for edit, markdown in EDITS.items()}
        self.placed = lambda edit: [drawn.boxes for drawn in self.after[edit]]
        self.sideways = [drawn.moved_sideways() for drawn in self.laid_out]
        among_them = [STORY_MAP + WRAP, EDITS["added last, beside a sub-epic"], EDITS["estimate"], COUNT_STOCK_ESTIMATED, STORY_MAP.replace("## (E) Fill Cart\n", "## (E) Fill Cart\n\n* approx 4 more stories\n\n")]
        self.among_them = [(held.again(markdown), held, markdown) for held in self.sideways for markdown in among_them]

    with it("should leave every card and bar it held where it stood"):
        moved = {edit: [(words, box) for drawn, held in zip(again, self.by_hand) for words, box in held.boxes.items() if (drawn.boxes[words].x, drawn.boxes[words].y) != (box.x, box.y)] for edit, again in self.after.items() if edit != "moved"}
        expect({edit: found for edit, found in moved.items() if found}).to(be_empty)

    with it("should put a story added after the last one below it, where another sub-epic stands beside it"):
        expect([(boxes["Wrap Gift"].x == boxes["Empty Cart"].x, boxes["Wrap Gift"].y > boxes["Empty Cart"].y) for boxes in self.placed("added last, beside a sub-epic")]).to(equal([(True, True)] * 2))

    with it("should put a story added after the last one beside it, where nothing stands, and grow its sub-epic and epic over it"):
        beside = [(boxes["Wrap Gift"].x > boxes["Count Books"].x, boxes["Wrap Gift"].y == boxes["Count Books"].y, *(_right(boxes[bar]) >= _right(boxes["Wrap Gift"]) for bar in ("Count Stock", "Run Shop"))) for boxes in self.placed("added last, beside nothing")]
        expect(beside).to(equal([(True, True, True, True)] * 2))

    with it("should put a story added between two others below the one before it"):
        expect([(boxes["Wrap Gift"].x == boxes["Change Quantity"].x, boxes["Wrap Gift"].y > boxes["Change Quantity"].y) for boxes in self.placed("added between")]).to(equal([(True, True)] * 2))

    with it("should put a sub-epic's estimate below its last story, where another sub-epic stands beside it"):
        expect([(boxes[ESTIMATE].x == boxes["Pay For Cart"].x, boxes[ESTIMATE].y > boxes["Pay For Cart"].y, _right(boxes[ESTIMATE]) <= _right(boxes["Check Out"])) for boxes in self.placed("estimate")]).to(equal([(True, True, True)] * 2))

    with it("should move only the story an edit puts before another"):
        moved = [[words for words, box in held.boxes.items() if (boxes[words].x, boxes[words].y) != (box.x, box.y)] for boxes, held in zip(self.placed("moved"), self.by_hand)]
        expect(moved).to(equal([["Empty Cart"]] * 2))

    with it("should read back as the story map after each edit"):
        otherwise = [edit for edit, again in self.after.items() for drawn in again if drawn.outline != outline(MarkdownStoryMap().parse(EDITS[edit]), with_scenarios=False)]
        expect(otherwise).to(be_empty)

    with it("should draw no card over another"):
        covered = [(edit, words, other) for edit, again in self.after.items() for drawn in again for at, (words, box) in enumerate(drawn.cards.items()) for other, its in list(drawn.cards.items())[at + 1:] if box.overlaps(its)]
        expect(covered).to(be_empty)

    with it("should lay a drawing nobody moved a card of out again, each sub-epic's stories side by side"):
        line = [drawn.again(EDITS["added last, beside a sub-epic"]).boxes for drawn in self.laid_out]
        names = ("Add Book", "Change Quantity", "Empty Cart", "Wrap Gift", "Pay For Cart", "Refund Book", "Count Books")
        expect([(len({boxes[name].y for name in names}), sorted(names, key=lambda name: boxes[name].x) == list(names)) for boxes in line]).to(equal([(1, True)] * 2))

    with it("should put a story and an estimate where a person moved cards sideways among them, moving nothing"):
        expect([set(again.moved_from(held).values()) for again, held, _ in self.among_them]).to(equal([{(0, 0)}] * 10))
        expect([again.outline == outline(MarkdownStoryMap().parse(markdown), with_scenarios=False) for again, _, markdown in self.among_them]).to(equal([True] * 10))

    with context("with an actor given to a story whose card a person moved"):
        with before.all:
            no_actor = STORY_MAP.replace("### (S) Customer --> Change Quantity", "### (S) Change Quantity")
            self.moved = Drawn(DrawIOStoryMap, DrawIOStoryMap().render(MarkdownStoryMap().parse(no_actor))).with_cards_moved({"Change Quantity": (0, CARD_DOWN)})
            cells = {cell.id: cell.box for cell in DrawioFile.from_text(self.moved.again(STORY_MAP).text).whole.cells if cell.is_vertex}
            card = next(name for name in cells if name.endswith("/change-quantity"))
            self.card, self.actor = cells[card], cells[f"{card}/actor"]

        with it("should keep the card where the person put it"):
            expect(self.card).to(equal(self.moved.boxes["Change Quantity"]))

        with it("should draw the actor over the card, where the person put it"):
            expect((self.actor.x, self.card.y - self.actor.h - self.actor.y < 10, self.actor.y < self.card.y)).to(equal((self.card.x, True, True)))

    with context("with a sub-epic or an epic added where no room is left for its bar"):
        with before.all:
            self.added = [(edit, bar, before_it, after_it, held, held.again(markdown)) for edit, (markdown, bar, before_it, after_it) in BARS_ADDED.items() for held in self.sideways]
            self.moved = [again.moved_from(held) for *_, held, again in self.added]
            # How far the first bar right of each new one moved.
            self.amounts = [moved[after_it][0] for (_, _, _, after_it, *_), moved in zip(self.added, self.moved)]

        with it("should put the bar just after the one before it, its stories side by side under it"):
            placed = []
            for _, bar, before_it, after_it, held, again in self.added:
                boxes, start = again.boxes, _right(held.boxes[before_it]) if before_it else held.boxes[after_it].x
                check, swap = boxes["Check Receipt"], boxes["Swap Book"]
                placed.append((0 <= boxes[bar].x - start <= WIDEST_GAP, check.y == swap.y, boxes[bar].x < check.x < swap.x < _right(boxes[bar]) - swap.w / 2))
            expect(placed).to(equal([(True, True, True)] * 10))

        with it("should move everything right of the bar right by the same amount, and nothing left of it"):
            right_of = {
                "Return Books": {"Return Books", "Refund Book", "Give Gifts", NOTE},
                "Fill Cart": {"Fill Cart", "Add Book", "Change Quantity", "Empty Cart", "Check Out", "Pay For Cart", "Return Books", "Refund Book", "Give Gifts", NOTE, REACHING, FRAME},
                "Run Shop": set(),
                "Sell Books": {"Sell Books", "Fill Cart", "Add Book", "Change Quantity", "Empty Cart", "Check Out", "Pay For Cart", "Return Books", "Refund Book", "Give Gifts", NOTE, REACHING, FRAME},
            }
            shop = {"Run Shop", "Count Stock", "Count Books"}
            wanted = [{words: (amount if words in right_of[after_it] | shop else 0, 0) for words in moved} for (_, _, _, after_it, *_), moved, amount in zip(self.added, self.moved, self.amounts)]
            expect(self.moved).to(equal(wanted))
            expect([amount > 0 for amount in self.amounts]).to(equal([True] * 10))

        with it("should grow the epic that holds a new sub-epic by that amount"):
            grown = [(again.wider_than(held, "Sell Books"), amount) for (edit, *_, held, again), amount in zip(self.added, self.amounts) if edit.startswith("sub-epic")]
            expect([by for by, _ in grown]).to(equal([amount for _, amount in grown]))

        with it("should keep a person's note beside the card it stood beside"):
            beside = [(again.boxes[NOTE].x - again.boxes["Refund Book"].x, again.boxes[NOTE].y, again.boxes[NOTE].w) for *_, again in self.added]
            expect(beside).to(equal([(held.boxes[NOTE].x - held.boxes["Refund Book"].x, held.boxes[NOTE].y, held.boxes[NOTE].w) for *_, held, _ in self.added]))

        with it("should leave a person's note that reaches across the place where it stood, at its size"):
            expect([again.boxes[REACHING] for edit, *_, again in self.added if edit == "sub-epic between two"]).to(equal([held.boxes[REACHING] for held in self.sideways]))

        with it("should grow a person's frame round both sides by that amount"):
            across = [(again.wider_than(held, FRAME), amount, moved[FRAME]) for (edit, *_, held, again), amount, moved in zip(self.added, self.amounts, self.moved) if edit == "sub-epic between two"]
            expect(across).to(equal([(amount, amount, (0, 0)) for _, amount, _ in across]))

        with it("should read back as the story map, no card drawn over another element"):
            otherwise = [edit for edit, *_, again in self.added if again.outline != outline(MarkdownStoryMap().parse(BARS_ADDED[edit][0]), with_scenarios=False)]
            covered = [(edit, words, other) for edit, *_, again in self.added for at, (words, box) in enumerate(again.cards.items()) for other, its in list(again.cards.items())[at + 1:] if box.overlaps(its)]
            expect((otherwise, covered)).to(equal(([], [])))

    with context("with a sub-epic or an epic added where the person left room for its bar"):
        with before.all:
            self.in_room = [(BARS_ADDED[edit][1:3], held, held.again(BARS_ADDED[edit][0])) for edit in ("sub-epic last", "epic between two") for held in self.by_hand]

        with it("should move nothing"):
            expect([set(again.moved_from(held).values()) for _, held, again in self.in_room]).to(equal([{(0, 0)}] * 4))

        with it("should put the bar just after the one before it"):
            expect([0 <= again.boxes[bar].x - _right(held.boxes[before_it]) <= WIDEST_GAP for (bar, before_it), held, again in self.in_room]).to(equal([True] * 4))

    with context("with a card dragged past every bar, or half under the bar beside its own, and an estimate added"):
        with before.all:
            # Past every bar in draw.io alone, whose id names the bar: a whiteboard reads such a card under the nearest one.
            pay, count = self.laid_out[0].boxes["Pay For Cart"], self.laid_out[0].boxes["Count Books"]
            past = self.laid_out[0].with_cards_moved({"Pay For Cart": (count.x + 1.5 * count.w - pay.x, CARD_DOWN)})
            half = [drawn.with_cards_moved({"Pay For Cart": (-0.4 * drawn.boxes["Pay For Cart"].w, CARD_DOWN)}) for drawn in self.laid_out]
            self.estimated = [(held.again(markdown), held, markdown) for held, markdown in ((past, COUNT_STOCK_ESTIMATED), *((held, EDITS["estimate"]) for held in half))]

        with it("should read the card and the estimate under their own sub-epics"):
            expect([again.outline == outline(MarkdownStoryMap().parse(markdown), with_scenarios=False) for again, _, markdown in self.estimated]).to(equal([True] * 3))

        with it("should move nothing"):
            expect([set(again.moved_from(held).values()) for again, held, _ in self.estimated]).to(equal([{(0, 0)}] * 3))

    with context("with a card put a little past the left of its bar, or an estimate past every bar, and a bar added there"):
        with before.all:
            exchange, last = BARS_ADDED["sub-epic between two"][0], COUNT_STOCK_ESTIMATED + BUY_STOCK
            left = [drawn.with_cards_moved({"Refund Book": (-0.3 * drawn.boxes["Refund Book"].w, 0)}) for drawn in self.laid_out]
            self.with_its_bar = [(held.again(exchange), held, exchange) for held in left]
            # Past every bar in draw.io alone, as above.
            past = self.laid_out[0].again(COUNT_STOCK_ESTIMATED)
            past = past.with_cards_moved({ESTIMATE: (3 * past.boxes[ESTIMATE].w, 0)})
            self.past = (past.again(last), past, last)

        with it("should move the card with its bar, and leave the estimate where it stood"):
            moved = [again.moved_from(held) for again, held, _ in self.with_its_bar]
            expect([(by["Refund Book"] == by["Return Books"], by["Return Books"][0] > 0) for by in moved]).to(equal([(True, True)] * 2))
            expect(self.past[0].moved_from(self.past[1])[ESTIMATE]).to(equal((0, 0)))

        with it("should read back as the story map"):
            expect([again.outline == outline(MarkdownStoryMap().parse(markdown), with_scenarios=False) for again, _, markdown in (*self.with_its_bar, self.past)]).to(equal([True] * 3))

    with context("with an estimate a person dragged under another bar"):
        with before.all:
            self.dragged = []
            for laid_out in self.laid_out:
                drawn = laid_out.again(EDITS["estimate"])
                under = drawn.boxes["Refund Book"].x - drawn.boxes[ESTIMATE].x
                held = drawn.with_cards_moved({ESTIMATE: (under, CARD_DOWN)})
                self.dragged.append((held.again(EDITS["estimate"] + WRAP), held))

        with it("should put the estimate back under its own sub-epic, moving nothing else"):
            moved = [{words for words, by in again.moved_from(held).items() if by != (0, 0)} for again, held in self.dragged]
            expect(moved).to(equal([{ESTIMATE}] * 2))
            bars = [(again.boxes["Check Out"], again.boxes[ESTIMATE]) for again, _ in self.dragged]
            expect([bar.x <= estimate.x < _right(bar) for bar, estimate in bars]).to(equal([True] * 2))

    with context("with a note a person drew round a card, no higher than it, and an estimate or a card added beside that card"):
        with before.all:
            self.noted = []
            for drawn in self.by_hand:
                card = drawn.boxes["Count Books"]
                held = drawn.with_cards_moved({}, {NOTE: Box(card.x - 4, card.y - 2, 4 * card.w, card.h + 4)})
                self.noted += [(held.again(markdown), held, words) for markdown, words in ((COUNT_STOCK_ESTIMATED, ESTIMATE), (STORY_MAP + WRAP, "Wrap Gift"))]

        with it("should put what is added where it covers none of the note's words"):
            expect([again.boxes[words].overlaps(again.boxes[NOTE]) for again, _, words in self.noted]).to(equal([False] * 4))

        with it("should move nothing"):
            expect([set(again.moved_from(held).values()) for again, held, _ in self.noted]).to(equal([{(0, 0)}] * 4))

    with context("with cards and bars an earlier render kept though the map no longer has them, and a sub-epic added left of them"):
        with before.all:
            longer = SMALL_SHOP.replace(SHOP, OLD_STORY + SHOP) + OLD_EPIC
            drawings = [Drawn(format, format().render(MarkdownStoryMap().parse(longer))) for format in (DrawIOStoryMap, WhiteboardStoryMap)]
            exchanged = SMALL_SHOP.replace("## (E) Return Books\n", EXCHANGE + "## (E) Return Books\n")
            self.kept = [(held.again(exchanged), held) for held in (drawn.again(SMALL_SHOP) for drawn in drawings)]

        with it("should move them right with the cards and bars of the map beside them"):
            amounts = [again.moved_from(held) for again, held in self.kept]
            expect([{moved[words] for words in (*OLD, "Return Books", "Refund Book", "Run Shop", "Count Books")} for moved in amounts]).to(equal([{moved["Run Shop"]} for moved in amounts]))
            expect([moved["Run Shop"][0] > 0 for moved in amounts]).to(equal([True] * 2))

        with it("should draw no card over one of them"):
            covered = [(words, old) for again, _ in self.kept for words, box in again.cards.items() for old in ("Lend Book", "Weigh Parcel") if words != old and words not in OLD and box.overlaps(again.boxes[old])]
            expect(covered).to(be_empty)

    with context("with a sub-epic added left of what a person drew on a drawing of their own"):
        with before.all:
            self.laid = [Drawn(format, format().render(MarkdownStoryMap().parse(SMALL_SHOP))) for format in (DrawIOStoryMap, WhiteboardStoryMap)]

        with it("should move a story card the person copied by hand, in draw.io, with everything beside it"):
            drawing = DrawioFile.from_text(self.laid[0].text)
            count = next(cell for cell in drawing.whole.cells if cell.label.strip() == "Count Books")
            drawing.pages[0].add(COPY_ID, COPY, count.style.text, Box(395, 500, count.box.w, count.box.h))
            held = Drawn(DrawIOStoryMap, drawing.save()).again(SMALL_SHOP)
            moved = held.again(EXCHANGED).moved_from(held)
            expect((moved[COPY], moved["Run Shop"][0] > 0)).to(equal((moved["Run Shop"], True)))

        with it("should move the bends and the loose ends of an arrow in draw.io, right of the bar, with everything beside them, and none left of it"):
            drawing, boxes = DrawioFile.from_text(self.laid[0].text), self.laid[0].boxes
            ids = {cell.label.strip(): cell.id for cell in drawing.whole.cells}
            shop = boxes["Run Shop"].x
            drawing.pages[0].element.append(_arrow("joined", {"bends": [(shop + 20, 450), (shop + 80, 450)]}, source=ids["Count Books"], target=ids["Order Books"]))
            drawing.pages[0].element.append(_arrow("loose", {"sourcePoint": (30, 600), "targetPoint": (shop + 80, 520), "bends": [(40, 560), (shop + 10, 560)]}))
            held = Drawn(DrawIOStoryMap, drawing.save()).again(SMALL_SHOP)
            again = held.again(EXCHANGED)
            by = again.moved_from(held)["Run Shop"][0]
            moved = [[now[0] - was[0] for now, was in zip(_points_of(again.text, arrow), _points_of(held.text, arrow))] for arrow in ("joined", "loose")]
            expect((by > 0, moved)).to(equal((True, [[by, by], [0, by, 0, by]])))

    with context("with a note a person drew round the last card, its words in its middle, and a story added after that card"):
        with before.all:
            laid = [Drawn(format, format().render(MarkdownStoryMap().parse(SMALL_SHOP))) for format in (DrawIOStoryMap, WhiteboardStoryMap)]
            self.round_last = []
            for drawn, (width, height) in zip(laid, ((220, 80), (600, 190))):
                card = drawn.boxes["Order Books"]
                held = drawn.with_cards_moved({}, {NOTE: Box(card.x - 10, card.y - (height - card.h) / 2, width, height)})
                self.round_last.append(held.again(SMALL_SHOP + WRAP))

        with it("should put the card off the line of the note's words"):
            words = [(again.boxes[NOTE], again.boxes["Wrap Gift"]) for again in self.round_last]
            expect([card.overlaps(Box(note.x, note.y + note.h / 2 - 8, note.w, 16)) for note, card in words]).to(equal([False] * 2))
