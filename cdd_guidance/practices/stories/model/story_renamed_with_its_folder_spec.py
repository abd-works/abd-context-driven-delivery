"""story.rename and epic.rename of a story, a sub-epic and an epic that have a folder of their own under story_tests: the
folder goes to the one the new path names, since the folder alone gives each file in it its path."""

from expects import be_empty, contain, equal, expect
from mamba import after, before, context, description, it

from cdd_guidance.practices.stories.model.fixtures.edited_bookshop import EPIC, FILES, FOLDER, MAP, ONE_BOOK, OPENED, PYTHON, SCENARIOS, SLICE, STORY, Shop
from space.session.spec_support.spec_folders import SPEC_FOLDERS

OWN = f"{FOLDER}/add-book-to-cart"
OWN_SCENARIOS = f"{OWN}/add_book_to_cart_story.test.md"
MOVED = f"{FOLDER}/put-book-in"
MOVED_STORY = STORY.replace("add-book-to-cart", "put-book-in")
ENDINGS = ("js", "md", "py", "ts")
MOVED_FILES = [f"{MOVED}/add_book_to_cart_story.test.{ending}" for ending in ENDINGS]


def _story_alone() -> dict:
    """The Bookshop's files, the story's scenarios in a file of its own folder."""
    text = FILES[SCENARIOS]
    start, end = text.index("## Story: Add Book To Cart"), text.index("## Story: Change Quantity")
    own = text[start:end].replace("\n##", "\n#").replace("## Story", "# Story", 1).replace("../../../.context", "../../../../.context")
    return {**FILES, SCENARIOS: text[:start] + text[end:], OWN_SCENARIOS: own}


ALONE = _story_alone()


LINKED = {**ALONE, MAP: ALONE[MAP].replace("Customer --> Add Book To Cart", f"Customer --> [Add Book To Cart](../{OWN_SCENARIOS})")}


UNMAPPED = {
    **FILES,
    PYTHON: FILES[PYTHON].replace("Epic: Sell Books", "Epic: Sell Printed Books"),
    SCENARIOS: FILES[SCENARIOS]
    + """
## Story: Gift Wrap A Book

#### Scenario: Wrap one book

*Given* the Customer has Tiny Tales in the Cart
*When* the Customer asks for gift wrap
*Then* the Cart total is 7
""",
}
"""The shop, its sub-epic's scenarios file holding a story no story map holds beside one with story tests of its own,
the one in Python naming the epic as it was called before an earlier rename."""


class EpicRenamed:
    """The shop of files whose epic at path is renamed to name; then a scenario of the story under it, first by the server that
    renamed it, then by one that has just read the files."""

    def __init__(self, path: str, name: str, files: dict = LINKED) -> None:
        self.shop = Shop(files)
        self.shop.answer("epic.rename", file=MAP, read_path=path, name=name)
        folder, now = f"story_tests/{path}/", f"story_tests/{path.rpartition('/')[0]}/{name.lower().replace(' ', '-')}/".replace("//", "/")
        self.left = [file for file in self.shop.files if file.startswith(folder)]
        self.lacking = [file for file in files if file.startswith(folder) and not self.shop.text(file.replace(folder, now))]
        self.scenarios = (OWN_SCENARIOS if OWN_SCENARIOS in files else SCENARIOS).replace(folder, now)
        self.map = self.shop.text(MAP)
        old = path.rpartition("/")[2].replace("-", " ").title()
        self.unnamed = [file for file in self.shop.files if any(line.endswith(f"pic: {old}") for line in self.shop.text(file).splitlines())]
        again = Shop.read_again_from(self.shop)
        self.held, self.read = self.shop.said_by_the_graph(), again.said_by_the_graph()
        story = STORY.replace(folder.removeprefix("story_tests/"), now.removeprefix("story_tests/"))
        for shop, name in ((self.shop, "Add a lone book"), (again, "Add a lone book")):
            shop.answer("scenario.rename", file=self.scenarios, read_path=f"{story}/add-one-book", name=name)
        self.edited = [shop.text(self.scenarios).count("Add a lone book") for shop in (self.shop, again)]
        self.shop.answer("story.new_scenario", file=MAP, read_path=story, name="Add a second book")
        self.added = [file for file in self.shop.files if file.endswith(".md") and "Add a second book" in self.shop.text(file)]


class Renamed:
    """A shop of files whose story is renamed in file; then one of its scenarios, by a server that has just read the files."""

    def __init__(self, files: dict, file: str, scenarios: str) -> None:
        self.shop = Shop(files)
        self.shop.answer("story.rename", file=file, read_path=STORY, name="Put Book In")
        self.map = self.shop.text(MAP)
        self.files = _files_of(self.shop)
        self.said = {each: self.shop.text(each).count("Put Book In") for each in self.files}
        self.increments = self.shop.text(SLICE)
        again = Shop.read_again_from(self.shop)
        self.held, self.read = self.shop.said_by_the_graph(), again.said_by_the_graph()
        again.answer("scenario.rename", file=scenarios, read_path=f"{MOVED_STORY}/add-one-book", name="Add a lone book")
        self.edited = {each: again.text(each).count("Add a lone book") for each in (*MOVED_FILES, scenarios) if again.text(each)}


