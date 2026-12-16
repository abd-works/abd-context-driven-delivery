"""A class whose card writes its members with no `------` above them, so a read of the card takes it as listing none. An
edit of a member named by the code left the card's line as it was and said nothing, and a member added wrote sections
above those lines; now the answer names the line, and an edit named by the card is refused with it (card
e8ba6f4fecb3)."""

from expects import be_empty, equal, expect
from mamba import after, before, context, description, it

from cdd_guidance.practices.clean_engineering.model.edited_project_spec_support import EditedProject, projects_closed

_CARD = "work/.context/work-model.md"
_CODE = "work/cart.py"
_FILES = {
    _CARD: "# work\n\n## Cart\n\nHolds books.\n\n+ items: int\n+ add(book: str): int\n",
    _CODE: "class Cart:\n    items: int\n\n    def add(self, book: str) -> int:\n        return 1\n",
}
# A card that writes its constructor where a card writes it, above the line of dashes, and its members under it.
_SHELF_CARD = "work/.context/shelf-model.md"
_SHELF = "# work\n\n## Shelf\n\nHolds books.\n\n+ Shelf(size: int)\n------\n+ << association >> size: int\n----\n+ render(): str\n"
# Cards as the board's were written (card 171c6d1d8bae): BoardFile's private `- _file` with a note under it, which the
# card reader reads as no member, and Board's `unsaved` property written among its operations, with calls under it.
_BOARD_CARD = "work/.context/board-model.md"
_BOARD = (
    "# work\n\n## Board\n\n+ Board(sessions: str)\n------\n+ project: str\n----\n+ show(): Board\n"
    "+ set_sends_fixes_directly(sends: bool): Board\n\t-> BoardFile.set_sends_fixes_directly\n"
    "+ unsaved: SaveFailure\n\t// the latest save git refused\n\t-> Sessions.saves\n+ column(name: str): str\n\n"
    "## BoardFile\n\nThe board's file.\n\n+ BoardFile(board: Board)\n------\n+ sends_fixes_directly: bool\n"
    "- _file: Path\n\t// the file, in the folder of the board's sessions\n----\n+ wip_limit(stage: str): int\n"
)
_ADD, _ITEMS = f"{_CARD} line 8: + add(book: str): int", f"{_CARD} line 7: + items: int"
_EDITS = {
    "rename_member": ({"member": "work/cart/add", "name": "put"}, _ADD),
    "edit_member": ({"member": "work/cart/add", "declaration": "add(book: str, at: int): int"}, _ADD),
    "remove_member": ({"member": "work/cart/add"}, _ADD),
    "new_member": ({"declaration": "more(book: str): int"}, _ITEMS),
}


with description("a class whose card writes its members under no line of dashes"):
    with after.all:
        projects_closed()

    with context("that has a member edited, named by its code"):
        with before.all:
            self.left, self.cards, self.differences = {}, set(), {}
            for tool, (arguments, _line) in _EDITS.items():
                project = EditedProject(_FILES)
                self.left[tool] = project.call(f"ooad-class.{tool}", file=_CODE, read_path="work/cart", **arguments)["cards_left_alone"]
                self.cards.add(project.texts[_CARD])
                self.differences[tool] = project.differences

        with it("should name the card's line of the member, or the first one for a member added"):
            expect(self.left).to(equal({tool: [line] for tool, (_arguments, line) in _EDITS.items()}))

        with it("should leave the card as it was"):
            expect(self.cards).to(equal({_FILES[_CARD]}))

        with it("should be held as a fresh read holds it"):
            expect(set().union(*self.differences.values())).to(be_empty)

    with context("that has a member edited, named by its card"):
        with before.all:
            self.project = EditedProject(_FILES)
            self.refusals = {tool: self.project.refusal(f"ooad-class.{tool}", file=_CARD, read_path="work/cart", **arguments) for tool, (arguments, _line) in _EDITS.items()}

        with it("should refuse each edit, with the line and what to write above it"):
            expect(self.refusals).to(equal({tool: f"CardListsNoMembers: The card of Cart lists no members: {line} has no `------` above it; write a `------` line above the card's members, then make the edit again" for tool, (_arguments, line) in _EDITS.items()}))

        with it("should leave the card and the code as they were"):
            expect(self.project.texts).to(equal(_FILES))


with description("a class whose card writes only its constructor above its line of dashes"):
    with after.all:
        projects_closed()

    with context("that has a parameter added to its constructor, named by its card"):
        with before.all:
            self.project = EditedProject({_SHELF_CARD: _SHELF})
            self.project.call("ooad-class.new_parameter", file=_SHELF_CARD, read_path="shelf", member="shelf/shelf", declaration="at: int")

        with it("should write the parameter on the constructor's line, every other line as it was"):
            expect(self.project.texts[_SHELF_CARD]).to(equal(_SHELF.replace("+ Shelf(size: int)", "+ Shelf(size: int, at: int)")))


with description("a class whose card writes a member line its card reader reads as no member"):
    with after.all:
        projects_closed()

    with context("that has the property above a private property and its note taken off"):
        with before.all:
            self.project = EditedProject({_BOARD_CARD: _BOARD}, formats=("markdown",))
            self.project.call("ooad-class.remove_member", file=_BOARD_CARD, read_path="board-file", member="board-file/sends-fixes-directly")

        with it("should take off the property's line alone, the private property and its note left as they were"):
            expect(self.project.texts[_BOARD_CARD]).to(equal(_BOARD.replace("+ sends_fixes_directly: bool\n", "")))

    with context("that has the operation above a property written among its operations, with calls under it, taken off"):
        with before.all:
            self.project = EditedProject({_BOARD_CARD: _BOARD}, formats=("markdown",))
            self.project.call("ooad-class.remove_member", file=_BOARD_CARD, read_path="board", member="board/set-sends-fixes-directly")

        with it("should take off the operation's lines alone, the property and its calls left as they were"):
            expect(self.project.texts[_BOARD_CARD]).to(equal(_BOARD.replace("+ set_sends_fixes_directly(sends: bool): Board\n\t-> BoardFile.set_sends_fixes_directly\n", "")))
