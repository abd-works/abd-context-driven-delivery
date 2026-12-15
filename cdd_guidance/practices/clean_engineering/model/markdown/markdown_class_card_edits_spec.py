"""A class card rendered again by the markdown format's adapter for one edit of its class, as a node edit writes it
over the card's own lines: the card read into the one class it writes, the edit made on that class, and the card
rendered before and after it (card 7a20d7f40e7c)."""

from expects import contain, equal, expect, raise_error
from mamba import context, description, it

from cdd_guidance.practices.clean_engineering.model.base_class_model import MemberNotOnClass
from cdd_guidance.practices.clean_engineering.model.markdown.class_card import NoMemberWritten
from cdd_guidance.practices.clean_engineering.model.markdown.markdown_class_model import MarkdownCleanEngineeringModel, MarkdownOoadClass

CARD = [
    "## ChangeLog <<Repository>>",
    "",
    "The session's record of every edit.",
    "",
    "------",
    "+ position: int",
    "----",
    "+ append(change: NodeChange): NodeChange",
]


# NodeLines's card in harness/graph/.context/graph-populate-model.md before 91acb581f: its public operations, a note
# under some, then a private operation with its interaction and the dependency the card ends with.
NODE_LINES_CARD = [
    "## NodeLines",
    "",
    "The lines one node is written on in its file.",
    "",
    "+ NodeLines(node: Node, texts: FileTexts)",
    "------",
    "+ text: list[str]",
    "\t// its lines as the file now holds them",
    "----",
    "+ write_over(lines: list[str]): None",
    "+ take_out(): None",
    "+ put_after(above: NodeLines | None, lines: list[str]): None",
    "\t// just after above's lines, or at the top of the file when none",
    "+ move_before(other: NodeLines): None",
    "\t// its block of lines put just before other's",
    "- _moved(start: int, removed: int, added: int): None",
    "\t// every node the graph read from this file: its source and each place it is written in moved past the change",
    "\t-> texts.write(file, text)",
    "---<<writes the file through>>--> FileTexts",
]

# A card whose members are all private: its properties are written under ``------`` and its operations under ``----``.
PRIVATE_ONLY_CARD = [
    "## Ledger",
    "",
    "Keeps the entries.",
    "",
    "------",
    "+ _entries: list[str]",
    "----",
    "- _sort(): None",
]

# A card of three concepts, the second with no property and the last with one.
_LINES = ["// Lines", "+ lines: list[Line]", "+ add(line: Line): None"]
_PAYING = ["// Paying", "+ pay(amount: int): None", "\t// the amount is never negative"]
_SENDING = ["// Sending", "+ sent: bool", "+ send(): None"]
THREE_CONCEPTS_CARD = ["## Order", "", "What a buyer asks for.", "", "------", "", *_LINES, "", *_PAYING, "", *_SENDING]

# A card that holds only its description, as a class not yet given a member.
BARE_CARD = ["## NodeChange <<Value Object>>", "", "One edit to the model."]


def _edited(operation: str, card_lines: list[str] = CARD, **arguments: object) -> tuple[list[str], list[str]]:
    """The card as the markdown adapter renders it before operation's edit of its class and after it."""
    card = MarkdownOoadClass(card_lines[0].split()[1], 1)
    read = card.span_read(card_lines, MarkdownCleanEngineeringModel)
    before = card.span_render(read)
    card.span_edited(read, operation, arguments)
    return before, card.span_render(read)


def _changed(before: list[str], after: list[str]) -> list[str]:
    return [line for line in after if line not in before]


