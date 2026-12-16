"""The violations a report finds in one file or folder, as the Files app's file menu displays them: a violation is in
the file when the knowledge graph places its node there, in any format the node is written in, or when the violation
names a file there, as a judged finding on no node does."""

from types import SimpleNamespace

from expects import equal, expect
from mamba import description, it

from harness.graph.location import Location
from harness.graph.violation import FoundBy, FoundOn, Violation
from space.kanban.report import Report, ReportRule, ReportSource

_ON_STORY = Violation(FoundBy("verb-noun-format", "stories", FoundOn("st-sign-up", "Story `sign up`")), "Name the story with a verb", Location("docs/map.md", 12))
_ON_NO_NODE = Violation(FoundBy("verb-noun-format"), "Name the epic with a verb", Location("docs/notes.md", 3))


def _report() -> Report:
    rule = ReportRule(SimpleNamespace(slug="stories-story-map"), SimpleNamespace(slug="verb-noun-format"), [_ON_STORY, _ON_NO_NODE], "", ".sessions/sign-up/session.json")
    return Report(ReportSource(".sessions/sign-up/validation-reports"), [rule])


def _messages(report: Report) -> list[str]:
    return [listed.violation.message for rule in report.rules for listed in rule.violations]


with description("the violations a report finds in one file or folder") as self:
    with it("should list a violation on a node the graph places in the file, though the violation names another format of it"):
        expect(_messages(_report().within("docs/map.drawio", {"st-sign-up"}))).to(equal(["Name the story with a verb"]))

    with it("should list a violation on no node by the file it names"):
        expect(_messages(_report().within("docs/notes.md", set()))).to(equal(["Name the epic with a verb"]))

    with it("should leave out a violation whose node the graph places elsewhere"):
        expect(_messages(_report().within("src", set()))).to(equal([]))
