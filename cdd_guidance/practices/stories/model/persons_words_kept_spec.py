"""A person's own words on the story map and the thin slice kept by the edits beside them: an epic's estimate told from
the bullets of the person's own, and each bullet an increment writes of the stories it delivers and retires, left as it
is written (card 9b99bbcde8f2)."""

from expects import contain, equal, expect, have_key
from mamba import after, before, context, description, it

from cdd_guidance.practices.stories.model.fixtures.edited_bookshop import EPIC, FILES, MAP, OTHER_STORY, PAYING, STORY, Shop
from cdd_guidance.practices.stories.model.opened_story_map import StoryMapEditRefused
from space.session.spec_support.spec_folders import SPEC_FOLDERS

SLICE = ".context/thin-slice.md"
CHECK_OUT, RETURNS, SUB_EPIC = f"{EPIC}/check-out", f"{EPIC}/return-books", f"{EPIC}/fill-cart"
EMPTYING = f"{SUB_EPIC}/empty-cart"
PAID = "### (S) Customer --> Pay For Cart\n"
NOTED = {
    "a section after the map": (FILES[MAP].rstrip() + "\n\n## Questions\n\n* approx 5 people asked\n* Who takes returns?\n", RETURNS),
    "a story": (FILES[MAP].replace(PAID, f"{PAID}\n* only Visa for now\n* no refunds\n"), CHECK_OUT),
    "a section of the epic's own": (FILES[MAP].replace("## (E) Check Out\n", "## (E) Check Out\n\n### What we know\n\n* from readers\n"), CHECK_OUT),
    "the epic's own heading": (FILES[MAP].replace("## (E) Check Out\n", "## (E) Check Out\n\nMoney comes:\n\n* from readers\n* from 2 schools\n"), CHECK_OUT),
}
WORDED = """# Thin slicing

## Increments

### Increment 1: Walking Skeleton

**Stories in this increment:**

- *Add Book To Cart* - without gift wrap
- *Pay By Cheque* - Ann's idea, on no map
- *Pay For Cart*
  - only Visa for now
- *Change Quantity* (by one)

### Increment 2: Quantities

**Stories in this increment:**

- *Empty Cart* - asks first

**Stories this increment retires:**

- *Add Book To Cart* (once the new cart works)
- *Pay For Cart* (once cards work)

**Why this first:** the Owner asked.

- *Change Quantity* may be slow

### Increment 3: Later

**Stories in this increment:**

## Parked

- *Empty Cart* by voice
"""
SKELETON, SECOND, LATER = "increments/walking-skeleton", "increments/quantities", "increments/later"


# Two increments that deliver the same stories, a simple version first and a fuller one later.
SIMPLE_FIRST = WORDED.replace("- *Empty Cart* - asks first\n", "- *Empty Cart* - asks first\n- *Add Book To Cart* - with gift wrap, ask Ann\n").replace("**Stories in this increment:**\n\n## Parked", "**Stories in this increment:**\n\n- *Pay For Cart* - by phone\n- *Empty Cart* - by voice\n\n## Parked")
# Pay For Cart listed on a line of its own after a blank one, as each story of Walking Skeleton is.
LOOSE = WORDED.replace("wrap\n- ", "wrap\n\n- ").replace("map\n- ", "map\n\n- ").replace("now\n- ", "now\n\n- ")
# A map whose sub-epics each write their estimate after their last story, as the template and the render do.
ESTIMATED = FILES[MAP].replace("### (S) Customer --> Empty Cart\n", "### (S) Customer --> Empty Cart\n\n* approx 4-5 more stories (gift wrap)\n").replace(PAID, f"{PAID}\n* approx 2 more stories\n")


def _at(path: str) -> dict:
    return {"file": MAP, "read_path": path}


class Edited:
    """A Bookshop over a fresh graph after edits, each a tool and its arguments."""

    def __init__(self, files: dict, *edits: tuple) -> None:
        self.before = {**FILES, **files}
        self.shop = Shop(self.before)
        self.answers = [self.shop.answer(tool, **_at(path), **arguments) for tool, path, arguments in edits]

    def said(self, file: str) -> str:
        return self.shop.text(file)

    @property
    def slice(self) -> str:
        return self.said(SLICE)


