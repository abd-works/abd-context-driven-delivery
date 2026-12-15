"""The format group each fidelity's nodes are read from, its current format, and the formats each group is written in,
from CDD's own settings, the fidelity's guidance and the project's .context/config.json (CDR 0006)."""

import os
import shutil
import time
from pathlib import Path

from expects import be_true, contain, equal, expect, raise_error
from mamba import after, before, context, description, it

import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
from harness.graph.format_settings import CurrentFormatNotSet, CurrentGroupNamesSeveralFormats, FormatNotRead, FormatSettings
from harness.guidance.practice_catalogue import PRACTICE_CATALOGUE
from harness.installation.context_config import ContextConfig
from space.session.spec_support.spec_folders import SPEC_FOLDERS

# This project's formats section, as the person set it: UX mockup's diagram is the Claude artifact its adapter draws,
# the design canvas.
_PROJECT_FORMATS = {
    "*": {"switched_on": ["current", "diagram"], "diagram": ["drawio"], "code": ["python", "typescript", "javascript"]},
    "ux": {"switched_on": ["current"]},
    "ux.mockup": {"switched_on": ["current", "diagram"], "diagram": ["claude_artifact"]},
}


_MINUTE_NS = 60 * 1_000_000_000


def _fidelity(practice: str, name: str):
    return next(fidelity for fidelity in PRACTICE_CATALOGUE.create(practice).fidelities if fidelity.name == name)


def _names(formats) -> list[str]:
    return [str(format) for format in formats]


with description("the formats a fidelity is read and written in"):
    with before.each:
        self.root = Path(SPEC_FOLDERS.made(prefix="format-settings-spec-"))
        self.config = ContextConfig(self.root)
        self.settings = FormatSettings(self.config, self.root)

    with after.each:
        shutil.rmtree(self.root, ignore_errors=True)

    with context("in a project that sets its formats in its config"):
        with before.each:
            self.config.save({"formats": _PROJECT_FORMATS})

        with it("should read Clean Engineering's code in each language the config names"):
            expect(_names(self.settings.current_of(_fidelity("clean_engineering", "code")).formats)).to(equal(["python", "typescript", "javascript"]))

        with it("should read a model document from its markdown alone"):
            expect(_names(self.settings.current_of(_fidelity("clean_engineering", "model")).formats)).to(equal(["markdown"]))

        with it("should read UX mockup from the UX map"):
            expect(_names(self.settings.current_of(_fidelity("ux", "mockup")).formats)).to(equal(["json"]))

        with it("should switch on the current group and drawio for the story map"):
            expect(_names(self.settings.switched_on_of(_fidelity("stories", "story_map")))).to(equal(["markdown", "drawio"]))

        with it("should switch on the design canvas beside the UX map for UX mockup"):
            expect(_names(self.settings.switched_on_of(_fidelity("ux", "mockup")))).to(equal(["json", "claude_artifact"]))

        with it("should make every switched-on format outside the current group a render format"):
            expect(_names(self.settings.render_formats_of(_fidelity("stories", "story_map"), ["markdown", "drawio", "claude_artifact"]))).to(equal(["drawio", "claude_artifact"]))

    with context("in a project whose config names a fidelity's current group"):
        with before.each:
            self.config.save({"formats": {"stories.scenarios": {"current": "code"}, "*": {"code": ["python"]}}})

        with it("should read the fidelity in the group the config names over its guidance"):
            expect(self.settings.current_of(_fidelity("stories", "scenarios")).group).to(equal("code"))

    with context("in a project whose config names a code language CDD has no adapter for"):
        with before.each:
            self.config.save({"formats": {"*": {"code": ["cobol"]}}})

        with it("should refuse the language by name"):
            expect(lambda: self.settings.current_of(_fidelity("clean_engineering", "code"))).to(raise_error(FormatNotRead, contain("'cobol'")))

    # Card 502cb350b144 (CDR 0006 decision 1): a current group names one format; only code names several.
    with context("in a project whose config names a current group that is not code with several formats"):
        with before.each:
            self.config.save({"formats": {"ux": {"current": "diagram", "diagram": ["drawio", "claude_artifact"]}}})

        with it("should refuse the group, naming the practice, the fidelity, the group and the formats"):
            expect(lambda: self.settings.current_of(_fidelity("ux", "mockup"))).to(
                raise_error(CurrentGroupNamesSeveralFormats, contain("ux.mockup", "diagram", "drawio", "claude_artifact")))

        with it("should carry the practice, fidelity, group and formats it refused"):
            try:
                self.settings.current_of(_fidelity("ux", "mockup"))
            except CurrentGroupNamesSeveralFormats as refused:
                expect((refused.practice, refused.fidelity, refused.group, refused.formats)).to(equal(("ux", "mockup", "diagram", ("drawio", "claude_artifact"))))

    with context("in a project that names no code languages"):
        with before.each:
            (self.root / "cart.py").write_text("class Cart:\n    pass\n", encoding="utf-8")

        with it("should read code in the languages the repository's files are written in"):
            expect(_names(self.settings.current_of(_fidelity("clean_engineering", "code")).formats)).to(equal(["python"]))

    with context("with a fidelity no layer gives a current group"):
        with it("should refuse to say which files hold its nodes"):
            expect(lambda: self.settings.current_of(_fidelity("stories", "hardening"))).to(raise_error(CurrentFormatNotSet))

    with context("with a model fidelity read from markdown"):
        with before.each:
            self.current = self.settings.current_of(_fidelity("clean_engineering", "model"))

        with it("should read the model document"):
            expect(self.current.reads(Path("orders/.context/orders-model.md"))).to(be_true)

        with it("should not read the drawing beside it"):
            expect(self.current.reads(Path("orders/.context/orders-model.drawio"))).to(equal(False))

    # One board read asks the formats each fidelity switches on about a thousand times.
    with context("asked again for the formats a fidelity switches on"):
        with before.each:
            self.config.save({"formats": _PROJECT_FORMATS})
            # Written long enough ago that its time and size say it is unchanged.
            os.utime(self.config.path, ns=(time.time_ns() - _MINUTE_NS, time.time_ns() - _MINUTE_NS))
            self.story_map = _fidelity("stories", "story_map")
            self.settings.switched_on_of(self.story_map)
            self.asked = []
            formats_of = self.config.formats_of
            self.config.formats_of = lambda practice, fidelity: self.asked.append((practice, fidelity)) or formats_of(practice, fidelity)

        with it("should work them out once while the config is unchanged"):
            self.settings.switched_on_of(self.story_map)
            expect(self.asked).to(equal([]))

        with it("should switch on what the config says once it changes"):
            self.config.save({"formats": {"*": {"switched_on": ["current"]}}})
            expect(_names(self.settings.switched_on_of(self.story_map))).to(equal(["markdown"]))

