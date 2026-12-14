"""Each practice names the files a full read of it reads (``PracticeReading.candidate_files``), so a graph's manifest can
key every one of them by its content hash: the documents a practice keeps in a ``.context`` folder among them, which a
scan of code never enters, and never a file in a folder no read enters, or the saved graph itself."""

import shutil
from pathlib import Path

from expects import be_empty, contain, equal, expect
from mamba import after, before, context, description, it

import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
import cdd_guidance.patterns  # noqa: F401 - registers the patterns with the graph's overlays
from harness.graph.graph import Graph
from harness.graph.pattern_overlays import PatternOverlays
from harness.graph.practice_reading import PracticeReading
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_FILES = {
    "src/cart.py": "class Cart:\n    pass\n",
    "src/cart_spec.py": "with description('a cart'):\n    pass\n",
    "src/.context/module-context.md": "# src\n",
    "src/.context/graph-model.md": "# Graph model\n",
    "shop/.context/bounded-context.md": "# Shop\n",
    ".context/domain-model.md": "# Domain model\n",
    ".context/story-map.md": "# Story map\n",
    ".context/config.json": "{}\n",
    ".context/graph.json": "{}\n",
    "story_tests/order/place_order_story.test.py": "# Story: Place order\n",
    "ux/.context/ux.json": "{}\n",
    "shop/ux.json": "{}\n",
    "ux/.context/ux-map.drawio": "<mxfile/>\n",
    "node_modules/lib/index.js": "module.exports = {};\n",
    ".sessions/work/graph.json": "{}\n",
}


def _project() -> Path:
    root = Path(SPEC_FOLDERS.made())
    for name, text in _FILES.items():
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    return root


def _listed(files: list[Path], root: Path) -> list[str]:
    return [path.relative_to(root.resolve()).as_posix() for path in files]


with description("a practice's candidate files"):
    with before.all:
        self.root = _project()
        self.graph = Graph()

        def candidates(key: str, root: Path = self.root) -> list[str]:
            return _listed(self.graph.practices.named(key).reading.candidate_files(root), self.root)

        self.candidates = candidates

    with after.all:
        shutil.rmtree(self.root, ignore_errors=True)

    with context("of a practice that reads no files"):
        with it("should name none"):
            expect(PracticeReading(self.graph.practices.named("stories")).candidate_files(self.root)).to(be_empty)

    with context("of Clean Engineering"):
        with before.all:
            self.listed = self.candidates("clean_engineering")

        with it("should name each code file"):
            expect(self.listed).to(contain("src/cart.py"))

        with it("should name each class model document in a .context"):
            expect(self.listed).to(contain("src/.context/graph-model.md"))

        with it("should name each module card, whose words are facts of its module"):
            expect(self.listed).to(contain("src/.context/module-context.md"))

        with it("should name the project's config, which chooses its code measures and limits"):
            expect(self.listed).to(contain(".context/config.json"))

        with it("should name each bounded context's document, whose presence is a fact of its module"):
            expect(self.listed).to(contain("shop/.context/bounded-context.md"))

        # Defect #127: a render of a story map or a bounded-context map refreshed a document Clean Engineering named but
        # never reads, and the refresh linked all its code again.
        with it("should name no other document in a .context, such as a story map, which it never reads"):
            expect(self.listed).not_to(contain(".context/story-map.md"))

    with context("of DDD"):
        with before.all:
            self.listed = self.candidates("ddd")

        with it("should name each bounded context's document"):
            expect(self.listed).to(contain("shop/.context/bounded-context.md"))

        with it("should name each domain model document"):
            expect(self.listed).to(contain(".context/domain-model.md"))

    with context("of Stories"):
        with before.all:
            self.listed = self.candidates("stories")

        with it("should name the story map"):
            expect(self.listed).to(contain(".context/story-map.md"))

        with it("should name each story test"):
            expect(self.listed).to(contain("story_tests/order/place_order_story.test.py"))

        with context("read from the project's .context"):
            with it("should name each story test in the story_tests beside it"):
                expect(self.candidates("stories", self.root / ".context")).to(contain("story_tests/order/place_order_story.test.py"))

    # UX's current format is the UX map, ux.json (CDR 0006): a drawing of it is a render format, never read.
    with context("of UX"):
        with before.all:
            self.listed = self.candidates("ux")

        with it("should name each UX map, in a .context or not"):
            expect(self.listed).to(contain("ux/.context/ux.json", "shop/ux.json"))

        with it("should name no drawing, which is only rendered from the graph"):
            expect(self.listed).not_to(contain("ux/.context/ux-map.drawio"))

    with context("of BDD"):
        with it("should name each spec"):
            expect(self.candidates("bdd")).to(contain("src/cart_spec.py"))

    with context("of every practice"):
        with before.all:
            keys = ("stories", "clean_engineering", "ddd", "ux", "bdd")
            self.every = sorted({name for key in keys for name in self.candidates(key)})

        with it("should name no file in a folder no read enters"):
            expect([name for name in self.every if name.startswith(("node_modules/", ".sessions/"))]).to(be_empty)

        with it("should never name the graph saved in a .context"):
            expect(self.every).not_to(contain(".context/graph.json"))


with description("a pattern overlay's candidate files"):
    with before.all:
        self.root = _project()

    with after.all:
        shutil.rmtree(self.root, ignore_errors=True)

    with context("of a pattern that reads every file of the working copy"):
        with it("should name every file a scan of the working copy lists"):
            overlay = PatternOverlays(["lern_domain_driven"]).patterns[0].graph_overlay
            expect(_listed(overlay.candidate_files(self.root), self.root)).to(equal(["shop/ux.json", "src/cart.py", "src/cart_spec.py", "story_tests/order/place_order_story.test.py"]))

    with context("of the TDD supplement, which reads each file of test code"):
        with it("should name each file in a language test code is written in"):
            bdd = Graph().practices.named("bdd")
            overlay = next(overlay for overlay in PatternOverlays().supplement_overlays_of([bdd]) if overlay.name == "tdd")
            expect(_listed(overlay.candidate_files(self.root), self.root)).to(equal(["src/cart.py", "src/cart_spec.py", "story_tests/order/place_order_story.test.py"]))

    with context("of a pattern that only adds rules"):
        with it("should name none"):
            overlay = PatternOverlays(["cdd_claude_mod"]).patterns[0].graph_overlay
            expect(overlay.candidate_files(self.root)).to(be_empty)
