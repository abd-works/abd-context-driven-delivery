"""BDD spec for where a practice and its fidelities write in a session, and the formats chosen for a fidelity. The
person (2026-12-14): "session now has a filter property remove all roots; and add that to the repo": the repository's
.context/config.json names the folder each practice writes in, and a session chooses none."""

import json
import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[3]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from expects import contain, equal, expect, raise_error
from mamba import after, before, context, description, it

from harness.installation.context_config import ContextConfig
from space.session.practices.practice_session_output import LastFormatLeftOut
from space.session.spec_support.refund_order_examples import REFUND_CODE, REFUND_POLICY, REFUND_STORIES, RefundOrderSession


def read_practices_once() -> None:
    """Read the practices' guidance before the first example, since the process reads it once and the example that came
    first would be timed with it, over the unit budget."""
    refund = RefundOrderSession()
    refund.output("stories", "story_map")
    refund.output("clean_engineering", "code").written.holds(refund.repo / REFUND_CODE / "notes.md")
    refund.close()


with description("where a practice writes in a session") as self:
    with before.all:
        read_practices_once()

    with before.each:
        self.refund = RefundOrderSession()
        self.stories = self.refund.session.practices["stories"]

    with after.each:
        self.refund.close()

    with context("with the repository's config naming the practice's folder"):
        with before.each:
            ContextConfig(self.refund.repo).update(practice_folders={"stories": REFUND_STORIES})

        with it("should write the practice's files under that folder"):
            expect(self.stories.folder.resolve()).to(equal((self.refund.repo / REFUND_STORIES).resolve()))

        with it("should write every fidelity's files under that folder"):
            expect({fidelity.name: self.refund.folders("stories", fidelity.name) for fidelity in self.stories.fidelities}).to(equal({fidelity.name: [REFUND_STORIES] for fidelity in self.stories.fidelities}))


with description("a practice's fidelities in a session") as self:
    with before.all:
        read_practices_once()
        self.refund = RefundOrderSession()
        self.stories = self.refund.session.practices["stories"]
        self.scenarios = next(fidelity for fidelity in self.stories.fidelities if fidelity.name == "scenarios")

    with after.all:
        self.refund.close()

    with it("should hold one fidelity for each fidelity of its guidance, in its order"):
        expect([fidelity.name for fidelity in self.stories.fidelities]).to(equal([fidelity.name for fidelity in self.stories.guidance.fidelities]))

    with it("should hold the same fidelity each time it is asked"):
        expect(self.stories.fidelities[0] is self.stories.fidelities[0]).to(equal(True))

    with it("should read its stage from its fidelity's guidance"):
        expect(self.scenarios.stage).to(equal(self.scenarios.fidelity.stage))

    with it("should hold its fidelity's own rules, not a copy"):
        expect(self.scenarios.rules is self.scenarios.fidelity.rules).to(equal(True))

    with context("with the repository's config naming no folder for the practice"):
        with it("should write the practice's files under its own default folder"):
            expect(self.stories.folder.resolve()).to(equal((self.refund.repo / self.stories.guidance.default_folder).resolve()))

    with context("whose session.json an older CDD wrote, keeping a root a person chose and a fidelity's roots"):
        with before.each:
            ContextConfig(self.refund.repo).update(practice_folders={"stories": REFUND_STORIES})
            record = json.loads(self.refund.session.session_file.read_text(encoding="utf-8"))
            record.setdefault("practices", {})["stories"] = {"root": REFUND_CODE, "fidelities": {"scenarios": {"roots": [REFUND_CODE]}}}
            self.refund.session.session_file.write_text(json.dumps(record), encoding="utf-8")
            self.refund.session.record.read_again()

        with it("should write where the repository's config says, not under the root the older file chose"):
            expect(self.refund.folders("stories", "scenarios")).to(equal([REFUND_STORIES]))


