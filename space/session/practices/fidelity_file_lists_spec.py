"""The files a fidelity lists in a session, by the fidelity the session's knowledge graph placed each file at from the
nodes it read there: a BDD spec whose examples have no bodies is listed at behavior, and one with bodies at
development, though the patterns both fidelities declare name every spec. A file the graph has not read is listed by
the pattern its fidelity declares, so no file a fidelity writes is left out before the graph reads it."""

import shutil
from pathlib import Path

from expects import equal, expect
from mamba import after, before, context, description, it

import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
import cdd_guidance.actions  # noqa: F401 - registers the actions with the action catalogue
from space.session import Sessions
from space.session.files.file_manager import FileEntry
from space.session.practices.guidance_selection import FormatGroup
from space.session.spec_support.throwaway_project import ExampleHome
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_SIGNATURES = 'from mamba import description, it\n\nwith description("a basket"):\n    with it("should total its lines"):\n        # BDD: SIGNATURE\n        pass\n'
_BODIES = 'from expects import equal, expect\nfrom mamba import description, it\n\nwith description("a shelf"):\n    with it("should count its books"):\n        expect(1).to(equal(1))\n'


def _listed(session, fidelity: str) -> list[str]:
    """The files the BDD fidelity lists in session that are there, by their path from the project."""
    written = session.practices["bdd"].guidance.fidelities[fidelity].session_output.written
    return sorted(entry.path.replace("\\", "/") for entries in written.files().values() for entry in entries if entry.exists)


def _holds(session, fidelity: str, file: Path) -> bool:
    """Whether the BDD fidelity holds file in session, as a page that lists files by fidelity asks."""
    return session.practices["bdd"].guidance.fidelities[fidelity].session_output.written.holds(file)


with description("the specs a BDD fidelity lists in a session working in a folder of its own") as self:
    with before.all:
        self.home = ExampleHome()
        self.repo = Path(SPEC_FOLDERS.made(prefix="fidelity-file-lists-")).resolve()
        (self.repo / ".git").mkdir()
        work = self.repo / "work"
        (work / "shop").mkdir(parents=True)
        (work / "shop" / "basket_spec.py").write_text(_SIGNATURES, encoding="utf-8")
        (work / "shop" / "shelf_spec.py").write_text(_BODIES, encoding="utf-8")
        Sessions(self.repo).switch("alpha", work, create=True)
        self.session = Sessions(self.repo).current()
        self.before_read = {fidelity: _listed(self.session, fidelity) for fidelity in ("behavior", "development")}
        graph = self.session.graph
        graph.load_files(str(work), ["bdd"], ["."])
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
        self.repo = Path(SPEC_FOLDERS.made(prefix="fidelity-file-lists-below-")).resolve()
        (self.repo / ".git").mkdir()
        work = self.repo / "work"
        (work / "shop").mkdir(parents=True)
        (work / "shop" / "basket_spec.py").write_text(_SIGNATURES, encoding="utf-8")
        (work / "shop" / "shelf_spec.py").write_text(_BODIES, encoding="utf-8")
        Sessions(self.repo).switch("alpha", work, create=True)
        self.session = Sessions(self.repo).current()
        self.session.graph.load_files(str(work), ["bdd"], [str(work / "shop")])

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
        self.repo = Path(SPEC_FOLDERS.made(prefix="fidelity-file-lists-once-")).resolve()
        (self.repo / ".git").mkdir()
        work = self.repo / "work"
        story_test = work / "story_tests" / "fill-cart" / "add-books" / "add_book_to_cart_story.test.md"
        story_test.parent.mkdir(parents=True)
        story_test.write_text("# Add Book To Cart\n\n## Scenario: Add a book\n\nGiven a cart\nWhen the shopper adds a book\nThen the cart holds it\n", encoding="utf-8")
        Sessions(self.repo).switch("alpha", work, create=True)
        written = Sessions(self.repo).current().practices["stories"].guidance.fidelities["scenarios"].session_output.written
        self.markdown = [entry.path.replace("\\", "/") for entry in written.files()["markdown"]]

    with after.all:
        shutil.rmtree(self.repo, ignore_errors=True)
        self.home.close()

    with context("with a story test that two of its declared markdown patterns find"):
        with it("should list the story test once"):
            expect(self.markdown).to(equal(["work/story_tests/fill-cart/add-books/add_book_to_cart_story.test.md"]))


