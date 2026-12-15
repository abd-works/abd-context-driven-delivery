"""The Background of a Scenario Outline whose story tests write each row of its Examples table as a scenario of its own
(card 934afc5ccc2b). Its edits reached no story test, and nothing said so: the given never ran, and every scenario still
passed."""

from expects import be_empty, contain, equal, expect
from mamba import after, before, context, description, it

from cdd_guidance.practices.stories.model.fixtures.edited_bookshop import COPIES, FILES, JAVASCRIPT, PYTHON, SCENARIOS, TYPESCRIPT, Shop
from space.session.spec_support.spec_folders import SPEC_FOLDERS

GROUND = f"{COPIES}/background"
ROWS = (("two copies", "2", "10"), ("nine copies", "9", "45"))
FORMATS = {"python": PYTHON, "typescript": TYPESCRIPT, "javascript": JAVASCRIPT}
ROW = "| two copies | 2 | 10 |\n"


def _called(row: tuple) -> str:
    return f"Add some copies | {' | '.join(row)}"


def _each_row_alone(text: str, opens: str, closes: str) -> str:
    """text, a story test of the Bookshop, with a scenario for each of ROWS in the place of its outline, the lines of
    text from opens to closes."""
    start = text.index(opens)
    end = text.index(closes, start)
    outline = "".join(line for line in text[start:end].splitlines(keepends=True) if "examples:" not in line)
    written = [outline.replace("Add some copies", _called(row)).replace("<copies>", row[1]).replace("<total>", row[2]).replace(", copies)", f", {row[1]})").replace("== total", f"== {row[2]}").replace("toBe(total)", f"toBe({row[2]})") for row in ROWS]
    return text[:start] + "".join(written) + text[end:]


EACH_ROW = {
    SCENARIOS: FILES[SCENARIOS].replace(ROW, f"{ROW}| nine copies | 9 | 45 |\n"),
    PYTHON: _each_row_alone(FILES[PYTHON], '    with scenario("Add some copies")', '    with scenario("Open the Cart")'),
    **{file: _each_row_alone(FILES[file], '  scenario("Add some copies"', '  scenario("Open the Cart"') for file in (TYPESCRIPT, JAVASCRIPT)},
}


class Edited:
    """A Bookshop whose story tests write each row of Add some copies as a scenario of its own, after edits, each a node
    tool, the path it edits and what it takes."""

    def __init__(self, *edits: tuple, files: dict = {}) -> None:
        self.files = {**FILES, **EACH_ROW, **files}
        self.shop = Shop(self.files)
        self.make(*edits)

    def make(self, *edits: tuple) -> None:
        for tool, path, arguments in edits:
            self.before = {file: self.shop.text(file) for file in self.files}
            self.answer = self.shop.answer(tool, file=SCENARIOS, read_path=path, **arguments)

    def after_a_person_writes(self, old: str, new: str) -> "Edited":
        """The same project opened once a person wrote new in place of old in its Python story test."""
        texts = {file: self.shop.text(file) for file in self.files}
        assert old in texts[PYTHON], old
        return Edited(files={**texts, PYTHON: texts[PYTHON].replace(old, new)})

    @property
    def failed(self) -> list:
        return [failed for format in FORMATS if (failed := self.shop.graph.changes.failure_of(format))]

    @property
    def rewritten(self) -> list:
        """The story tests the last edit wrote."""
        return [file for file in FORMATS.values() if self.shop.text(file) != self.before[file]]

    def says(self, *words: str) -> list:
        """How often the story tests say each of words, in the scenario of each row in turn."""
        return [[self._row(file, row).count(each) for each in words] for file in FORMATS.values() for row in ROWS]

    def _row(self, file: str, row: tuple) -> str:
        """The scenario of row in file, a story test."""
        return self.shop.text(file).partition(_called(row))[2].split("scenario(")[0]


PUT = ("scenario.new_background", COPIES, {"name": "background", "givens": ["Given a shelf of <copies> copies", "And it is clean"]})

