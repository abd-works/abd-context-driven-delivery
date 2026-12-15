"""A Scenario Outline made a plain scenario again: what is taken out of its scenarios file, and what the answer tells is
left to do there and in the story tests."""

from expects import be_empty, contain, equal, expect
from mamba import after, before, context, description, it

from cdd_guidance.practices.stories.model.fixtures.edited_bookshop import COPIES, FILES, JAVASCRIPT, ONE_BOOK, PYTHON, SCENARIOS, TYPESCRIPT, Shop
from space.session.spec_support.spec_folders import SPEC_FOLDERS

ROW = "| two copies | 2 | 10 |\n"
EXAMPLES = f"##### Examples\n\n| example | copies | total |\n| --- | --- | --- |\n{ROW}"
ROWS_IN_PYTHON = '        # examples: two copies\n        # outline-examples: {"two copies": {"example": "two copies", "copies": "2", "total": "10"}}\n'
ROWS_IN_TYPESCRIPT = ROWS_IN_PYTHON.replace("        #", "    //")
PRICES = "| title | price |\n| --- | --- |\n| Tiny Tales | 5 |\n"


class MadePlain:
    """Add some copies, its rows taken out, then made a plain scenario in a Bookshop with files in place of its own."""

    def __init__(self, files: dict, *rows: str) -> None:
        self.shop = Shop({**FILES, **files})
        for row in rows:
            self.shop.call("example.remove", file=SCENARIOS, read_path=f"{COPIES}/{row}")
        self.answer = self.shop.answer("scenario.make_plain", file=SCENARIOS, read_path=COPIES)
        self.failed = [failed for format in ("python", "typescript", "javascript") if (failed := self.shop.graph.changes.failure_of(format))]

    @property
    def section(self) -> str:
        """The scenario's own lines in its scenarios file."""
        return "#### Scenario" + self.shop.text(SCENARIOS).split("#### Scenario")[2]


def _scenarios(*changes: tuple) -> dict:
    text = FILES[SCENARIOS]
    for old, new in changes:
        assert old in text, old
        text = text.replace(old, new, 1)
    return {SCENARIOS: text}