# A fidelity's files are listed in the formats that fidelity chose, as its chips show them, whatever the other
# fidelities of the stage chose: a group counts as chosen on the chat bar only while every fidelity offering it chose
# it, and UX IA in Discovery chooses neither markdown nor a diagram (Ledger-1, card b3baca601096).
with description("the story map files a Discovery session lists while its other fidelities chose other formats") as self:
    with before.all:
        self.home = ExampleHome()
        self.repo = Path(SPEC_FOLDERS.made(prefix="fidelity-file-lists-formats-")).resolve()
        (self.repo / ".git").mkdir()
        work = self.repo / "work"
        work.mkdir()
        Sessions(self.repo).switch("alpha", work, create=True)
        session = Sessions(self.repo).current()
        session.guidance.toggle("stage", "discovery")
        story_map = session.practices["stories"].guidance.fidelities["story_map"]
        for group in FormatGroup.every([story_map]):
            if group.label == "diagram":
                group.choose(True)

        def listed() -> dict[str, tuple[bool, list[str]]]:
            listing = session.guidance.listing(["stories-story-map"])
            entries = {format: listing.of_fidelity("stories-story-map", FileEntry(f".context/story-map.{extension}", True)) for format, extension in (("markdown", "md"), ("drawio", "drawio"))}
            return {format: (entry.is_listed, entry.hidden_by_formats) for format, entry in entries.items()}

        self.chosen = listed()
        story_map.session_output.choose_formats(["markdown"], False)
        self.markdown_left_out = listed()

    with after.all:
        shutil.rmtree(self.repo, ignore_errors=True)
        self.home.close()

    with context("with markdown and the diagram chosen for the story map"):
        with it("should list the story map's markdown and its draw.io file"):
            expect(self.chosen).to(equal({"markdown": (True, []), "drawio": (True, [])}))

    with context("with markdown then left out for the story map alone"):
        with it("should list its draw.io file still and say the diagram chosen leaves out its markdown"):
            expect(self.markdown_left_out).to(equal({"markdown": (False, ["diagram"]), "drawio": (True, [])}))


# Found while working card d774c781981d: generate_spec's "two fidelities TDD supplements" ran for minutes. A code fidelity
# rooted at the repository's top named its root "" from the top, so its search pattern began "/**/", which a search
# reads as the top of the drive, and walked the whole disk from there.
with description("the code a fidelity that writes a folder for each module lists in a session working at the repository's top") as self:
    with before.all:
        self.home = ExampleHome()
        self.repo = Path(SPEC_FOLDERS.made(prefix="fidelity-file-lists-")).resolve()
        (self.repo / ".git").mkdir()
        (self.repo / "shop").mkdir()
        (self.repo / "shop" / "basket.py").write_text("class Basket:\n    pass\n", encoding="utf-8")
        # The sessions a call finds, serving one answer as a call does: sessions made anew read the session's record
        # from its file for every fact a fidelity's files are found by, 400 times for one listing.
        sessions = self.home.sessions(self.repo)
        sessions.switch("alpha", self.repo, create=True)
        self.session = sessions.current()

    with after.all:
        shutil.rmtree(self.repo, ignore_errors=True)
        self.home.close()

    with it("should search for it under the repository, never from the top of the drive"):
        from unittest.mock import patch

        from space.session.files.session_files import SessionFiles

        searched = []
        original = SessionFiles.find_each
        with patch.object(SessionFiles, "find_each", lambda files, patterns: searched.extend(patterns := list(patterns)) or original(files, patterns)):
            self.session.practices["ddd"].guidance.fidelities["tactics"].session_output.written.files()
        expect([pattern for pattern in searched if pattern.startswith("/")]).to(equal([]))
