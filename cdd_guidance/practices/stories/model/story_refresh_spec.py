"""A refresh of Stories files nobody changed: the graph holds after it what it held before, whichever of the story map,
one story test, or the story tests' folder the refresh names."""

from pathlib import Path

from expects import equal, expect
from mamba import after, before, context, description, it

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


def _refreshed(project: BookshopProject, paths: list[str]):
    """What the graph of project held before a refresh of paths, and what it holds after."""
    before_refresh = project.held()
    project.graph.refresh(paths)
    return before_refresh, project.held()


# Loading the Bookshop project takes about a second, so the file loads it once, and once more with a thin slice beside
# its story map, and each context refreshes the graph already loaded. A refresh of files nobody changed leaves the graph
# as it was, so each context still starts from the graph of the whole project; the context that edits the thin slice
# puts it back after.
with description("a graph that holds a story map with its scenarios and story tests") as self:
    with before.all:
        self.project = BookshopProject()

    with context("that is refreshed with the story map, which nobody changed"):
        with before.all:
            self.held_before, self.held_after = _refreshed(self.project, [".context/story-map.md"])

        with it("should hold the nodes it held"):
            expect(self.held_after[0] ^ self.held_before[0]).to(equal(set()))

        with it("should keep each story's scenarios on it"):
            expect(self.held_after[1] ^ self.held_before[1]).to(equal(set()))

    with context("that is refreshed with one story test in code, which nobody changed"):
        with before.all:
            self.held_before, self.held_after = _refreshed(self.project, [_PACK_ORDER])

        with it("should hold the story and its epic once, as the map names them"):
            expect(self.held_after[0] ^ self.held_before[0]).to(equal(set()))

        with it("should hold the edges it held"):
            expect(self.held_after[1] ^ self.held_before[1]).to(equal(set()))

    with context("that is refreshed with the folder of its story tests, which nobody changed"):
        with before.all:
            self.held_before, self.held_after = _refreshed(self.project, ["story_tests"])

        with it("should keep the scenarios written in markdown and those written in code"):
            expect(self.held_after[0] ^ self.held_before[0]).to(equal(set()))

        with it("should hold the edges it held"):
            expect(self.held_after[1] ^ self.held_before[1]).to(equal(set()))

    # A Story UI edit writes the story map's markdown and draws its drawing again beside it, so its save reads both. The
    # graph holds no node read from the drawing, which a person keeps beside the markdown it was drawn from, so the
    # refresh reads only what the map changed, not every story file again.
    with context("that is refreshed with the story map and the drawing drawn beside it, which nobody changed"):
        with before.all:
            from cdd_guidance.practices.stories.model.drawio.nodes import DrawIOStoryMap
            from cdd_guidance.practices.stories.model.markdown.nodes import MarkdownStoryMap

            context_folder = self.project.root / ".context"
            drawing = DrawIOStoryMap().render(MarkdownStoryMap().parse((context_folder / "story-map.md").read_text(encoding="utf-8")))
            (context_folder / "story-map.drawio").write_text(drawing, encoding="utf-8")
            self.held_before = self.project.held()
            self.project.graph.refresh([".context/story-map.md", ".context/story-map.drawio"])
            self.held_after = self.project.held()
            self.read = sorted(Path(path).name for path in self.project.graph.scope.named or [])

        with after.all:
            (self.project.root / ".context" / "story-map.drawio").unlink()

        with it("should hold the nodes it held"):
            expect(self.held_after[0] ^ self.held_before[0]).to(equal(set()))

        with it("should read the story map and its drawing alone"):
            expect(self.read).to(equal(["story-map.drawio", "story-map.md"]))

    with context("with a thin slice beside its story map"):
        with before.all:
            self.sliced = _SlicedBookshop()
            self.held_before, self.held_after = _refreshed(self.sliced, [".context/story-map.md"])

        with it("should hold each increment with the stories it delivers"):
            expect(_deliveries(self.held_before)).to(
                equal({("Browse", "Search Books"), ("Browse", "View Book"), ("Buy", "Add Book To Cart")})
            )

        with context("that is refreshed with the story map, which nobody changed"):
            with it("should hold the edges it held"):
                expect(self.held_after[1] ^ self.held_before[1]).to(equal(set()))

        # Issue #165: an edit that finds the story map changed outside the graph reads the map again with the thin slice
        # beside it, and that pair read every story file again, about 430 in this repository, in a worker for 70 s.
        with context("that is refreshed with the story map and the thin slice beside it, as an edit reads them again"):
            with before.all:
                self.sliced.graph.refresh([".context/story-map.md", ".context/thin-slice.md"])
                self.read_with_slice = sorted(Path(path).name for path in self.sliced.graph.scope.named or [])

            with it("should read the story map and its thin slice alone"):
                expect(self.read_with_slice).to(equal(["story-map.md", "thin-slice.md"]))

        # A Story UI edit that moves a story to another increment changes the thin slice alone, so its save reads the
        # increments again from it and nothing else: the story map and every story test stay as the graph holds them.
        with context("that is refreshed with the thin slice after an edit moved a story to another increment"):
            with before.all:
                project = self.sliced
                self.held_before = project.held()
                self.stories_before = {node.node_id: node for node in project.stories.nodes("Story")}
                thin_slice = project.root / ".context" / "thin-slice.md"
                moved = _THIN_SLICE.replace("- *View Book*\n", "").replace("- *Add Book To Cart*\n", "- *Add Book To Cart*\n- *View Book*\n")
                thin_slice.write_text(moved, encoding="utf-8")
                project.graph.refresh([".context/thin-slice.md"])
                self.held_after = project.held()
                self.stories_after = {node.node_id: node for node in project.stories.nodes("Story")}

            with after.all:
                (self.sliced.root / ".context" / "thin-slice.md").write_text(_THIN_SLICE, encoding="utf-8")

            with it("should hold each increment with the stories it delivers now"):
                expect(_deliveries(self.held_after)).to(
                    equal({("Browse", "Search Books"), ("Buy", "Add Book To Cart"), ("Buy", "View Book")})
                )

            with it("should hold the nodes it held"):
                expect(self.held_after[0] ^ self.held_before[0]).to(equal(set()))

            with it("should change no edge but the deliveries of the story moved"):
                changed = {(parent.rsplit(":", 1)[-1], kind, child.rsplit(":", 1)[-1]) for parent, kind, child in self.held_after[1] ^ self.held_before[1]}
                expect(changed).to(equal({("Browse", "stories", "View Book"), ("Buy", "stories", "View Book")}))

            with it("should read no story file again, keeping each story's node as it was"):
                expect(all(self.stories_after[key] is node for key, node in self.stories_before.items())).to(equal(True))
