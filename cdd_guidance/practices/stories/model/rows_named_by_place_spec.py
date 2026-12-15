"""A row of an outline whose table has no column naming it is called by its place, `example-1`. Once one before it is
removed it has another place, so it takes that name at once, on the graph and in each story test, as a read of the files
calls it: left with the old one, the next row added was refused for a name another row had."""

from expects import equal, expect
from mamba import before, context, description, it

from cdd_guidance.practices.stories.model.fixtures.edited_bookshop import FILES, SCENARIOS, Shop

_OUTLINE = "sell-books/fill-cart/add-book-to-cart/add-some-copies"
_NAMED = "| example | copies | total |\n| --- | --- | --- |\n| two copies | 2 | 10 |"
_BY_PLACE = "| copies | total |\n| --- | --- |\n| 2 | 10 |"


def _rows(shop: Shop) -> list[tuple[str, str]]:
    """Each row of the outline as the graph holds it, with the line of the scenarios file it stands on."""
    lines = (shop.root / SCENARIOS).read_text(encoding="utf-8").splitlines()
    nodes = [node for node in shop.graph.practices.named("stories").reading.in_graph.nodes("Example") if node.path.startswith(_OUTLINE)]
    return sorted((node.path.removeprefix(f"{_OUTLINE}/"), lines[node.source.start_line - 1]) for node in nodes)


def _in_code(shop: Shop, ending: str) -> list[str]:
    """The comment lines that carry the outline's rows in the story test whose name ends with ending."""
    file = next(file for file in shop.files if file.endswith(ending))
    return [line.strip(" /#") for line in (shop.root / file).read_text(encoding="utf-8").splitlines() if "examples:" in line and "copies" in line]


with description("an outline whose rows are named by their place, its first row removed"):
    with before.all:
        self.shop = Shop({**FILES, SCENARIOS: FILES[SCENARIOS].replace(_NAMED, _BY_PLACE)})
        self.shop.graph.reads.open_files([self.shop.root / file for file in self.shop.files])
        for copies, total in (("3", "15"), ("4", "20")):
            self.shop.call("scenario.new_example", file=SCENARIOS, read_path=_OUTLINE, cells={"copies": copies, "total": total})
        self.shop.call("example.remove", file=SCENARIOS, read_path=f"{_OUTLINE}/example-1")
        self.rows = _rows(self.shop)
        self.code = {ending: _in_code(self.shop, ending) for ending in (".py", ".ts")}

    with it("should call each row after it by the place it has now, on its own line"):
        expect(self.rows).to(equal([("example-1", "| 3 | 15 |"), ("example-2", "| 4 | 20 |")]))

    with it("should call them so in the story test in Python and in TypeScript"):
        rows = 'outline-examples: {"example-1": {"copies": "3", "total": "15"}, "example-2": {"copies": "4", "total": "20"}}'
        expect(self.code).to(equal({".py": [rows], ".ts": [rows]}))

    with context("then a row added and the second edited"):
        with before.all:
            self.shop.call("scenario.new_example", file=SCENARIOS, read_path=_OUTLINE, cells={"copies": "5", "total": "25"})
            self.shop.call("example.edit_field", file=SCENARIOS, read_path=f"{_OUTLINE}/example-2", field="total", text="21")
            self.rows = _rows(self.shop)
            self.shop.call("graph.refresh", paths=[SCENARIOS])

        with it("should hold the row added last and the cell in the row edited"):
            expect(self.rows).to(equal([("example-1", "| 3 | 15 |"), ("example-2", "| 4 | 21 |"), ("example-3", "| 5 | 25 |")]))

        with it("should hold what a read of the file gives"):
            expect(_rows(self.shop)).to(equal(self.rows))
