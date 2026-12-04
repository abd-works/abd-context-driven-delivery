"""The files a fidelity lists in a session, by the fidelity the session's knowledge graph placed each file at from the
nodes it read there: a BDD spec whose examples have no bodies is listed at behavior, and one with bodies at
development, though the patterns both fidelities declare name every spec. A file the graph has not read is listed by
the pattern its fidelity declares, so no file a fidelity writes is left out before the graph reads it."""

import shutil
import tempfile
from pathlib import Path

from expects import equal, expect
from mamba import after, before, context, description, it

import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
import cdd_guidance.actions  # noqa: F401 - registers the actions with the action catalogue
from space.session import Sessions
from space.session.spec_support.throwaway_project import ExampleHome

_SIGNATURES = 'from mamba import description, it\n\nwith description("a basket"):\n    with it("should total its lines"):\n        # BDD: SIGNATURE\n        pass\n'
_BODIES = 'from expects import equal, expect\nfrom mamba import description, it\n\nwith description("a shelf"):\n    with it("should count its books"):\n        expect(1).to(equal(1))\n'


def _listed(session, fidelity: str) -> list[str]:
    """The files the BDD fidelity lists in session that are there, by their path from the project."""
    written = session.practice("bdd").fidelities[fidelity].session_output.written
    return sorted(entry.path.replace("\\", "/") for entries in written.files().values() for entry in entries if entry.exists)


def _holds(session, fidelity: str, file: Path) -> bool:
    """Whether the BDD fidelity holds file in session, as a page that lists files by fidelity asks."""
    return session.practice("bdd").fidelities[fidelity].session_output.written.holds(file)


with description("the specs a BDD fidelity lists in a session working in a folder of its own") as self:
    with before.all:
        self.home = ExampleHome()
        self.repo = Path(tempfile.mkdtemp(prefix="fidelity-file-lists-")).resolve()
        (self.repo / ".git").mkdir()
        work = self.repo / "work"
        (work / "shop").mkdir(parents=True)
        (work / "shop" / "basket_spec.py").write_text(_SIGNATURES, encoding="utf-8")
        (work / "shop" / "shelf_spec.py").write_text(_BODIES, encoding="utf-8")
        Sessions(self.repo).switch("alpha", work, create=True)
        self.session = Sessions(self.repo).current()
        self.before_read = {fidelity: _listed(self.session, fidelity) for fidelity in ("behavior", "development")}
        graph = self.session.graph
        graph.load_working_copy(str(work), {"bdd": str(work)}, force=True)
        self.after_read = {fidelity: _listed(self.session, fidelity) for fidelity in ("behavior", "development")}
        shelf = work / "shop" / "shelf_spec.py"
        self.holding_shelf = {fidelity: _holds(self.session, fidelity, shelf) for fidelity in ("behavior", "development")}

    with after.all:
        shutil.rmtree(self.repo, ignore_errors=True)
        self.home.close()

    with context("that its graph has not read"):
        with it("should list every spec the behavior fidelity's patterns name"):
            expect(self.before_read["behavior"]).to(equal(["work/shop/basket_spec.py", "work/shop/shelf_spec.py"]))

    with context("that its graph has read"):
        with it("should list the spec with signatures alone at behavior"):
            expect(self.after_read["behavior"]).to(equal(["work/shop/basket_spec.py"]))

        with it("should list the spec with bodies at development"):
            expect(self.after_read["development"]).to(equal(["work/shop/shelf_spec.py"]))

        with it("should hold the spec with bodies at development, as a page that sorts files by fidelity asks"):
            expect(self.holding_shelf).to(equal({"behavior": False, "development": True}))


# A practice may read from a folder of its own below the graph's, as Stories reads a project's .context: the graph names
# each file the practice read from that folder, so its placement is worked out there.
with description("the specs a BDD fidelity lists in a session whose graph reads BDD from a folder below its own") as self:
    with before.all:
        self.home = ExampleHome()
        self.repo = Path(tempfile.mkdtemp(prefix="fidelity-file-lists-below-")).resolve()
        (self.repo / ".git").mkdir()
        work = self.repo / "work"
        (work / "shop").mkdir(parents=True)
        (work / "shop" / "basket_spec.py").write_text(_SIGNATURES, encoding="utf-8")
        (work / "shop" / "shelf_spec.py").write_text(_BODIES, encoding="utf-8")
        Sessions(self.repo).switch("alpha", work, create=True)
        self.session = Sessions(self.repo).current()
        self.session.graph.load_working_copy(str(work), {"bdd": str(work / "shop")}, force=True)

    with after.all:
        shutil.rmtree(self.repo, ignore_errors=True)
        self.home.close()

    with it("should list the spec with signatures alone at behavior"):
        expect(_listed(self.session, "behavior")).to(equal(["work/shop/basket_spec.py"]))

    with it("should list the spec with bodies at development"):
        expect(_listed(self.session, "development")).to(equal(["work/shop/shelf_spec.py"]))


# Two patterns a fidelity declares for one format can both find one file, as Stories' scenarios declare a story test
# both below a sub-epic and below an epic: the page lists that file once, as one tab.
with description("the story tests the Stories scenarios fidelity lists in a session") as self:
    with before.all:
        self.home = ExampleHome()
        self.repo = Path(tempfile.mkdtemp(prefix="fidelity-file-lists-once-")).resolve()
        (self.repo / ".git").mkdir()
        work = self.repo / "work"
        story_test = work / "story_tests" / "fill-cart" / "add-books" / "add_book_to_cart_story.test.md"
        story_test.parent.mkdir(parents=True)
        story_test.write_text("# Add Book To Cart\n\n## Scenario: Add a book\n\nGiven a cart\nWhen the shopper adds a book\nThen the cart holds it\n", encoding="utf-8")
        Sessions(self.repo).switch("alpha", work, create=True)
        written = Sessions(self.repo).current().practice("stories").fidelities["scenarios"].session_output.written
        self.markdown = [entry.path.replace("\\", "/") for entry in written.files()["markdown"]]

    with after.all:
        shutil.rmtree(self.repo, ignore_errors=True)
        self.home.close()

    with context("with a story test that two of its declared markdown patterns find"):
        with it("should list the story test once"):
            expect(self.markdown).to(equal(["work/story_tests/fill-cart/add-books/add_book_to_cart_story.test.md"]))