def _files_of(shop: Shop) -> list[str]:
    return [file for file in shop.files if file.startswith((OWN, MOVED))]


def _failure(edit) -> str:
    try:
        edit()
    except Exception as refused:
        return str(refused)
    return ""


def _followed(renamed: Renamed, files: list[str]) -> None:
    expect(renamed.files).to(equal(files))
    expect([file for file, count in renamed.said.items() if not count]).to(be_empty)
    expect(renamed.increments).to(contain("- *Put Book In*"))
    expect(renamed.held).to(equal(renamed.read))
    expect([file for file, count in renamed.edited.items() if not count]).to(be_empty)


with description("a story renamed that has a folder of its own") as self:
    with before.all:
        self.made = SPEC_FOLDERS.since()

    with after.all:
        self.made.remove()

    with context("by its story map"):
        with before.all:
            self.renamed = Renamed(LINKED, MAP, MOVED_FILES[1])

        with it("should move the folder's files, each saying the new name, so a scenario in them is found and renamed after"):
            _followed(self.renamed, MOVED_FILES)

        with it("should lead the map's link to the moved scenarios file"):
            expect(self.renamed.map).to(contain(f"](../{MOVED_FILES[1]})"))

    with context("by its own scenarios file, which moves too"):
        with before.all:
            self.renamed = Renamed(LINKED, OWN_SCENARIOS, MOVED_FILES[1])

        with it("should move the folder's files, each saying the new name, so a scenario in them is found and renamed after"):
            _followed(self.renamed, MOVED_FILES)

        with it("should lead the map's link to the moved scenarios file"):
            expect(self.renamed.map).to(contain(f"](../{MOVED_FILES[1]})"))

    # Seen probing card 7cb1cce2f532: story.new_scenario naming the moved scenarios file answered StoryNodeNotFound naming
    # the old story path (card 967f33d57d1f).
    with context("then given a scenario by the scenarios file it moved, by the server that renamed it"):
        with before.all:
            self.shop = Shop(LINKED)
            self.shop.answer("story.rename", file=MAP, read_path=STORY, name="Put Book In")
            self.refused = _failure(lambda: self.shop.answer("story.new_scenario", file=MOVED_FILES[1], read_path=MOVED_STORY, name="Add a second book"))

        with it("should write the scenario in the moved scenarios file"):
            expect([self.refused, self.shop.text(MOVED_FILES[1]).count("### Scenario: Add a second book\n")]).to(equal(["", 1]))

    with context("by the scenarios file it shares with its sub-epic's other stories"):
        with before.all:
            self.renamed = Renamed(FILES, SCENARIOS, SCENARIOS)

        with it("should move its story tests and leave the shared file where it is"):
            _followed(self.renamed, [file for file in MOVED_FILES if not file.endswith(".md")])
            expect(self.renamed.shop.text(SCENARIOS)).to(contain("## Story: Put Book In"))

    with context("in one batch, between edits of its scenarios"):
        with before.all:
            self.shop = Shop(ALONE)
            self.shop.batch(
                ("step.rename", f"{ONE_BOOK}/step-3", {"name": "the Cart holds it", "file": OWN_SCENARIOS}),
                ("story.rename", STORY, {"name": "Put Book In"}),
                ("scenario.rename", f"{MOVED_STORY}/open-the-cart", {"name": "Look inside", "file": MOVED_FILES[1]}),
            )
            self.lacking = [(file, words) for file in MOVED_FILES for words in ("the Cart holds it", "Put Book In", "Look inside") if words not in self.shop.text(file)]

        with it("should leave each edit in the files it moved"):
            expect(_files_of(self.shop)).to(equal(MOVED_FILES))
            expect(self.lacking).to(be_empty)

    with context("whose scenarios file was changed outside the session"):
        with before.all:
            self.shop = Shop(ALONE)
            self.shop.answer("scenario.rename", file=OWN_SCENARIOS, read_path=OPENED, name="Look inside")
            path = self.shop.root / OWN_SCENARIOS
            path.write_text(self.shop.text(OWN_SCENARIOS).replace("the Cart total is 5", "the Cart total is five"), encoding="utf-8")
            rename = lambda: self.shop.answer("story.rename", file=MAP, read_path=STORY, name="Put Book In")  # noqa: E731 - made twice
            self.refused, self.kept = _failure(rename), {file: self.shop.text(file) for file in (MAP, OWN_SCENARIOS)}
            self.shop.call("graph.refresh", paths=[OWN_SCENARIOS])
            self.failed_again, self.files = _failure(rename), _files_of(self.shop)
            self.moved = self.shop.text(MOVED_FILES[1])

        with it("should be refused with nothing written, naming the file"):
            expect(self.refused).to(contain(f"{OWN_SCENARIOS} changed outside this session"))
            expect(self.kept[MAP]).to(contain("Add Book To Cart"))
            expect(self.kept[OWN_SCENARIOS]).to(contain("# Story: Add Book To Cart"))

        with it("should take the folder and the person's words with it, once the graph has read them"):
            expect(self.failed_again).to(equal(""))
            expect(self.files).to(equal(MOVED_FILES))
            expect(self.moved).to(contain("the Cart total is five"))
            expect(self.moved).to(contain("# Story: Put Book In"))

    with context("to the name of a folder that is there already"):
        with before.all:
            self.shop = Shop({**ALONE, f"{MOVED}/notes.md": "Kept.\n"})
            self.refused = [
                _failure(lambda: self.shop.answer("story.rename", file=MAP, read_path=STORY, name="Put Book In")),
                _failure(lambda: self.shop.answer("epic.rename", file=MAP, read_path=f"{EPIC}/fill-cart", name="Check Out")),
            ]

        with it("should be refused with nothing written, naming the folder"):
            expect(self.refused[0]).to(contain(f"the folder {MOVED} is there already"))
            expect(self.refused[1]).to(contain(f"its parent already holds {EPIC}/check-out"))
            expect([self.shop.text(file) for file in ALONE]).to(equal(list(ALONE.values())))


