"""A refresh of Stories files nobody changed: the graph holds after it what it held before, whichever of the story map,
one story test, or the story tests' folder the refresh names."""

from expects import equal, expect
from mamba import before, context, description, it

from cdd_guidance.practices.stories.model.fixtures.bookshop_project import BookshopProject

_PACK_ORDER = "story_tests/fulfil-order/pack-order/pack_order_story.test.py"
_THIN_SLICE = """# Thin slicing

## Increments

### Increment 1: Browse

**Stories in this increment:**

- *Search Books*
- *View Book*

### Increment 2: Buy

**Stories in this increment:**

- *Add Book To Cart*
"""


class _SlicedBookshop(BookshopProject):
    """The Bookshop project with a thin slice beside its story map."""

    def _load(self, files: tuple[str, ...], practices: tuple[str, ...]) -> None:
        (self.root / ".context" / "thin-slice.md").write_text(_THIN_SLICE, encoding="utf-8")
        super()._load(files, practices)


def _deliveries(held) -> set[tuple[str, str]]:
    """Each increment the graph holds with each story it delivers, by name."""
    return {(parent.rsplit(":", 1)[-1], child.rsplit(":", 1)[-1]) for parent, kind, child in held[1] if kind == "stories" and ":Increment:" in parent}


def _refreshed(paths: list[str]):
    """What the graph of the whole Bookshop project held before a refresh of paths, and what it holds after."""
    project = BookshopProject()
    before_refresh = project.held()
    project.graph.refresh(paths)
    return before_refresh, project.held()


with description("a graph that holds a story map with its scenarios and story tests") as self:
    with context("that is refreshed with the story map, which nobody changed"):
        with before.all:
            self.held_before, self.held_after = _refreshed([".context/story-map.md"])

        with it("should hold the nodes it held"):
            expect(self.held_after[0] ^ self.held_before[0]).to(equal(set()))

        with it("should keep each story's scenarios on it"):
            expect(self.held_after[1] ^ self.held_before[1]).to(equal(set()))

    with context("that is refreshed with one story test in code, which nobody changed"):
        with before.all:
            self.held_before, self.held_after = _refreshed([_PACK_ORDER])

        with it("should hold the story and its epic once, as the map names them"):
            expect(self.held_after[0] ^ self.held_before[0]).to(equal(set()))

        with it("should hold the edges it held"):
            expect(self.held_after[1] ^ self.held_before[1]).to(equal(set()))

    with context("that is refreshed with the folder of its story tests, which nobody changed"):
        with before.all:
            self.held_before, self.held_after = _refreshed(["story_tests"])

        with it("should keep the scenarios written in markdown and those written in code"):
            expect(self.held_after[0] ^ self.held_before[0]).to(equal(set()))

        with it("should hold the edges it held"):
            expect(self.held_after[1] ^ self.held_before[1]).to(equal(set()))

    with context("with a thin slice beside its story map"):
        with before.all:
            project = _SlicedBookshop()
            self.held_before = project.held()
            project.graph.refresh([".context/story-map.md"])
            self.held_after = project.held()

        with it("should hold each increment with the stories it delivers"):
            expect(_deliveries(self.held_before)).to(
                equal({("Browse", "Search Books"), ("Browse", "View Book"), ("Buy", "Add Book To Cart")})
            )

        with context("that is refreshed with the story map, which nobody changed"):
            with it("should hold the edges it held"):
                expect(self.held_after[1] ^ self.held_before[1]).to(equal(set()))
