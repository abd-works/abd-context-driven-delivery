"""An outline whose rows the story tests of Python, TypeScript and JavaScript each write as scenarios of their own,
edited: each language's story test says what the others say (cards 874de10e2837 and ff425e327432).

Heavy: each context builds the Bookshop on a server of its own with three languages' story tests chosen, then reads
it again whole, about 2.6 s a context. The column edits and an outline made plain run in one language in the unit tier, in
example_columns_spec.py and made_plain_spec.py."""

import re

from expects import equal, expect
from mamba import after, before, context, description, it

from cdd_guidance.practices.stories.model.fixtures.edited_bookshop import COPIES, FILES, JAVASCRIPT, PYTHON, SCENARIOS, TYPESCRIPT, Shop
from space.session.spec_support.spec_folders import SPEC_FOLDERS

TESTS = (PYTHON, TYPESCRIPT, JAVASCRIPT)
ROW = "| two copies | 2 | 10 |\n"
_OUTLINE = re.compile(r'    with scenario\("Add some copies"\):\n.*?(?=    with scenario)|  scenario\("Add some copies".*?\n  \}\);\n\n', re.DOTALL)
_ROWS_CARRIED = re.compile(r"^ *(?:#|//) (?:outline-)?examples: .*\n", re.MULTILINE)


def _run(block: str, name: str, copies: str, total: str) -> str:
    said = _ROWS_CARRIED.sub("", block).replace('"Add some copies"', f'"Add some copies | {name} | {copies} | {total}"')
    return said.replace("<copies>", copies).replace("<total>", total)


def _rows_run(text: str) -> str:
    """text, a story test, each row of its outline a scenario of its own."""
    return _OUTLINE.sub(lambda block: _run(block.group(0), "two copies", "2", "10") + _run(block.group(0), "three copies", "3", "15"), text)


RUN = {**FILES, SCENARIOS: FILES[SCENARIOS].replace(ROW, f"{ROW}| three copies | 3 | 15 |\n"), **{file: _rows_run(FILES[file]) for file in TESTS}}


class Edited:
    """The Bookshop with its outline run so, after edits, each a tool, its node and its arguments."""

    def __init__(self, *edits: tuple, files: dict = {}) -> None:
        self.shop = Shop({**RUN, **files})
        for tool, path, arguments in edits:
            self.shop.answer(tool, file=SCENARIOS, read_path=path, **arguments)
        self.runs = [self._runs(file) for file in TESTS]
        self.failed = [failed for format in ("python", "typescript", "javascript") if (failed := self.shop.graph.changes.failure_of(format))]
        self.waiting = self.shop.call("graph.synch")["waiting"]
        self.held, self.read_again = (sorted(shop.said_by_the_graph()) for shop in (self.shop, Shop.read_again_from(self.shop)))

    def _runs(self, file: str) -> list[str]:
        """What file calls each scenario that runs a row."""
        return re.findall(r"scenario\([\"'](Add [^\"']* \| [^\"']*)[\"']", self.shop.text(file))

    def said(self, words: str) -> list[int]:
        """How often each story test says words."""
        return [self.shop.text(file).count(words) for file in TESTS]


def _called_so(edited: Edited, *runs: str) -> None:
    expect(edited.failed).to(equal([]))
    expect(edited.runs).to(equal([list(runs)] * 3))
    expect(edited.waiting).to(equal([]))
    expect(edited.held).to(equal(edited.read_again))