# Exploratory testing, widget-13 and widget-17: every format of a fidelity could be left out, and generate then wrote in
# none; and a format could be chosen for a fidelity of a practice turned off, which every action refuses to work on.
def _story_map_with(refund: RefundOrderSession, chosen: list[str], written: list[str]):
    """refund's story map with only the formats chosen chosen, and a file there only for each format of written, where
    the fidelity declares it."""
    story_map = refund.output("stories", "story_map")
    for format in chosen:
        story_map.choose_format(format, True)
    for format in [name for name in story_map.chosen_formats if name not in chosen]:
        story_map.choose_format(format, False)
    for format in ("markdown", "drawio", "claude_artifact"):
        file = refund.repo / story_map.written.output_paths()[format][0]
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text("# Story map\n" if format == "markdown" else "<mxfile/>", encoding="utf-8") if format in written else file.unlink(missing_ok=True)
    return story_map


# Card a4bd331c1230: Align and the guidance selection each decided with a test of their own whether a fidelity's
# formats are compared, so a master could be kept for a fidelity Align never compared, and the markdown made the master
# later drew over what the drawing held alone. Both now ask the fidelity: a file of one of the groups a render saves,
# the diagrams and the documents, there beside a file of the other, in one document.
with description("a fidelity's formats as format alignment compares them") as self:
    # One session for every example, each choosing its formats and writing its files again: a session costs about
    # 100 ms to open.
    with before.all:
        self.refund = RefundOrderSession()

    with after.all:
        self.refund.close()

    with context("with the drawing chosen alone, written"):
        with it("should compare nothing"):
            expect(_story_map_with(self.refund, ["drawio"], ["drawio"]).is_compared).to(equal(False))

    with context("with the markdown and the drawing chosen, both written"):
        with it("should compare them"):
            expect(_story_map_with(self.refund, ["markdown", "drawio"], ["markdown", "drawio"]).is_compared).to(equal(True))

    with context("with the markdown and the drawing chosen, only the drawing written"):
        with it("should compare nothing"):
            expect(_story_map_with(self.refund, ["markdown", "drawio"], ["drawio"]).is_compared).to(equal(False))

    with context("with the drawing and the whiteboard chosen, both written, which are of the one diagram group"):
        with it("should compare no file of one group with a file of another"):
            expect(_story_map_with(self.refund, ["drawio", "claude_artifact"], ["drawio", "claude_artifact"]).is_compared).to(equal(False))

    # A session an older CDD saved can keep a master for a fidelity written in one format; the Story UI's toggles and
    # the chips choose a second format through choose_format, and Align would then draw over what the first held alone.
    with context("with the drawing chosen alone and written, keeping the diagram as the master it was drawn from"):
        with it("should let go of that master once the markdown is chosen"):
            story_map = _story_map_with(self.refund, ["drawio"], ["drawio", "markdown"])
            story_map.record_drawn_from("diagram")
            expect(story_map.choose_format("markdown", True).drawn_from).to(equal(""))

    with context("with the markdown and the drawing chosen and written, keeping the diagram as the master it was drawn from"):
        with it("should keep that master once the whiteboard is chosen"):
            story_map = _story_map_with(self.refund, ["markdown", "drawio"], ["markdown", "drawio"])
            story_map.record_drawn_from("diagram")
            expect(story_map.choose_format("claude_artifact", True).drawn_from).to(equal("diagram"))


