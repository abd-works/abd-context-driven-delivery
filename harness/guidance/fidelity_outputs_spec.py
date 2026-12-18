"""BDD spec — the outputs each fidelity declares in its practice markdown."""
from pathlib import Path

from expects import be_empty, equal, expect
from mamba import before, context, description, it

from harness.installation.repository_toolsets import RepositoryToolsets

RepositoryToolsets(Path(__file__).resolve().parents[2]).ensure_import_path()

from cdd_guidance.practices.bdd.bdd import Bdd  # noqa: E402
from cdd_guidance.practices.clean_engineering.clean_engineering import CleanEngineering  # noqa: E402
from cdd_guidance.practices.ddd.ddd import Ddd  # noqa: E402
from cdd_guidance.practices.stories.stories import Stories  # noqa: E402
from cdd_guidance.practices.ux.ux import Ux  # noqa: E402


def writes_files_of_its_own(fidelity) -> bool:
    """Whether the fidelity holds Guidance or Rules of its own and names no fidelities it writes through. One with only an
    Overview, which describes it, such as BDD's hardening, is still to be written; one that writes only through the node
    tools of other fidelities, as Stories' hardening says it does, has no files of its own to declare."""
    return not fidelity.writes_through and bool(fidelity.guidance or fidelity.rules.prose.strip())


