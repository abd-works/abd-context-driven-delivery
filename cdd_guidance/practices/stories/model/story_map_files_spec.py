"""Where story maps and story files sit: one locator walks a folder for both, entering the folders documents are kept
in and none a scan never enters, so the map search and the story-file search find the same files."""

from pathlib import Path

from expects import contain, equal, expect
from mamba import after, before, context, description, it

from cdd_guidance.practices.stories.model import story_map_files
from cdd_guidance.practices.stories.model.story_map_files import ScenariosTemplateWithoutSettings, StoryMapFiles, is_screen_spec_file, scenarios_front_matter
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_MAP = "# Story Map\n"
_STORY = "# Submit Order\n"


def _write(root: Path, relative: str, text: str) -> None:
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def _refusal() -> str:
    """What scenarios_front_matter refuses with, as its failure says it; empty when it answers."""
    try:
        scenarios_front_matter()
    except ScenariosTemplateWithoutSettings as refused:
        return str(refused)
    return ""


def _named(root: Path, paths: list) -> list:
    return [path.relative_to(root.resolve()).as_posix() for path in paths]


with description("the story files of a folder"):
    with before.each:
        self.folder = SPEC_FOLDERS.temporary()
        self.root = Path(self.folder.name)
        _write(self.root, "shop/.context/story-map.md", _MAP)
        _write(self.root, "node_modules/kit/story-map.md", _MAP)
        _write(self.root, ".venv/lib/story-map.md", _MAP)
        _write(self.root, "shop/tests/place-order/submit_order_story.test.md", _STORY)
        _write(self.root, "node_modules/kit/tests/vendored_story.test.md", _STORY)

    with after.each:
        self.folder.cleanup()

    with it("should find a story map kept in a folder's .context"):
        expect(_named(self.root, StoryMapFiles(self.root).markdown_below())).to(equal(["shop/.context/story-map.md"]))

    with it("should find each story's own scenarios file, outside the folders a scan never enters"):
        expect(_named(self.root, StoryMapFiles(self.root).scenario_files_below())).to(
            equal(["shop/tests/place-order/submit_order_story.test.md"])
        )


with description("the thin slicing of a folder"):
    with before.each:
        self.folder = SPEC_FOLDERS.temporary()
        self.root = Path(self.folder.name)

    with after.each:
        self.folder.cleanup()

    with context("that sits only in a folder a scan never enters"):
        with before.each:
            _write(self.root, "node_modules/kit/thin-slicing.md", _MAP)
            _write(self.root, ".venv/lib/thin-slicing.md", _MAP)

        with it("should find none"):
            expect(StoryMapFiles(self.root).thin_slicing()).to(equal(None))

    with context("that is kept in a folder's .context"):
        with before.each:
            _write(self.root, "node_modules/kit/thin-slicing.md", _MAP)
            _write(self.root, "shop/.context/thin-slicing.md", _MAP)

        with it("should find the one in .context"):
            expect(_named(self.root, [StoryMapFiles(self.root).thin_slicing()])).to(equal(["shop/.context/thin-slicing.md"]))

    with context("that sits beside the map and below it"):
        with before.each:
            _write(self.root, "thin-slicing.md", _MAP)
            _write(self.root, "shop/thin-slicing.md", _MAP)

        with it("should find the one in the folder itself"):
            expect(_named(self.root, [StoryMapFiles(self.root).thin_slicing()])).to(equal(["thin-slicing.md"]))


