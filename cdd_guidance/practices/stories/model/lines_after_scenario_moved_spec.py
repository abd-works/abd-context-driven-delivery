"""The scenarios a file still holds once one above them moved to another story: each stands on its own lines in the graph,
so the next edit changes the scenario it names. Left where they stood before, the second scenario's first step was the
third's, and its rename was written there and answered as made (build_prompt_queue_story.test.md had 45 such nodes)."""

from expects import contain, equal, expect
from mamba import after, before, context, description, it

from cdd_guidance.practices.stories.model.fixtures.edited_bookshop import BARE_STORY, FILES, MAP, OTHER_STORY, SCENARIOS, STORY, Shop
from space.session.spec_support.spec_folders import SPEC_FOLDERS

# Three scenarios that start alike, so a step read at another's lines writes there.
ALIKE = "\n".join(
    f"#### Scenario: Add {book} book\n\n*Given* the cart is empty  \n*When* the Customer adds {book} books  \n*Then* the total is shown\n" for book in ("red", "green", "blue")
)
WRITTEN = {
    MAP: FILES[MAP],
    SCENARIOS: FILES[SCENARIOS][: FILES[SCENARIOS].index("#### Scenario")] + ALIKE + "\n" + FILES[SCENARIOS][FILES[SCENARIOS].index("## Story: Change Quantity") :],
}
TO_ANOTHER_FILE = ("scenario.move_under", {"parent": {"file": MAP, "read_path": BARE_STORY}})
IN_ITS_FILE = ("scenario.move_before", {"other": {"file": SCENARIOS, "read_path": f"{OTHER_STORY}/change-to-two-copies"}})


def _moved(tool: str, arguments: dict) -> Shop:
    shop = Shop(WRITTEN)
    shop.call(tool, file=SCENARIOS, read_path=f"{STORY}/add-red-book", **arguments)
    return shop


def _places(shop: Shop) -> list[tuple]:
    nodes = shop.graph.practices.named("stories").reading.in_graph.nodes()
    return sorted((node.path, node.type, node.source.start_line) for node in nodes if node.source is not None and node.source.file == SCENARIOS)


def _read_anew(shop: Shop) -> list[tuple]:
    anew = Shop({file: shop.text(file) for file in WRITTEN})
    anew.graph.reads.open_files([anew.root / SCENARIOS])
    return _places(anew)


with description("the scenarios of a file once the first of them moved") as self:
    with before.all:
        self.made = SPEC_FOLDERS.since()

    with after.all:
        self.made.remove()

    with context("to a story in a file of its own"):
        with before.all:
            self.shop = _moved(*TO_ANOTHER_FILE)
            self.places, self.anew = _places(self.shop), _read_anew(self.shop)
            self.shop.call("step.rename", file=SCENARIOS, read_path=f"{STORY}/add-green-book/step-1", name="the cart holds nothing")

        with it("should stand where a read of the file finds them"):
            expect(self.places).to(equal(self.anew))

        with it("should change the scenario the next edit names"):
            expect(self.shop.text(SCENARIOS)).to(contain("#### Scenario: Add green book\n\n*Given* the cart holds nothing  \n"))

    with context("before a scenario of another story in its file"):
        with before.all:
            self.shop = _moved(*IN_ITS_FILE)
            self.places, self.anew = _places(self.shop), _read_anew(self.shop)
            self.shop.call("step.rename", file=SCENARIOS, read_path=f"{STORY}/add-green-book/step-1", name="the cart holds nothing")

        with it("should stand where a read of the file finds them"):
            expect(self.places).to(equal(self.anew))

        with it("should change the scenario the next edit names"):
            expect(self.shop.text(SCENARIOS)).to(contain("#### Scenario: Add green book\n\n*Given* the cart holds nothing  \n"))
