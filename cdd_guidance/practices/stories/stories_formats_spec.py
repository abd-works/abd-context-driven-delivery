"""Mamba spec: a render of Stories files takes the story map the session's knowledge graph holds of them. Story tests
in code and scenarios files rendered to code are drawn on their map, under every epic above their stories; a thin slice
drawn as a diagram is drawn from the increments the graph holds of the map beside it. No render reads the files for a
story map of its own."""

from pathlib import Path

from expects import be_a, contain, equal, expect
from mamba import after, before, context, description, it

from cdd_guidance.practices.stories.model.fixtures.pack_orders_project import PACK_ORDERS_FILES, PACK_ORDERS_STORY_MAP
from cdd_guidance.practices.stories.stories import Stories
from cdd_guidance.practices.stories.stories_formats import ThinSlicedMap
from harness.guidance.practice_formats import RenderRequest
from space.session import Sessions
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_STORY_MAP = """# Story Map — Bookshop

# (E) Fill Cart
## (E) Add Books
### (S) Customer --> Add Book To Cart
### (S) Customer --> Change Cart Line Quantity
# (E) Check Out
## (E) Place Order
### (S) Customer --> Submit Order
"""

_SCENARIOS = """## Story: Add Book To Cart

### Scenario: Add a first book

*Given* the Cart is empty
*When* the Customer adds Tiny Tales
*Then* the Cart holds Tiny Tales
"""

_THIN_SLICE = """# Thin slicing

## Increments

### Increment 1: Walking skeleton

**Stories in this increment:**

- *Add Book To Cart*
- *Submit Order*

### Increment 2: Quantities

**Stories in this increment:**

- *Change Cart Line Quantity*
"""


def _project(files: dict) -> Path:
    project = Path(SPEC_FOLDERS.made())
    for file, text in files.items():
        path = project / file
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    return project


def _fidelity_in(project: Path, name: str):
    """The Stories fidelity called name, working in a session of project, whose graph a render draws from."""
    stories = Stories(fidelity=name)
    stories.work_in(Sessions(project).named("main").practices["stories"])
    return stories.fidelities.current


def _paths(story_map) -> list:
    """Each story of story_map as the names of the epics above it and its own name."""
    found = []

    def walk(epic, above):
        for sub in epic.epics:
            walk(sub, [*above, epic.name])
        found.extend([*above, epic.name, story.name] for story in epic.stories)

    for epic in story_map.epics:
        walk(epic, [])
    return found


def _lanes(story_map) -> list:
    return [(increment.name, [story.name for story in increment.stories]) for increment in story_map.increments]