with description("the nearest story map of a folder"):
    with before.each:
        self.folder = SPEC_FOLDERS.temporary()
        self.root = Path(self.folder.name)
        _write(self.root, "story-map.md", _MAP)
        (self.root / "project" / "tests" / "place-order").mkdir(parents=True)

    with after.each:
        self.folder.cleanup()

    with context("with no story map in the project the search stops at"):
        with it("should find none above the project"):
            files = StoryMapFiles(self.root / "project" / "tests" / "place-order", top=self.root / "project")
            expect(files.nearest()).to(equal(None))

    with context("with a story map in the project"):
        with before.each:
            _write(self.root, "project/.context/story-map.md", _MAP)

        with it("should find the project's map"):
            files = StoryMapFiles(self.root / "project" / "tests" / "place-order", top=self.root / "project")
            expect(_named(self.root, [files.nearest()])).to(equal(["project/.context/story-map.md"]))

    with context("with a story map drawn in draw.io alone in the project"):
        with before.each:
            _write(self.root, "project/.context/story-map.drawio", "<mxfile></mxfile>")

        with it("should find none, since a drawing is a render format the graph reads no story map from"):
            files = StoryMapFiles(self.root / "project" / "tests" / "place-order", top=self.root / "project")
            expect(files.nearest()).to(equal(None))

    with context("with a story map in markdown and its drawing in the project"):
        with before.each:
            _write(self.root, "project/.context/story-map.drawio", "<mxfile></mxfile>")
            _write(self.root, "project/.context/story-map.md", _MAP)

        with it("should find the markdown"):
            files = StoryMapFiles(self.root / "project" / "tests" / "place-order", top=self.root / "project")
            expect(_named(self.root, [files.nearest()])).to(equal(["project/.context/story-map.md"]))

    with context("with no top named and a story map above a folder that sits in no git checkout"):
        with before.each:
            _write(self.root, ".context/story-map.md", _MAP)
            (self.root / "loose").mkdir()

        with it("should search the folder alone, not the folders above it"):
            expect(StoryMapFiles(self.root / "loose").nearest()).to(equal(None))

    with context("with no top named and a story map at the root of the git checkout the folder sits in"):
        with before.each:
            _write(self.root, "checkout/.context/story-map.md", _MAP)
            (self.root / "checkout" / ".git").mkdir()
            (self.root / "checkout" / "work").mkdir()

        with it("should find the checkout's map"):
            found = StoryMapFiles(self.root / "checkout" / "work").nearest()
            expect(_named(self.root, [found])).to(equal(["checkout/.context/story-map.md"]))

    with context("that is not there yet, as a ticket's worktree before it is opened"):
        with it("should find none"):
            expect(StoryMapFiles(self.root / "gift-cards", top=self.root / "gift-cards").nearest()).to(equal(None))


with description("the story files of a project's .context"):
    with before.each:
        self.folder = SPEC_FOLDERS.temporary()
        self.root = Path(self.folder.name)
        _write(self.root, ".context/story-map.md", _MAP)
        _write(self.root, "story_tests/manage-orders/place-order/submit_order_story.test.md", _STORY)

    with after.each:
        self.folder.cleanup()

    with context("with the map's scenarios in story_tests beside it"):
        with it("should read the scenarios from there"):
            expect(_named(self.root, StoryMapFiles(self.root / ".context").scenario_files_below())).to(
                equal(["story_tests/manage-orders/place-order/submit_order_story.test.md"])
            )

    with context("for a folder that is not a .context"):
        with it("should not reach the story_tests beside it"):
            _write(self.root, "shop/notes.md", _MAP)
            expect(StoryMapFiles(self.root / "shop").scenario_files_below()).to(equal([]))


with description("the settings a story's first scenarios file opens with"):
    with before.each:
        self.folder = SPEC_FOLDERS.temporary()
        self.template = Path(self.folder.name) / "templates" / "md" / "scenarios.md"
        self.shipped = story_map_files._SCENARIOS_TEMPLATE
        story_map_files._SCENARIOS_TEMPLATE = self.template

    with after.each:
        story_map_files._SCENARIOS_TEMPLATE = self.shipped
        self.folder.cleanup()

    with context("with the scenarios template"):
        with it("should open with the template's settings between their --- lines"):
            _write(self.template.parent, self.template.name, "---\nfidelity: scenarios\n---\n# Story\n")
            expect(scenarios_front_matter()).to(equal("---\nfidelity: scenarios\n---"))

    with context("with the scenarios template not there"):
        with it("should refuse, naming the template's path"):
            expect(_refusal()).to(contain(str(self.template)))

    with context("with a scenarios template that opens with no settings"):
        with it("should refuse, naming the template's path"):
            _write(self.template.parent, self.template.name, "# Story\n")
            expect(_refusal()).to(contain(str(self.template)))


with description("a story test file's name"):
    with context("ending in a screen spec stem and an extension"):
        with it("should name a story test that drives a screen, in a browser or on the page's own components"):
            expect([is_screen_spec_file(name) for name in ("shop/orders.story.ui.spec.ts", "shop/place-order.story.ui.test.tsx", "shop\\pay.story.ui.test.js")]).to(equal([True, True, True]))

    with context("holding a screen spec stem before more of its name"):
        with it("should name no story test that drives a screen"):
            expect([is_screen_spec_file(name) for name in ("shop/orders.story.ui.spec.ts.bak", "shop/place-order.story.ui.test.helpers.ts", "shop/place-order.story.ui.testing.tsx")]).to(equal([False, False, False]))