def _epic_followed(renamed: EpicRenamed) -> None:
    expect((renamed.left, renamed.lacking, renamed.unnamed)).to(equal(([], [], [])))
    expect(renamed.held).to(equal(renamed.read))
    expect(renamed.edited).to(equal([1, 1]))


with description("an epic renamed whose stories have files under story_tests") as self:
    with before.all:
        self.made = SPEC_FOLDERS.since()

    with after.all:
        self.made.remove()

    with context("that is a sub-epic"):
        with before.all:
            self.renamed = EpicRenamed(f"{EPIC}/fill-cart", "Load Cart")

        with it("should move its folder, so each scenario under it is found and renamed after"):
            _epic_followed(self.renamed)

        with it("should put a scenario added to its story in the scenarios file that moved"):
            expect(self.renamed.added).to(equal([self.renamed.scenarios]))

        with it("should lead the map's link to the moved scenarios file"):
            expect(self.renamed.map).to(contain(f"](../{self.renamed.scenarios})"))

    with context("that is a top epic"):
        with before.all:
            self.renamed = EpicRenamed(EPIC, "Trade Books")

        with it("should move its folder, so each scenario under it is found and renamed after"):
            _epic_followed(self.renamed)

        with it("should put a scenario added to its story in the scenarios file that moved"):
            expect(self.renamed.added).to(equal([self.renamed.scenarios]))

        with it("should lead the map's link to the moved scenarios file"):
            expect(self.renamed.map).to(contain(f"](../{self.renamed.scenarios})"))

    with context("that is a top epic whose scenarios file holds a story no map holds"):
        with before.all:
            self.renamed = EpicRenamed(EPIC, "Trade Books", UNMAPPED)
            self.back = _failure(lambda: self.renamed.shop.answer("epic.rename", file=MAP, read_path="trade-books", name="Sell Books"))

        with it("should hold the epic by its new name alone, as a read of the files does"):
            _epic_followed(self.renamed)

        with it("should take its old name back"):
            expect(self.back).to(equal(""))


def _held_and_read_once_moved(tool: str, path: str, parent: str) -> tuple[list[str], list[str]]:
    """What the graph of the shop says once the epic or story at path is moved under parent, and what a read of the files
    then says."""
    shop = Shop(UNMAPPED)
    shop.answer(tool, file=MAP, read_path=path, parent={"file": MAP, "read_path": parent})
    return shop.said_by_the_graph(), Shop.read_again_from(shop).said_by_the_graph()


with description("an epic or a story moved whose story tests no tool has opened yet") as self:
    with before.all:
        self.made = SPEC_FOLDERS.since()
        self.epic = _held_and_read_once_moved("epic.move_under", f"{EPIC}/fill-cart", f"{EPIC}/check-out")
        self.story = _held_and_read_once_moved("story.move_under", STORY, f"{EPIC}/check-out")

    with after.all:
        self.made.remove()

    with it("should be held at its new path alone, an epic with each story under it"):
        expect(self.epic[0]).to(equal(self.epic[1]))

    with it("should be held at its new path alone, a story with its own folder"):
        expect(self.story[0]).to(equal(self.story[1]))