def _estimates(shop: Shop) -> list:
    return [line.partition(" line ")[0] for line in shop.said_by_the_graph() if "'estimate'" in line and not line.startswith(f"Epic {EPIC} ")]


with description("an epic whose map holds bullets of the person's own") as self:
    with before.all:
        self.made = SPEC_FOLDERS.since()
        self.read = {under: _estimates(Shop({**FILES, MAP: text})) for under, (text, _) in NOTED.items()}
        self.edited = {under: Edited({MAP: text}, ("epic.edit_field", path, {"field": "estimate", "text": "3 sprints"})) for under, (text, path) in NOTED.items()}
        self.given = {under: edited.said(MAP) for under, edited in self.edited.items()}
        self.held = {under: _estimates(edited.shop) for under, edited in self.edited.items()}
        for under, (_, path) in NOTED.items():
            self.edited[under].shop.answer("epic.edit_field", **_at(path), field="estimate", text="")
        self.emptied = {under: edited.said(MAP) for under, edited in self.edited.items()}

    with after.all:
        self.made.remove()

    with it("should read none of them as an estimate, in a section, under a story or under its own heading"):
        expect(self.read).to(equal({under: [] for under in NOTED}))

    with it("should be given its estimate on a line of its own, opening with approx, every line of the person's kept"):
        for under, (text, _) in NOTED.items():
            expect(self.given[under].replace("* approx 3 sprints\n", "").split()).to(equal(text.split()))
            expect(self.held[under]).to(equal([f"SubEpic {NOTED[under][1]}"]))

    with it("should lose its estimate alone when that is emptied"):
        for under, (text, _) in NOTED.items():
            expect(self.emptied[under].split()).to(equal(text.split()))

with description("an epic whose estimate is written after its last story") as self:
    with before.all:
        self.made = SPEC_FOLDERS.since()

    with after.all:
        self.made.remove()

    with context("that story removed"):
        with before.all:
            self.edited = Edited({MAP: ESTIMATED}, ("story.remove", EMPTYING, {}))
            self.held = _estimates(self.edited.shop)

        with it("should keep it after the story that is last now"):
            expect(self.edited.said(MAP)).to(contain("### (S) Customer --> Change Quantity\n\n* approx 4-5 more stories (gift wrap)\n\n## (E) Check Out"))
            expect(self.held).to(equal([f"SubEpic {CHECK_OUT}", f"SubEpic {SUB_EPIC}"]))

    with context("that story moved before one of another epic"):
        with before.all:
            self.edited = Edited({MAP: ESTIMATED}, ("story.move_before", EMPTYING, {"other": _at(PAYING)}))

        with it("should keep it, the other epic with its own alone"):
            expect(self.edited.said(MAP)).to(contain("### (S) Customer --> Change Quantity\n\n* approx 4-5 more stories (gift wrap)\n\n## (E) Check Out\n\n### (S) Customer --> Empty Cart\n### (S) Customer --> Pay For Cart\n\n* approx 2 more stories\n"))

    with context("that story moved under another epic that has one after its stories, with text of its own after the estimate"):
        with before.all:
            self.edited = Edited({MAP: ESTIMATED.replace("(gift wrap)\n", "(gift wrap)\nAsk first.\n")}, ("story.move_under", EMPTYING, {"parent": _at(CHECK_OUT)}), ("epic.new_story", CHECK_OUT, {"name": "Pay Cash", "actor": "Customer"}), ("story.edit_description", f"{CHECK_OUT}/pay-cash", {"description": "Coins too."}))
            self.said_now, self.read_again = self.edited.shop.said_by_the_graph(), Shop.read_again_from(self.edited.shop).said_by_the_graph()

        with it("should keep it, the story and each one added after put before the other epic's"):
            said = self.edited.said(MAP)
            expect(said).to(contain("### (S) Customer --> Change Quantity\n\n* approx 4-5 more stories (gift wrap)\n\n## (E) Check Out"))
            expect(said.partition("## (E) Check Out")[2].split("## (E) Return Books")[0].split("\n\n")).to(equal(["", "### (S) Customer --> Pay For Cart\n### (S) Customer --> Empty Cart\nAsk first.", "### (S) Customer --> Pay Cash", "Coins too.", "* approx 2 more stories", ""]))

        with it("should be on the graph as a fresh read of the files gives it"):
            expect(self.said_now).to(equal(self.read_again))

    with context("given another, where a bullet of the person's own may be that line"):
        with before.all:
            self.edited = Edited({MAP: ESTIMATED.replace("2 more stories", "2% fee, ask the bank")}, ("epic.edit_field", CHECK_OUT, {"field": "estimate", "text": "3 stories"}), ("epic.edit_field", SUB_EPIC, {"field": "estimate", "text": "1 more story"}))

        with it("should say the line it took the place of, and nothing of one that counts stories"):
            number = self.edited.before[MAP].splitlines().index("* approx 2% fee, ask the bank") + 1
            expect([answer.get("text_taken", "") for answer in self.edited.answers]).to(equal([f".context/story-map.md: line {number}, `* approx 2% fee, ask the bank`", ""]))