with description("a Scenario Outline made a plain scenario") as self:
    with before.all:
        self.made = SPEC_FOLDERS.since()

    with after.all:
        self.made.remove()

    with context("a step of which holds a table of its own, with a note and a realization block under its Examples table"):
        with before.all:
            step = "*When* the Customer adds <copies>"
            under = "\n> Asked 2026-12-14.\n\n```realization\n| till | open |\n```\n"
            self.plain = MadePlain(_scenarios((step, f"{PRICES}\n{step}"), (ROW, f"{ROW}{under}")), "two-copies")

        with it("should lose its own Examples table alone"):
            expect(self.plain.section).to(equal(
                "#### Scenario: Add some copies\n\n*Given* the Customer has an empty Cart  \n" + PRICES + "\n*When* the Customer adds <copies> copies of Tiny Tales  \n*Then* the Cart total is <total>\n"
                "\n> Asked 2026-12-14.\n\n```realization\n| till | open |\n```\n\n"
            ))

    with context("whose Examples tables stand under groups"):
        with before.all:
            many = EXAMPLES.replace("##### Examples", "###### Many").replace("two copies | 2 | 10", "nine copies | 9 | 45")
            self.plain = MadePlain(_scenarios((EXAMPLES, EXAMPLES.replace("##### Examples\n", "##### Examples\n\nBoth were asked for.\n\n###### Few\n") + "\n" + many)), "two-copies", "nine-copies")

        with it("should lose each table with the heading of its group, and keep what is written beside them"):
            expect(self.plain.section).to(equal(
                "#### Scenario: Add some copies\n\n*Given* the Customer has an empty Cart  \n*When* the Customer adds <copies> copies of Tiny Tales  \n*Then* the Cart total is <total>\n\nBoth were asked for.\n\n"
            ))

    with context("whose steps name columns of its table"):
        with before.all:
            self.plain = MadePlain({}, "two-copies")

        with it("should tell each of those lines, with the columns that no longer say anything"):
            expect(self.plain.answer["text_left"]).to(equal(
                f"{SCENARIOS} still names columns of the Examples table taken out: line 37, `*When* the Customer adds <copies> copies of Tiny Tales`, names copies; "
                "line 38, `*Then* the Cart total is <total>`, names total: write what each says now with step.rename"
            ))

        with it("should tell the code of those steps in each story test, which may still use them"):
            lines = FILES[PYTHON].replace(ROWS_IN_PYTHON, "").splitlines()
            adding, total = "            cart.add(tiny_tales(), copies)", "            assert cart.total == total"
            expect(self.plain.answer["code_left"]).to(contain(f"{PYTHON}\n{lines.index(adding) + 1}: {adding.strip()}\n{lines.index(total) + 1}: {total.strip()}", TYPESCRIPT, JAVASCRIPT))

        with it("should fail in no story test"):
            expect(self.plain.failed).to(be_empty)

    with context("that a story test writes once for each row of a list"):
        with before.all:
            opened = '  scenario("Add some copies", ('
            each = "  for (const row of rows) scenario(`Add some copies: ${row.example}`, ("
            self.plain = MadePlain({TYPESCRIPT: FILES[TYPESCRIPT].replace(ROWS_IN_TYPESCRIPT, "").replace(opened, each)}, "two-copies")

        with it("should tell the line that still runs it for each"):
            line = next(at for at, line in enumerate(FILES[TYPESCRIPT].splitlines(), start=1) if "Add some copies" in line)
            expect(self.plain.answer["code_left"]).to(contain(f"{TYPESCRIPT}\n{line}: for (const row of rows) scenario(`Add some copies: ${{row.example}}`, ("))

    with context("that a story test writes so, its call wrapped over several lines"):
        with before.all:
            opened = '  scenario("Add some copies", ('
            each = "  for (const row of rows)\n  scenario(\n    `Add some copies: ${row.example}`, ("
            self.plain = MadePlain({TYPESCRIPT: FILES[TYPESCRIPT].replace(ROWS_IN_TYPESCRIPT, "").replace(opened, each)}, "two-copies")

        with it("should tell the line that says its name too"):
            line = next(at for at, line in enumerate(FILES[TYPESCRIPT].splitlines(), start=1) if "Add some copies" in line)
            expect(self.plain.answer["code_left"]).to(contain(f"{TYPESCRIPT}\n{line + 1}: scenario(\n{line + 2}: `Add some copies: ${{row.example}}`, ("))

    with context("whose rows a story test wrote as scenarios of their own, gone with them"):
        with before.all:
            opened = '    with scenario("Add some copies"):\n'
            self.plain = MadePlain({PYTHON: FILES[PYTHON].replace(opened + ROWS_IN_PYTHON, '    with scenario("Add some copies | two copies | 2 | 10"):\n')}, "two-copies")

        with it("should be told as missing in that story test, with the tool that writes it there"):
            expect(self.plain.answer["scenarios_left"]).to(equal(f"Add some copies, which {PYTHON} does not hold: story.write_missing_scenarios writes it there"))

    with context("made an outline and back, with no row between"):
        with before.all:
            shop = Shop()
            shop.call("scenario.make_outline", file=SCENARIOS, read_path=ONE_BOOK)
            self.answer = shop.answer("scenario.make_plain", file=SCENARIOS, read_path=ONE_BOOK)
            self.changed = [file for file, text in FILES.items() if shop.text(file) != text]

        with it("should leave every file as it was, and tell nothing"):
            expect(self.changed).to(be_empty)
            expect([name for name in ("text_left", "code_left", "scenarios_left") if name in self.answer]).to(be_empty)
