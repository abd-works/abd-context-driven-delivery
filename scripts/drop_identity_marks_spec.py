"""The script that takes the identity marks (`<!-- id:st-8vte1z -->`) out of a project's markdown, which CDD wrote before
2026-12-07 and reads no more: a marked heading keeps the mark in its name, and a marked line of an Examples table is
not read as a table line at all, so its example is missing from the graph."""

import importlib.util
import io
import shutil
import tempfile
from contextlib import redirect_stdout
from pathlib import Path

from expects import contain, equal, expect
from mamba import after, before, context, description, it

_SCRIPT = Path(__file__).resolve().parent / "drop_identity_marks.py"
_MARKED = (
    "# Story: Display Plans <!-- id:st-8vte1z -->\n\n"
    "#### Scenario Outline: See the plan catalog <!-- id:sc-d45vjf -->\n\n"
    "| example | plan |\n| --- | --- |\n"
    "| Atlas | ++Atlas++ | <!-- id:ex-ewvoqy -->\n"
    "| Promo | ++Promo++ |<!-- id:ex-ymb4tf -->\r\n"
)
_UNMARKED = (
    "# Story: Display Plans\n\n"
    "#### Scenario Outline: See the plan catalog\n\n"
    "| example | plan |\n| --- | --- |\n"
    "| Atlas | ++Atlas++ |\n"
    "| Promo | ++Promo++ |\r\n"
)


def _script():
    """The script, loaded as a module so the spec runs its main without a process of its own."""
    spec = importlib.util.spec_from_file_location("cdd_drop_identity_marks", _SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


with description("dropping identity marks from a project's markdown") as self:
    with before.each:
        self.project = Path(tempfile.mkdtemp(prefix="drop-marks-spec-"))
        self.marked = self.project / "story_tests" / "choose-lines" / "display_plans_story.test.md"
        self.marked.parent.mkdir(parents=True)
        self.marked.write_bytes(_MARKED.encode("utf-8"))
        self.plain = self.project / "notes.md"
        self.plain.write_text("a note with an <!-- ordinary comment -->\n", encoding="utf-8")
        self.printed = io.StringIO()
        with redirect_stdout(self.printed):
            self.code = _script().main([str(self.project)])

    with after.each:
        shutil.rmtree(self.project, ignore_errors=True)

    with context("that holds a scenarios file with marked headings and marked lines of an Examples table"):
        with it("should write each line without its mark, the line endings as they were"):
            expect(self.marked.read_bytes().decode("utf-8")).to(equal(_UNMARKED))

        with it("should leave a comment that is no identity mark as it is"):
            expect(self.plain.read_text(encoding="utf-8")).to(equal("a note with an <!-- ordinary comment -->\n"))

        with it("should name each file it changed and how many marks it took out"):
            expect(self.printed.getvalue()).to(contain("story_tests/choose-lines/display_plans_story.test.md: 4 marks"))

        with it("should answer success"):
            expect(self.code).to(equal(0))