with description("a fidelity's declared outputs") as self:
    with context("with the story map loaded from its practice"):
        with before.each:
            self.outputs = Stories().fidelities["story_map"].outputs

        with it("should name the file for each format"):
            expect(self.outputs).to(equal({
                "markdown": ".context/story-map.md", "drawio": ".context/story-map.drawio",
                "claude_artifact": ".context/story-map.whiteboard",
                "thin_slice": [".context/thin-slice.md", ".context/thin-slice.drawio", ".context/thin-slice.whiteboard"],
            }))

    with context("with a fidelity that writes several files for one format"):
        with before.each:
            self.outputs = Stories().fidelities["acceptance_tests"].outputs

        with it("should list a story's one story test first, for a story under a sub-epic and one directly under an epic"):
            expect(self.outputs["python"][:2]).to(equal([
                "story_tests/{epic}/{sub-epic}/{story}/{story_snake}_story.test.py",
                "story_tests/{epic}/{story}/{story_snake}_story.test.py",
            ]))

        with it("should list the examples files and the step library next"):
            expect(self.outputs["python"][2:4]).to(equal(["{module}/{concept}_examples.py", "story_tests/**/story_test.py"]))

        # Some sub-epics and epics still hold a shared, domain and server tier file; they stay declared, last, so the
        # graph keeps reading their scenarios until each is moved into one story test per story.
        with it("should list the shared, domain and server tier files last, read until they are moved"):
            expect([path.rsplit("/", 1)[-1] for path in self.outputs["python"][4:]]).to(equal([
                "{sub_epic_slug}.story.shared.py", "{sub_epic_slug}.story.domain.spec.py", "{sub_epic_slug}.story.server.spec.py",
                "{epic_slug}.story.shared.py", "{epic_slug}.story.domain.spec.py", "{epic_slug}.story.server.spec.py",
            ]))

    with context("with every practice loaded"):
        with before.each:
            self.practices = [Stories(), Ddd(), Ux(), CleanEngineering(), Bdd()]

        # A fidelity with no Guidance and no Rules of its own, such as BDD's hardening, which holds only the Overview that
        # describes it, is held empty until the person writes it, so it declares no outputs yet; a fidelity that says
        # which fidelities it writes through (writes_through) declares none at all.
        with it("should leave no written fidelity without declared outputs"):
            missing = [
                f"{type(practice).__name__}.{name}"
                for practice in self.practices
                for name, fidelity in practice.fidelities.entries.items()
                if writes_files_of_its_own(fidelity) and not fidelity.outputs
            ]
            expect(missing).to(be_empty)

        with it("should excuse from declaring outputs only Stories' hardening, which names the fidelities it writes through"):
            excused = [
                f"{type(practice).__name__}.{name}: {', '.join(fidelity.writes_through)}"
                for practice in self.practices
                for name, fidelity in practice.fidelities.entries.items()
                if fidelity.writes_through
            ]
            expect(excused).to(equal(["Stories.hardening: scenarios, acceptance_tests"]))

        with it("should leave every fidelity without a root folder"):
            rooted = [
                f"{type(practice).__name__}.{name}"
                for practice in self.practices
                for name, fidelity in practice.fidelities.entries.items()
                if "root" in fidelity.outputs
            ]
            expect(rooted).to(be_empty)

        with it("should keep every markdown, drawio and whiteboard output in a .context folder or a scenario file in story_tests"):
            # A Claude artifact drawn as the Claude Design canvas is kept in its own versions, under design-canvas.
            outside = [
                f"{type(practice).__name__}.{name}.{label}"
                for practice in self.practices
                for name, fidelity in practice.fidelities.entries.items()
                for label, paths in fidelity.outputs.items()
                for path in ([paths] if isinstance(paths, str) else paths)
                if (label in ("markdown", "drawio", "realization") or path.endswith(".whiteboard")) and ".context/" not in path and not path.startswith("story_tests/")
            ]
            expect(outside).to(be_empty)

        # The person, 2026-11-20: "yes diagram is both drawio and whiteboard".
        with it("should write a Claude artifact beside the drawing in every fidelity that writes a drawing, so the diagram chip chooses both"):
            alone = [
                f"{type(practice).__name__}.{name}"
                for practice in self.practices
                for name, fidelity in practice.fidelities.entries.items()
                if ("drawio" in fidelity.outputs) != ("claude_artifact" in fidelity.outputs)
            ]
            expect(alone).to(be_empty)

        # r3-gizmo-05: UX front_end_code's own format was html, which it does not write, and neither format it
        # writes had an adapter, so a person was offered formats nothing renders to or from.
        with it("should make every fidelity's own format one of its outputs"):
            strays = [
                f"{type(practice).__name__}.{name}: {fidelity.own_format}"
                for practice in self.practices
                for name, fidelity in practice.fidelities.entries.items()
                if fidelity.own_format and fidelity.own_format.name not in fidelity.outputs
            ]
            expect(strays).to(be_empty)

        with it("should give each format a fidelity writes an adapter that reads and writes it"):
            lacking = [
                f"{type(practice).__name__}.{name}: {gap}"
                for practice in self.practices
                for name, fidelity in practice.fidelities.entries.items()
                for gap in fidelity.formats.lacking(fidelity.declared)
            ]
            expect(lacking).to(be_empty)

        with it("should give every written specification and implementation fidelity a code format"):
            without_code = [
                f"{type(practice).__name__}.{name}"
                for practice in self.practices
                for name, fidelity in practice.fidelities.entries.items()
                if fidelity.stage != "discovery" and writes_files_of_its_own(fidelity)
                and not set(fidelity.outputs) & {"python", "typescript", "html"}
            ]
            expect(without_code).to(be_empty)

    with context("with a mockup and the front end it becomes"):
        with before.each:
            self.ux = Ux()

        with it("should write mockups as html beside the front end's code"):
            expect(self.ux.fidelities["mockup"].outputs["html"]).to(equal("{epic}/{screen}.html"))

        with it("should draw the mockup's drawing in the epic's .context"):
            expect(self.ux.fidelities["mockup"].outputs["drawio"]).to(equal("{epic}/.context/{screen}.drawio"))

        # Card 1e68931ade02: the drawing paths named their file {name} while the page's named it {screen}, so no part of
        # a page's path filled the drawing's, and a render of the page saved its drawing beside the page instead.
        with it("should place the drawing of a mockup page in its epic's .context, under the page's name"):
            declared = self.ux.fidelities["mockup"].declared
            expect(declared.file_beside("bookshop/buy-a-book.html", "drawio")).to(equal("bookshop/.context/buy-a-book.drawio"))

        with it("should also offer the mockup as a Claude artifact, the Claude Design canvas, each version's canvas.json in its root"):
            expect(self.ux.fidelities["mockup"].outputs["claude_artifact"]).to(equal("design-canvas/{version}/project/canvas.json"))