with description("a fidelity's chosen formats in a session") as self:
    # A session costs about 100 ms to open, so the contexts whose examples only read it share one, and each context whose
    # example changes a choice opens its own.
    with context("with one format chosen, left out"):
        with before.all:
            self.refund = RefundOrderSession()
            self.story_map = self.refund.output("stories", "story_map")

        with after.all:
            self.refund.close()

        with it("should be refused, naming the format and the fidelity"):
            expect(lambda: self.story_map.choose_format("markdown", False)).to(raise_error(LastFormatLeftOut, contain("markdown is the only format chosen for story_map")))

        with it("should keep the format chosen"):
            try:
                self.story_map.choose_format("markdown", False)
            except LastFormatLeftOut:
                pass
            expect(self.refund.output("stories", "story_map").chosen_formats).to(equal(["markdown"]))

    with context("with two formats chosen, one left out"):
        with before.each:
            self.refund = RefundOrderSession()
            self.story_map = self.refund.output("stories", "story_map")

        with after.each:
            self.refund.close()

        with it("should keep the other"):
            self.story_map.choose_format("drawio", True)
            expect(self.story_map.choose_format("markdown", False).chosen_formats).to(equal(["drawio"]))

    with context("with only the diagram formats chosen, the diagram group left out"):
        with before.all:
            self.refund = RefundOrderSession()
            self.story_map = self.refund.output("stories", "story_map")
            self.story_map.choose_format("drawio", True)
            self.story_map.choose_format("claude_artifact", True)
            self.story_map.choose_format("markdown", False)

        with after.all:
            self.refund.close()

        with it("should be refused, naming the formats"):
            expect(lambda: next(format for format in self.story_map.formats if format.name == "diagram").enable(False)).to(raise_error(LastFormatLeftOut, contain("drawio, claude_artifact")))

        with it("should keep every format of the group chosen"):
            try:
                next(format for format in self.story_map.formats if format.name == "diagram").enable(False)
            except LastFormatLeftOut:
                pass
            expect(self.refund.output("stories", "story_map").chosen_formats).to(equal(["drawio", "claude_artifact"]))

    # Reported 2026-11-25: switching a practice off changes only what the board and chat show; an action sent to the
    # agent still works on it, in the format it names, so the format is chosen for it as for any practice.
    with context("of a practice switched off"):
        with before.each:
            self.refund = RefundOrderSession()
            self.refund.session.practices["ux"].enable(False)
            self.ia = self.refund.output("ux", "ia")

        with after.each:
            self.refund.close()

        with it("should keep a format chosen for it in the session's record"):
            self.ia.choose_format("drawio", True)
            expect(self.refund.output("ux", "ia").fields.formats).to(contain("drawio"))


class _WatchedPath(Path):
    """A file whose real path is asked of the file system each time ``resolve`` runs, counted: on Windows each ask is a
    call to the operating system, which the Files app made for every file of every fidelity."""

    resolved: list[str] = []

    def resolve(self, strict: bool = False) -> Path:
        _WatchedPath.resolved.append(self.name)
        return Path(self).resolve(strict)


# Reported 2026-11-30: the Files app sat on "Filtering by the new selection" for minutes on pml-web, whose 2,748 files
# files_under_workpath asks each of 17 fidelities about; a fidelity writing code asked the file system for every file's real path
# before looking at its extension, so a markdown or JSON file under .sessions cost a call for each fidelity.
with description("a file a fidelity that writes a folder of code for each module holds") as self:
    with before.each:
        self.refund = RefundOrderSession()
        self.code = self.refund.output("clean_engineering", "code")
        _WatchedPath.resolved = []

    with after.each:
        self.refund.close()

    with context("in no format it writes as code, under its root"):
        with before.each:
            self.held = self.code.written.holds(_WatchedPath(self.refund.repo / REFUND_CODE / "notes.md"))

        with it("should not be held"):
            expect(self.held).to(equal(False))

        with it("should be answered from its extension, without asking the file system for its real path"):
            expect(_WatchedPath.resolved).to(equal([]))

    with context("of production code under its root"):
        with it("should be held"):
            expect(self.code.written.holds(self.refund.repo / REFUND_POLICY)).to(equal(True))

    # GitHub #249: a format chosen once its files are there starts where the change log stands.
    with context("asked for a file of each code, none of which the session worked on"):
        with before.each:
            self.has_any = {format: self.code.written.has_any(format) for format in ("python", "typescript")}

        with it("should have one of the code the folder holds alone"):
            expect(self.has_any).to(equal({"python": True, "typescript": False}))