with description("a render of Stories files in a session") as self:
    with before.all:
        self.made_describe = SPEC_FOLDERS.since()

    with context("of a scenarios file of one sub-epic, to Python"):
        with before.all:
            self.made_all = SPEC_FOLDERS.since()
            project = _project({".context/story-map.md": _STORY_MAP, "story_tests/fill-cart/add-books/add_book_to_cart_story.test.md": _SCENARIOS})
            self.request = RenderRequest.from_files(_fidelity_in(project, "scenarios"), "python", ["story_tests/fill-cart/add-books/add_book_to_cart_story.test.md"], "markdown")

        with after.all:
            made = getattr(self, "made_all", None)
            if made is not None:
                made.remove()

        with it("should draw the story the graph holds of the file under every epic the map puts it in, and no other story"):
            expect(_paths(self.request.drawn)).to(equal([["Fill Cart", "Add Books", "Add Book To Cart"]]))

    with context("of a scenarios file of one sub-epic, to drawio"):
        with before.all:
            project = _project({".context/story-map.md": _STORY_MAP, "story_tests/fill-cart/add-books/add_book_to_cart_story.test.md": _SCENARIOS})
            self.request = RenderRequest.from_files(_fidelity_in(project, "scenarios"), "drawio", ["story_tests/fill-cart/add-books/add_book_to_cart_story.test.md"], "markdown")

        with it("should draw the file's sub-epic as a read of the file by itself holds it"):
            expect(_paths(self.request.drawn)).to(equal([["Stories", "Add Books", "Add Book To Cart"]]))

    with context("of story tests in code, by their folder, to markdown"):
        with before.all:
            project = _project({".context/story-map.md": PACK_ORDERS_STORY_MAP, **PACK_ORDERS_FILES["typescript"]})
            self.request = RenderRequest.from_files(_fidelity_in(project, "scenarios"), "markdown", ["story_tests"], "typescript")

        with it("should draw each story the tests hold under every epic the map puts it in"):
            expect(_paths(self.request.drawn)).to(equal([["Fulfil Order", "Pack Orders", "Pack Order"], ["Fulfil Order", "Pack Orders", "Cancel Order"]]))

    with context("of one shared story file in code, to Python"):
        with before.all:
            project = _project({".context/story-map.md": PACK_ORDERS_STORY_MAP, **PACK_ORDERS_FILES["typescript"]})
            named = ["story_tests/fulfil-order/pack-orders/pack-orders.story.shared.ts"]
            self.request = RenderRequest.from_files(_fidelity_in(project, "acceptance_tests"), "python", named, "typescript")

        with it("should draw only the story that file holds"):
            expect(_paths(self.request.drawn)).to(equal([["Fulfil Order", "Pack Orders", "Cancel Order"]]))

    with context("of a thin slice beside its story map, to drawio"):
        with before.all:
            project = _project({".context/story-map.md": _STORY_MAP, ".context/thin-slice.md": _THIN_SLICE})
            self.fidelity = _fidelity_in(project, "story_map")
            self.request = RenderRequest.from_files(self.fidelity, "drawio", [".context/thin-slice.md"], "markdown")

        with it("should draw the thin slice the graph holds"):
            expect(self.request.drawn).to(be_a(ThinSlicedMap))

        with it("should draw each increment as the stories of the map it delivers"):
            expect(_lanes(self.request.drawn.story_map)).to(equal([("Walking skeleton", ["Add Book To Cart", "Submit Order"]), ("Quantities", ["Change Cart Line Quantity"])]))

        with it("should hand a render's worker process the same thin slice"):
            formats = self.fidelity.practice_guidance.formats
            handed = formats.drawn_from_order(formats.drawn_order(self.request.drawn), self.request)
            expect(_lanes(handed.story_map)).to(equal(_lanes(self.request.drawn.story_map)))

        # Card 76b4ee2bb43f: a story map's drawing keeps the story map it was drawn from, and the thin slice's kept none,
        # so its words beside the increments were lost on the way back to markdown.
        with it("should keep the thin slice it was drawn from as the drawing's document"):
            rendered = self.request.render()
            kept = self.fidelity.practice_guidance.formats.adapter(rendered.format).document_kept_in(str(rendered.content))
            expect((kept.format, kept.text)).to(equal(("markdown", _THIN_SLICE)))

    with context("of a thin slice beside its story map, to markdown"):
        with before.all:
            project = _project({".context/story-map.md": _STORY_MAP, ".context/thin-slice.md": _THIN_SLICE})
            self.request = RenderRequest.from_files(_fidelity_in(project, "story_map"), "markdown", [".context/thin-slice.md"], "markdown")

        with it("should draw no thin slice"):
            expect(isinstance(self.request.drawn, ThinSlicedMap)).to(equal(False))

    with after.all:
        made = getattr(self, "made_describe", None)
        if made is not None:
            made.remove()


with description("a story map drawing read back in a session") as self:
    with before.all:
        self.made = SPEC_FOLDERS.since()
        project = _project({".context/story-map.md": _STORY_MAP})
        self.fidelity = _fidelity_in(project, "story_map")
        drawn = self.fidelity.render_files("drawio", [".context/story-map.md"], "markdown").content
        (project / ".context" / "story-map.drawio").write_text(drawn, encoding="utf-8")
        self.request = RenderRequest.from_files(self.fidelity, "markdown", [".context/story-map.drawio"], "drawio")
        self.markdown = self.request.render().content

    with after.all:
        made = getattr(self, "made", None)
        if made is not None:
            made.remove()

    # Exploratory testing, Prism-3 (card fff549acdb7c): the graph reads a map from its markdown when its drawing sits
    # beside it, so a drawing drawn from the graph lost every card a person renamed or dragged in it.
    with it("should read the drawing itself, which the graph reads from the markdown beside it"):
        expect(self.request.drawn).to(equal(None))

    with it("should write back every story the drawing holds"):
        for story in ("Add Book To Cart", "Change Cart Line Quantity", "Submit Order"):
            expect(self.markdown).to(contain(story))

    with it("should write the map back as the markdown the drawing keeps"):
        expect(self.markdown).to(contain("# Story Map — Bookshop"))
