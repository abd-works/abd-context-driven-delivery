"""The LERN overlay's links from story test files to the story map, proven through the graph a validate run loads: a
story test file belongs to the epic whose folder holds it, and a Playwright spec drives the story whose scenarios file
sits in the spec's own folder; neither is ever found by matching a name."""

import shutil
from pathlib import Path

from expects import equal, expect
from mamba import after, before, description, it

from harness.graph.graph import Graph
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_STORY_MAP = "# (E) checkout\n## (S) Customer --> Browse Book List\n## (S) Customer --> Find Book\n"
_SCENARIOS = "# Story: Browse Book List\n\n#### Scenario: List every book\n\n*When* the Customer opens the book list\n"
# The spec's describe names another story than the one whose scenarios file sits beside it.
_SCREEN_STORY = "import { test } from '@playwright/test'\ntest.describe('Find Book', () => {})\n"


def _write(root: Path, files: dict) -> None:
    for relative, text in files.items():
        (root / relative).parent.mkdir(parents=True, exist_ok=True)
        (root / relative).write_text(text, encoding="utf-8")


with description("the LERN overlay's story test files on the graph") as self:
    with before.all:
        self.root = Path(SPEC_FOLDERS.made(prefix="lern-overlay-")).resolve()
        _write(self.root, {
            ".context/story-map.md": _STORY_MAP,
            "story_tests/books/browse-book-list/browse_book_list_story.test.md": _SCENARIOS,
            "story_tests/books/browse-book-list/browse_book_list.story.ui.spec.ts": _SCREEN_STORY,
            "e2e/checkout/checkout.story.ui.spec.ts": "import { test } from '@playwright/test'\n",
        })
        self.graph = Graph()
        roots = {name: str(self.root) for name in ("stories", "ddd")}
        self.graph.load_working_copy(str(self.root), roots, database=str(self.root), overlays=["lern_domain_driven"], force=True)
        self.stories = self.graph.practices.named("stories").reading.in_graph

    with after.all:
        shutil.rmtree(self.root, ignore_errors=True)

    with it("should record the screen story of the story whose scenarios file sits in the spec's folder, never the story its describe names"):
        driven = {story.name: story.get_fact("has_screen_story") for story in self.stories.nodes("Story") if story.name in ("Browse Book List", "Find Book")}
        expect(driven).to(equal({"Browse Book List": True, "Find Book": False}))

    with it("should never give a story test file the epic its folder is named as, when that epic's folder does not hold it"):
        spec = next(node for node in self.stories.nodes("PlaywrightSpec") if node.source.file.startswith("e2e/checkout/"))
        map_epic = next(node for node in self.stories.nodes("Epic") if node.source.file == ".context/story-map.md")
        expect(self.graph.edges.direct_parent(spec)).not_to(equal(map_epic))