with description("the Background of an outline whose story tests write each row as a scenario of its own") as self:
    with before.all:
        self.made = SPEC_FOLDERS.since()

    with after.all:
        self.made.remove()

    with context("added"):
        with before.all:
            self.edited = Edited(PUT)

        with it("should be written in the scenario of each row, its givens saying the row's cells"):
            expect(self.edited.failed).to(be_empty)
            expect(self.edited.says("<copies>", "a shelf of 2 copies", "a shelf of 9 copies", "it is clean")).to(equal([[0, 1, 0, 1], [0, 0, 1, 1]] * 3))

        with it("should leave the code of each scenario's steps as it was"):
            expect(self.edited.says("ew Cart()", ", 2)", ", 9)")[2:]).to(equal([[1, 1, 0], [1, 0, 1]] * 2))

        with context("and given more, one chained onto its first, then one reworded and one taken out"):
            with before.all:
                self.edited.make(("background.new_given", GROUND, {"given": "Given <total> in the till"}))
                self.put = self.edited.says("a shelf of 2 copies", "a shelf of 9 copies", "10 in the till", "45 in the till")
                self.edited.make(("step.new_continuation", f"{GROUND}/step-1", {"keyword": "And", "text": "room for <copies> more"}))
                self.chained = self.edited.says("room for 2 more", "room for 9 more")
                self.edited.make(("step.rename", f"{GROUND}/step-1", {"name": "a table of <copies> copies"}))
                self.reworded = self.edited.says("a shelf of", "a table of 2 copies", "a table of 9 copies")
                self.edited.make(("step.remove", f"{GROUND}/step-2", {}))
                self.taken = self.edited.says("in the till", "a table of", "room for")

            with it("should say each in the scenario of each row, and no more what was taken out"):
                expect(self.put).to(equal([[1, 0, 1, 0], [0, 1, 0, 1]] * 3))
                expect(self.chained).to(equal([[1, 0], [0, 1]] * 3))
                expect(self.reworded).to(equal([[0, 1, 0], [0, 0, 1]] * 3))
                expect(self.taken).to(equal([[0, 1, 1]] * 6))
                expect(self.edited.failed).to(be_empty)

            with context("and taken out"):
                with before.all:
                    self.edited = self.edited.after_a_person_writes("raise NotImplementedError", "stock_shelf()")
                    self.edited.make(("background.remove", GROUND, {}))

                with it("should say none of it in any scenario"):
                    expect(self.edited.failed).to(be_empty)
                    expect(self.edited.says("background", "a table of", "it is clean")).to(equal([[0, 0, 0]] * 6))

                with it("should tell the code a person wrote in it, in the scenario of each row"):
                    expect(self.edited.answer["code_taken"].count("stock_shelf()")).to(equal(6))

    with context("one row of which gives it other words in a story test"):
        with before.all:
            self.edited = Edited(PUT).after_a_person_writes("a shelf of 9 copies", "nine on a shelf")
            self.edited.make(("step.rename", f"{GROUND}/step-1", {"name": "a table of <copies> copies"}))

        with it("should be written in none of that story test's scenarios, and in the others' whole"):
            expect(self.edited.rewritten).to(equal([TYPESCRIPT, JAVASCRIPT]))

        with it("should be told, with the story test that waits for it"):
            expect(len(self.edited.failed)).to(equal(1))
            expect(self.edited.failed[0]).to(contain(PYTHON, "a shelf of 9 copies"))

    with context("a scenario of which no row gives its name, as once a person edited a cell there by hand"):
        with before.all:
            self.edited = Edited(PUT).after_a_person_writes("| nine copies | 9 | 45", "| nine copies | 8 | 45")
            self.edited.make(("background.remove", GROUND, {}))

        with it("should be made in the scenarios file, and told with the story test that waits for it"):
            expect(self.edited.shop.text(SCENARIOS)).not_to(contain("a shelf of"))
            expect(self.edited.failed[0]).to(contain(PYTHON, "nine copies | 8 | 45"))
            expect(self.edited.rewritten).to(be_empty)

        with context("and given the row's name back by that person"):
            with before.all:
                python = self.edited.shop.root / PYTHON
                python.write_text(python.read_text(encoding="utf-8").replace("| 8 | 45", "| 9 | 45"), encoding="utf-8")
                self.edited.shop.call("graph.synch")

            with it("should be written in every story test by a synch"):
                expect(self.edited.failed).to(be_empty)
                expect(self.edited.says("a shelf of")).to(equal([[0]] * 6))

    with context("of a project whose own story_test.py passes over it"):
        with before.all:
            self.edited = Edited(PUT, files={"story_tests/story_test.py": "raise LookupError('not this one')\n"})

        with it("should be told with its answer, as any other Background is"):
            expect(self.edited.answer["givens_not_run"]).to(contain(PYTHON))

    with context("a column its given names is called otherwise"):
        with before.all:
            called = ("scenario.rename_column", COPIES, {"column": "copies", "name": "number"})
            self.edited = Edited(PUT, called)
            self.once = Edited(PUT, called, files={file: FILES[file] for file in FORMATS.values()})

        with it("should still say the row's cells in the scenario of each row"):
            expect(self.edited.failed).to(be_empty)
            expect(self.edited.rewritten).to(be_empty)

        with it("should name the column so where a story test writes the outline once"):
            expect(self.once.failed).to(be_empty)
            expect([[self.once.shop.text(file).count(said) for said in ("a shelf of <number> copies", "a shelf of <copies> copies")] for file in FORMATS.values()]).to(equal([[1, 0]] * 3))

    with context("a cell its given names is said otherwise, and a row added"):
        with before.all:
            self.edited = Edited(PUT, ("example.edit_field", f"{COPIES}/two-copies", {"field": "copies", "text": "3"}), ("scenario.new_example", COPIES, {"cells": {"example": "six copies", "copies": "6", "total": "30"}}))
            self.texts = [self.edited.shop.text(file) for file in FORMATS.values()]

        with it("should say the new cell in the scenario of that row, and all of it in the one added"):
            expect(self.edited.failed).to(be_empty)
            expect([[text.count(said) for said in ("a shelf of 2 copies", "a shelf of 3 copies", "a shelf of 6 copies", "it is clean")] for text in self.texts]).to(equal([[0, 1, 1, 3]] * 3))