with description("an increment whose stories a person wrote words beside") as self:
    with before.all:
        self.made = SPEC_FOLDERS.since()

    with after.all:
        self.made.remove()

    with context("that retires another story"):
        with before.all:
            self.edited = Edited({SLICE: WORDED}, ("increment.link", SECOND, {"relation": "retires", "target": OTHER_STORY}))

        with it("should keep each other bullet as written, the new one after them"):
            expect(self.edited.slice).to(equal(WORDED.replace("(once cards work)\n", "(once cards work)\n- *Change Quantity*\n")))

    with context("that retires a story no more"):
        with before.all:
            self.edited = Edited({SLICE: WORDED}, ("increment.unlink", SECOND, {"relation": "retires", "target": STORY}))

        with it("should keep each other bullet, and those under the label after them"):
            expect(self.edited.slice).to(equal(WORDED.replace("- *Add Book To Cart* (once the new cart works)\n", "")))

        with it("should say the words that went with it, under their line"):
            expect(self.edited.answers[0]["text_taken"]).to(equal(".context/thin-slice.md: line 23, `- *Add Book To Cart* (once the new cart works)`"))

    with context("whose stories are put in another order"):
        with before.all:
            self.edited = Edited({SLICE: WORDED}, ("increment.move_story", SKELETON, {"story": _at(PAYING), "before": STORY}))

        with it("should move the bullet with what is said under it, and leave one naming no story of the map where it stood"):
            expect(self.edited.slice).to(contain("- *Pay For Cart*\n  - only Visa for now\n- *Pay By Cheque* - Ann's idea, on no map\n- *Add Book To Cart* - without gift wrap\n- *Change Quantity* (by one)\n"))
            expect(self.edited.answers[0]).not_to(have_key("text_taken"))

    with context("that lists stories another increment lists too"):
        with before.all:
            self.ordered = Edited({SLICE: SIMPLE_FIRST}, ("increment.move_story", SKELETON, {"story": _at(PAYING), "before": STORY}))
            self.delivered = {line.partition(" line ")[0]: line.count(f"'{STORY}'") for line in self.ordered.shop.said_by_the_graph() if line.startswith("Increment ")}
            self.changed = Edited({SLICE: SIMPLE_FIRST}, ("increment.change_story", SKELETON, {"story": _at(OTHER_STORY), "other": _at(EMPTYING)}))

        with it("should leave the other's bullets as they are when its own are put in another order"):
            expect(self.ordered.slice.partition("### Increment 2")[2]).to(equal(SIMPLE_FIRST.partition("### Increment 2")[2]))
            expect([self.delivered[f"Increment {SKELETON}"], self.delivered[f"Increment {SECOND}"]]).to(equal([1, 2]))

        with it("should take the bullet of the one story it is given alone, and say each other bullet of it, and the one it took the place of"):
            expect(self.changed.slice).to(contain("  - only Visa for now\n- *Empty Cart* - asks first\n\n### Increment 2", "**Stories in this increment:**\n\n- *Add Book To Cart* - with gift wrap, ask Ann\n", "**Stories in this increment:**\n\n- *Pay For Cart* - by phone\n\n## Parked"))
            expect(self.changed.answers[0]["text_taken"]).to(contain("`- *Change Quantity* (by one)`", "`- *Empty Cart* - by voice`"))

    with context("whose stories have a blank line between them"):
        with before.all:
            self.edited = Edited({SLICE: LOOSE}, ("story.rename", PAYING, {"name": "Pay By Card"}), ("increment.remove_story", SKELETON, {"story": _at(STORY)}), ("increment.add_story", SKELETON, {"story": _at(EMPTYING)}))

        with it("should be read and written as one list"):
            expect(self.edited.slice).to(contain("**Stories in this increment:**\n\n- *Pay By Cheque* - Ann's idea, on no map\n\n- *Pay By Card*\n  - only Visa for now\n\n- *Change Quantity* (by one)\n\n- *Empty Cart* - asks first\n\n### Increment 2"))

    with context("that does not deliver a story, its bullet naming it with words and no emphasis"):
        with before.all:
            self.shop = Shop({**FILES, SLICE: WORDED.replace("- *Change Quantity* (by one)", "- Change Quantity (by one)")})
            try:
                self.shop.call("increment.remove_story", **_at(SKELETON), story=_at(OTHER_STORY))
                self.refused = ""
            except StoryMapEditRefused as refused:
                self.refused = str(refused)

        with it("should refuse to remove it, saying how a bullet names a story"):
            expect(self.refused).to(contain("it does not deliver Change Quantity", "`- *Change Quantity* (a note)`"))

    with context("that is given a story another delivers"):
        with before.all:
            self.edited = Edited({SLICE: WORDED}, ("increment.add_story", LATER, {"story": _at(PAYING)}))

        with it("should take its bullet with the words beside it, apart from the section after"):
            expect(self.edited.slice).to(equal(WORDED.replace("- *Pay For Cart*\n  - only Visa for now\n", "").replace("## Parked", "- *Pay For Cart*\n  - only Visa for now\n\n## Parked")))

