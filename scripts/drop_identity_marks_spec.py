"""The script that takes the identity marks (`<!-- id:st-8vte1z -->`) out of a project's markdown, which CDD wrote before
2026-12-07 and reads no more: a marked heading keeps the mark in its name, and a marked line of an Examples table is
not read as a table line at all, so its example is missing from the graph. It takes them out of a UX map kept as the
graph's slice too, whose links to steps written then name each step by its marked id and its marked path, so no link
joins the step it shows (card a4bbd6153448)."""

import importlib.util
import io
import shutil
from contextlib import redirect_stdout
from pathlib import Path

from expects import contain, equal, expect
from mamba import after, before, context, description, it
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_SCRIPT = Path(__file__).resolve().parent / "drop_identity_marks.py"
_MARKED = (
    "# Story: Display Plans <!-- id:st-8vte1z -->\n\n"
    "#### Scenario Outline: See the plan catalog <!-- id:sc-d45vjf -->\n\n"
    "| example | plan |\n| --- | --- |\n"
    "| Atlas | ++Atlas++ | <!-- id:ex-ewvoqy -->\n"
    "| Promo | ++Promo++ |<!-- id:ex-ymb4tf -->\r\n"
)
# A UX map's slice as CDD wrote it before 2026-12-07: an interaction's link to a step names the step's marked id, and
# keeps the step's path with each mark spelt into its story's and scenario's part.
_MARKED_SLICE = (
    '{"version": 9, "practices": {"ux": {"nodes": [], "edges": ['
    '{"parent": "ux:Interaction:ux.json:display-plans.See the plan catalog: when the **User** opens My Paradise", '
    '"child": "stories:When:story_tests/choose-lines/display-plans/display_plans_story.test.md:See the plan catalog <!-- id:sc-d45vjf -->:11541804", '
    '"kind": "whenStep", "facts": {"step_path": ["display-plans-id-st-8vte1z/see-the-plan-catalog-id-sc-d45vjf/step-2"]}}, '
    '{"parent": "ux:Screen:ux.json:display-plans", "child": "stories:Story:.context/story-map.md:Display Plans", "kind": "shows", '
    '"facts": {"note": "a paid-id-ex-abc123 slug outside a step path stays"}}]}}}\n'
)
_UNMARKED_SLICE = (
    '{"version": 9, "practices": {"ux": {"nodes": [], "edges": ['
    '{"parent": "ux:Interaction:ux.json:display-plans.See the plan catalog: when the **User** opens My Paradise", '
    '"child": "stories:When:story_tests/choose-lines/display-plans/display_plans_story.test.md:See the plan catalog:11541804", '
    '"kind": "whenStep", "facts": {"step_path": ["display-plans/see-the-plan-catalog/step-2"]}}, '
    '{"parent": "ux:Screen:ux.json:display-plans", "child": "stories:Story:.context/story-map.md:Display Plans", "kind": "shows", '
    '"facts": {"note": "a paid-id-ex-abc123 slug outside a step path stays"}}]}}}\n'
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
        self.project = Path(SPEC_FOLDERS.made(prefix="drop-marks-spec-"))
        self.marked = self.project / "story_tests" / "choose-lines" / "display_plans_story.test.md"
        self.marked.parent.mkdir(parents=True)
        self.marked.write_bytes(_MARKED.encode("utf-8"))
        self.plain = self.project / "notes.md"
        self.plain.write_text("a note with an <!-- ordinary comment -->\n", encoding="utf-8")
        self.slice = self.project / "ux" / "ux.json"
        self.slice.parent.mkdir()
        self.slice.write_bytes(_MARKED_SLICE.encode("utf-8"))
        self.other_json = self.project / "package.json"
        self.other_json.write_text('{"name": "shop <!-- id:st-8vte1z -->"}\n', encoding="utf-8")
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

    with context("that holds a UX map's slice whose links to steps name their marked ids and marked paths"):
        with it("should write each link's step id and step path without their marks, and nothing else"):
            expect(self.slice.read_bytes().decode("utf-8")).to(equal(_UNMARKED_SLICE))

        with it("should leave a JSON file that is no slice of the graph as it is"):
            expect(self.other_json.read_text(encoding="utf-8")).to(equal('{"name": "shop <!-- id:st-8vte1z -->"}\n'))

        with it("should name the slice and how many marks it took out"):
            expect(self.printed.getvalue()).to(contain("ux/ux.json: 3 marks"))