with description("a class card rendered again for one edit of its class"):
    with description("that renames the class"):
        with it("should write the new name on the card's heading, with its marks"):
            expect(_changed(*_edited("rename", name="ChangeJournal"))).to(equal(["## ChangeJournal <<Repository>>"]))

    with description("that adds a property"):
        with it("should write the property among the card's properties"):
            _before, after = _edited("new_member", declaration="kept: bool")
            expect(after[after.index("------"):after.index("----")]).to(contain("+ kept: bool"))

    with description("that adds an operation"):
        with it("should write the operation among the card's operations"):
            _before, after = _edited("new_member", declaration="undo(): None")
            expect(after[after.index("----"):]).to(contain("+ undo(): None"))

    # Card 1d714c1b67d9: ooad-class.new_member of area_nodes(call: ToolCall | None = None) on Session's card wrote the
    # parameter without its default.
    with context("that adds an operation whose parameter has a default"):
        with it("should write the default on the operation's line"):
            _before, after = _edited("new_member", declaration="area_nodes(call: ToolCall | None = None): dict[str, list[AreaNode]]")
            expect(after).to(contain("+ area_nodes(call: ToolCall | None = None): dict[str, list[AreaNode]]"))

    with context("that declares again an operation whose parameter has a default, leaving the default out"):
        with it("should keep the default on the operation's line"):
            card = [*CARD[:-1], "+ append(change: NodeChange, quiet: bool = False): NodeChange"]
            _before, after = _edited("edit_member", card, member="change-log/append", named_before={"member": "append"}, declaration="append(change: NodeChange, quiet: bool): Receipt")
            expect(after).to(contain("+ append(change: NodeChange, quiet: bool = False): Receipt"))

    # Card 38c6fe1265d7: ooad-class.new_member put taken_back() on NodeLines's card after the private _moved and its
    # interaction line, under another operation's interaction.
    with description("that adds a public operation to a card whose last operation is private, with an interaction under it"):
        with it("should write the operation after the last public operation and the notes under it"):
            _before, after = _edited("new_member", NODE_LINES_CARD, declaration="taken_back(): None")
            expect(after[after.index("+ move_before(other: NodeLines): None"):after.index("- _moved(start: int, removed: int, added: int): None")]).to(
                equal(["+ move_before(other: NodeLines): None", "\t// its block of lines put just before other's", "+ taken_back(): None"])
            )

    with description("that adds a private operation to a card whose last operation is private, with an interaction under it"):
        with it("should write the operation after the last private operation and the lines under it, before the card's dependencies"):
            _before, after = _edited("new_member", NODE_LINES_CARD, declaration="- _put(start: int): None")
            expect(after[after.index("---<<writes the file through>>--> FileTexts") - 1]).to(equal("- _put(start: int): None"))

    # Card 3f4e06a70434: a full render wrote an operation's interaction line before its note; the model files hold the note first.
    with description("that renders a card whose operation has a note and an interaction line"):
        with it("should write the note before the interaction line, as the model files hold them"):
            before, _after = _edited("new_member", NODE_LINES_CARD, declaration="taken_back(): None")
            moved = before.index("- _moved(start: int, removed: int, added: int): None")
            expect(before[moved + 1:moved + 3]).to(equal([
                "\t// every node the graph read from this file: its source and each place it is written in moved past the change",
                "\t-> texts.write(file, text)",
            ]))

    # Card c7f0fcf76deb: the places a new member takes by its kind.
    with description("that adds a public operation to a card whose members are all private"):
        with it("should write the operation before the first private operation"):
            _before, after = _edited("new_member", PRIVATE_ONLY_CARD, declaration="total(): int")
            expect([line for line in after[after.index("----") + 1:] if line]).to(equal(["+ total(): int", "- _sort(): None"]))

    with description("that adds a property to a card that holds properties and operations"):
        with it("should write the property after the last property, before the operations' rule"):
            _before, after = _edited("new_member", NODE_LINES_CARD, declaration="kept: bool")
            expect(after[after.index("\t// its lines as the file now holds them") + 1]).to(equal("+ kept: bool"))

    with description("that adds a private operation to a card whose operations are all public"):
        with it("should write the operation after the last public operation"):
            _before, after = _edited("new_member", declaration="private helper(): None")
            expect([line for line in after if line][-1]).to(equal("- _helper(): None"))

    with description("that adds a private operation to a card whose members are all private"):
        with it("should write the operation after the last private operation"):
            _before, after = _edited("new_member", PRIVATE_ONLY_CARD, declaration="private shuffle(): None")
            expect([line for line in after if line][-1]).to(equal("- _shuffle(): None"))

    with description("that adds the first property to a card that writes no member"):
        with it("should write the properties' rule and the property, and no rule for operations the card has none of"):
            _before, after = _edited("new_member", BARE_CARD, declaration="position: int")
            expect([line for line in after if line.strip()][2:]).to(equal(["------", "+ position: int"]))

    with description("that adds the first operation to a card that writes no member"):
        with it("should write both rules and the operation"):
            _before, after = _edited("new_member", BARE_CARD, declaration="replay_on(graph: Graph): None")
            expect([line for line in after if line.strip()][2:]).to(equal(["------", "----", "+ replay_on(graph: Graph): None"]))

    with description("that takes off a member, named by the name it had before the edit"):
        with it("should write the card without the member"):
            _before, after = _edited("remove_member", member="change-log/append", named_before={"member": "append"})
            expect(after).not_to(contain("+ append(change: NodeChange): NodeChange"))

    with description("that renames a member, named by the name it had before the edit"):
        with it("should write the member's new name on its line"):
            expect(_changed(*_edited("rename_member", member="last-position", name="first_position", named_before={"member": "position"}))).to(equal(["+ first_position: int"]))

    with description("that names a member the card does not write"):
        with it("should refuse it"):
            expect(lambda: _edited("remove_member", member="change-log/undo", named_before={"member": "undo"})).to(raise_error(MemberNotOnClass))

    with description("that adds a declaration writing no member"):
        with it("should refuse it"):
            expect(lambda: _edited("new_member", declaration="??")).to(raise_error(NoMemberWritten))


with description("a class's own span in a class model document"):
    with description("that is a plain section of the document"):
        with it("should be read as no card of the class"):
            expect(MarkdownOoadClass("ChangeLog", 1).span_read(["## Constraint", "", "Write each change once."], MarkdownCleanEngineeringModel)).to(equal(None))

    with description("that is another class's card"):
        with it("should be read as no card of the class"):
            expect(MarkdownOoadClass("ChangeLog", 1).span_read(["## NodeChange <<Value Object>>", "", "------", "+ path: str", "----"], MarkdownCleanEngineeringModel)).to(equal(None))

    with description("that is its card"):
        with it("should be read as the class its card writes"):
            expect(MarkdownOoadClass("ChangeLog", 1).span_read(CARD, MarkdownCleanEngineeringModel).name).to(equal("ChangeLog"))

    # Card c82c74dccd13: remove_concept of a class's first concept wrote its members at the end of the card, under `//`.
    with context("that takes off a concept of a class with more than two"):
        with it("should leave the first one's members at the top, under no line"):
            _before, after = _edited("remove_concept", THREE_CONCEPTS_CARD, concept="Lines")
            expect([line for line in after[after.index("------") + 1:] if line]).to(equal([*_LINES[1:], *_PAYING, *_SENDING]))

        with it("should leave another one's members where they were, under an empty line of their own"):
            _before, after = _edited("remove_concept", THREE_CONCEPTS_CARD, concept="Paying")
            expect([line for line in after[after.index("------") + 1:] if line]).to(equal([*_LINES, "//", *_PAYING[1:], *_SENDING]))