with description("a story an increment retires") as self:
    with before.all:
        self.made = SPEC_FOLDERS.since()

    with after.all:
        self.made.remove()

    with context("given another name"):
        with before.all:
            self.edited = Edited({SLICE: WORDED}, ("story.rename", PAYING, {"name": "Pay By Card"}))

        with it("should be called by it on each bullet of the thin slice, the words beside it kept"):
            expect(self.edited.slice).to(equal(WORDED.replace("*Pay For Cart*", "*Pay By Card*")))

    with context("removed from its map"):
        with before.all:
            self.edited = Edited({SLICE: WORDED}, ("story.remove", PAYING, {}), ("increment.link", SECOND, {"relation": "retires", "target": OTHER_STORY}), ("increment.unlink", SECOND, {"relation": "retires", "target": STORY}))

        with it("should take its bullets with it, and say so"):
            expect(self.edited.answers[0]["text_taken"]).to(equal(".context/thin-slice.md: line 11, `- *Pay For Cart*`; line 12, `- only Visa for now`; line 24, `- *Pay For Cart* (once cards work)`"))

        with it("should leave what the increment retires to be changed on the same graph"):
            expect(self.edited.slice).to(contain("retires:**\n\n- *Change Quantity*\n\n**Why this first:**"))

    with context("that was the only one, removed"):
        with before.all:
            self.edited = Edited({SLICE: WORDED.replace("- *Add Book To Cart* (once the new cart works)\n", "")}, ("story.remove", PAYING, {}))

        with it("should take the label above it too"):
            expect(self.edited.slice).to(contain("- *Empty Cart* - asks first\n\n**Why this first:** the Owner asked."))