with description("an outline whose rows the story tests of three languages write as scenarios of their own") as self:
    with before.all:
        self.made = SPEC_FOLDERS.since()

    with after.all:
        self.made.remove()

    with context("given another name"):
        with before.all:
            self.edited = Edited(("scenario.rename", COPIES, {"name": "Add a pile"}))

        with it("should be called by it in each scenario of each language"):
            _called_so(self.edited, "Add a pile | two copies | 2 | 10", "Add a pile | three copies | 3 | 15")

    with context("given a column"):
        with before.all:
            self.edited = Edited(("scenario.new_column", COPIES, {"name": "gift", "before": "total", "cells": {"two copies": "a card"}}))

        with it("should have its cell in the name of each scenario of each language"):
            _called_so(self.edited, "Add some copies | two copies | 2 | a card | 10", "Add some copies | three copies | 3 |  | 15")

    with context("with a column moved, and then a step of it edited"):
        with before.all:
            self.edited = Edited(("scenario.move_column", COPIES, {"column": "total", "before": "copies"}), ("step.rename", f"{COPIES}/step-3", {"name": "the Cart holds <copies> copies for <total>"}))

        with it("should have its cells in their new order in each scenario of each language"):
            _called_so(self.edited, "Add some copies | two copies | 10 | 2", "Add some copies | three copies | 15 | 3")

        with it("should say the step in each scenario of each language"):
            expect(self.edited.said("the Cart holds 2 copies for 10")).to(equal([1] * 3))
            expect(self.edited.said("the Cart holds 3 copies for 15")).to(equal([1] * 3))

    with context("with a column taken out"):
        with before.all:
            files = {file: RUN[file].replace("the Cart total is <total>", "the Cart total is right").replace("the Cart total is 10", "the Cart total is right").replace("the Cart total is 15", "the Cart total is right") for file in (SCENARIOS, *TESTS)}
            self.edited = Edited(("scenario.remove_column", COPIES, {"column": "total"}), files=files)

        with it("should have its cell in no name of any language"):
            _called_so(self.edited, "Add some copies | two copies | 2", "Add some copies | three copies | 3")

    with context("with a cell of one row edited"):
        with before.all:
            self.edited = Edited(("example.edit_field", f"{COPIES}/two-copies", {"field": "copies", "text": "4"}))

        with it("should say it in the name and the steps of that row's scenario in each language"):
            _called_so(self.edited, "Add some copies | two copies | 4 | 10", "Add some copies | three copies | 3 | 15")
            expect(self.edited.said("the Customer adds 4 copies")).to(equal([1] * 3))

    with context("with a row given another name"):
        with before.all:
            self.edited = Edited(("example.rename", f"{COPIES}/two-copies", {"name": "a pair"}))

        with it("should say it in the name of that row's scenario in each language"):
            _called_so(self.edited, "Add some copies | a pair | 2 | 10", "Add some copies | three copies | 3 | 15")

    with context("with a row taken out"):
        with before.all:
            self.edited = Edited(("example.remove", f"{COPIES}/two-copies", {}))

        with it("should lose that row's scenario in each language"):
            _called_so(self.edited, "Add some copies | three copies | 3 | 15")

    with context("taken out"):
        with before.all:
            self.edited = Edited(("scenario.remove", COPIES, {}))

        with it("should lose each of its scenarios in each language"):
            _called_so(self.edited)

    with context("with a column moved, where a story test of one language writes a row nobody holds"):
        with before.all:
            self.edited = Edited(files={TYPESCRIPT: RUN[TYPESCRIPT]})
            self.shop = self.edited.shop
            typescript = self.shop.root / TYPESCRIPT
            typescript.write_text(RUN[TYPESCRIPT].replace('scenario("Open the Cart"', 'scenario("Add some copies | 9 | 9 | 9"'), encoding="utf-8")
            self.shop.answer("scenario.move_column", file=SCENARIOS, read_path=COPIES, column="total", before="copies")
            self.runs = [self.edited._runs(file)[:2] for file in TESTS]
            typescript.write_text(RUN[TYPESCRIPT], encoding="utf-8")
            self.shop.call("graph.synch")
            self.after = [self.edited._runs(file)[:2] for file in TESTS]

        with it("should leave it and the JavaScript one written together with it as they were, and write both once the file is put right"):
            old, new = ["Add some copies | two copies | 2 | 10", "Add some copies | three copies | 3 | 15"], ["Add some copies | two copies | 10 | 2", "Add some copies | three copies | 15 | 3"]
            expect(self.runs).to(equal([new, old, old]))
            expect(self.after).to(equal([new] * 3))
