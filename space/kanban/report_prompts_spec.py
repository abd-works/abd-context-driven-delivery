"""What a validation report's Fix, False, and Fix all buttons send a ticket's chat, as the board reads the report from
fidelity-progress.report: Python writes every word, and the board only sends them (pinned word for word 2026-11-22).
The rule's own text comes from its practice's guidance, so it is read from the report, not written here."""

from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from expects import equal, expect
from mamba import after, before, description, it

from harness.installation.repository_toolsets import RepositoryToolsets

RepositoryToolsets(Path(__file__).resolve().parents[2]).ensure_import_path()

from space.kanban.board_tools_examples import DISCOVERY_DONE, ProjectTools  # noqa: E402
from space.kanban.session_board_examples import saved_graph, saved_practice  # noqa: E402
from space.session.spec_support.throwaway_project import OPEN_PROJECTS  # noqa: E402
from harness.graph.location import Location  # noqa: E402
from harness.graph.violation import FoundBy, FoundOn, Violation  # noqa: E402
from space.kanban.report import ReportedViolation  # noqa: E402
from space.session.session_graph import SessionGraph  # noqa: E402

_REPORT = ".sessions/pet-visits/validation-reports/stories-story-map-20261031T041200.md"
_SESSION = " session=.sessions/pet-visits/session.json"
_EVERY_FORMAT = "Fix every format of the fidelity: its documents, its diagrams, and its code."
_KEEP_BEHAVIOUR = (
    "Keep what the code does: before changing code, name the scenarios and tests that state what it does today, write the missing test first "
    "where none covers the behaviour you are about to reshape and see it pass on the code as it is, and run them again after the change. "
    "A finding cleared by changing what the code does is not fixed."
)
# The graph validate saved beside the report: the story node-1 at line 12 of docs/map.md, at its path in the story map,
# breaking verb-noun-format twice.
_NODE_PATH = "pet-visits/book-a-visit"
_GRAPH = saved_graph(saved_practice("stories", "node-1", "docs/map.md", 12, ("verb-noun-format", "Name the story with a verb"), ("verb-noun-format", "Name the epic with a verb"), node_path=_NODE_PATH))
_ERROR = "docs/map.md:12: Name the story with a verb\n  10 | line 10\n  11 | line 11\n> 12 | line 12\n  13 | line 13\n  14 | line 14\n  15 | line 15\n  16 | line 16"


with description("a validation report's prompts on the board") as self:
    with before.all:
        project = ProjectTools()
        project.ticket("pet-visits", *DISCOVERY_DONE, title="Pet visits")
        (project.root / "docs").mkdir()
        (project.root / "docs" / "map.md").write_text("".join(f"line {number}\n" for number in range(1, 21)), encoding="utf-8")
        project.report("pet-visits", "stories-story-map-20261031T041200", _GRAPH)
        self.report = project.call("fidelity-progress.report", ticket="pet-visits", fidelity="stories-story-map")
        self.rule = self.report["rules"][0]
        self.described = f"verb-noun-format: {self.rule['rule']['body']}"

    with after.all:
        OPEN_PROJECTS.close_all()

    # The board reads each violation's prompts from the violation itself, never by pairing two lists.
    with it("should list each violation with what its buttons send"):
        expect((self.rule["violations"][0]["violation"]["message"], "fix" in self.rule["violations"][0])).to(equal(("Name the story with a verb", True)))

    with it("should ask one violation's Fix to fix it in every format, keeping what the code does, then validate the rule on the files changed"):
        expect(self.rule["violations"][0]["fix"]).to(equal(
            f"Fix this violation of the stories-story-map rule.\n\n{self.described}\n\n1. {_ERROR}\n\n"
            f"Change each file so the content marked > follows the rule, and change nothing the errors do not name. {_EVERY_FORMAT} {_KEEP_BEHAVIOUR} "
            f"Then validate stories-story-map with rule verb-noun-format on the files you changed.{_SESSION}"
        ))

    with it("should ask one violation's False to investigate the rule and leave the content alone"):
        expect(self.rule["violations"][0]["false"]).to(equal(
            f"This violation of the stories-story-map rule is false. Investigate the rule for errors.\n\n{self.described}\n\n{_ERROR}\n\n"
            "Find why verb-noun-format reported this: read the rule's text and the check that judges it, and run it on the content marked >. "
            "Say whether the rule's wording, its check, or what the check read is wrong, then correct that test first. Change none of the content "
            f"the finding names. If the finding turns out to be right, say why and change nothing.{_SESSION}"
        ))

    with it("should ask a rule's Fix all to fix every violation of the rule the report it names found"):
        expect(self.rule["fix_prompt"]).to(equal(f"Fix all violations of verb-noun-format found in this report: {_REPORT}. {_EVERY_FORMAT} {_KEEP_BEHAVIOUR}{_SESSION}"))

    with it("should ask the report's Fix all to fix every violation the report it names found"):
        expect(self.report["fix_prompt"]).to(equal(f"Fix all violations found in this report: {_REPORT}. {_EVERY_FORMAT} {_KEEP_BEHAVIOUR}{_SESSION}"))

    with it("should name one violation's comment subject by its fidelity, rule, node and message, telling the chat the rule, the report and the error"):
        expect(self.rule["violations"][0]["comment_subject"]).to(equal({
            "anchor": "stories-story-map violation verb-noun-format on node-1: Name the story with a verb",
            "about": f"A violation of the stories-story-map rule verb-noun-format, listed in the validation report {_REPORT}.\n{self.described}\n{_ERROR}",
        }))

    with it("should send one violation's practice and the path of the node it was found on, which a comment on it is added at"):
        violation = self.rule["violations"][0]
        expect((violation["practice"], violation["node_path"])).to(equal(("stories", _NODE_PATH)))


with description("a comment subject of a violation on a folder") as self:
    with it("should name the folder, with no line, and the rule's message"):
        fidelity, rule = SimpleNamespace(slug="clean-engineering-code"), SimpleNamespace(slug="limit-module-file-lines", body="Keep every file of a module short.")
        on_folder = Violation(FoundBy("limit-module-file-lines", "clean_engineering", FoundOn("")), "lizard is not installed", Location("cdd_guidance/practices/ux"))
        subject = ReportedViolation(fidelity, rule, on_folder, ".sessions/pet-visits/validation-reports/clean-engineering-code-20261130T043017.md", ".sessions/pet-visits/session.json").comment_subject
        expect((subject.anchor, subject.about.splitlines()[-1])).to(equal((
            "clean-engineering-code violation limit-module-file-lines on cdd_guidance/practices/ux: lizard is not installed",
            "cdd_guidance/practices/ux: lizard is not installed",
        )))


# A file edited above two violations of one rule moves both up a line: the step on line 24 is on 23, and the step on 25
# is on 24, so a comment named by line would land on the other step's violation (ember-02).
_SCENARIOS = "story_tests/manage-pets/register-pets/register_pets_story.test.md"
_UPLOAD_STEP = "stories:When:" + _SCENARIOS + ":register a pet:10611614"
_OK_STEP = "stories:Then:" + _SCENARIOS + ":register a pet:5307706"
_GWT = (SimpleNamespace(slug="stories-scenarios"), SimpleNamespace(slug="plain-english-gwt-steps", body="Write each step in plain English."))


def _step_violation(node_id: str, message: str, line: int) -> ReportedViolation:
    found = Violation(FoundBy("plain-english-gwt-steps", "stories", FoundOn(node_id)), message, Location(_SCENARIOS, line))
    return ReportedViolation(*_GWT, found, ".sessions/pet-visits/validation-reports/stories-scenarios-20261206T021842.md", ".sessions/pet-visits/session.json")


with description("a comment subject of a violation on a node whose lines move") as self:
    with before.each:
        self.upload_then = _step_violation(_UPLOAD_STEP, "Step 'upload' looks like an identifier", 24).comment_subject
        self.upload_now = _step_violation(_UPLOAD_STEP, "Step 'upload' looks like an identifier", 23).comment_subject
        self.ok_now = _step_violation(_OK_STEP, "Step 'ok' looks like an identifier", 24).comment_subject

    with it("should stay named the same once its node moves to another line"):
        expect(self.upload_now.anchor).to(equal(self.upload_then.anchor))

    with it("should not be named as the violation of another node that moved onto its old line"):
        expect(self.ok_now.anchor).not_to(equal(self.upload_then.anchor))

    with it("should name its fidelity, rule, node and message"):
        expect(self.upload_now.anchor).to(equal(f"stories-scenarios violation plain-english-gwt-steps on {_UPLOAD_STEP}: Step 'upload' looks like an identifier"))


# Which rules a scanner checks now is all a report asks of its session's graph; the patterns the project works with
# answer it, so counting a report's violations never makes the session's whole graph (ryder-01: a cold board open
# made every session's graph, half a minute on this repository).
with description("a report's violations counted for the board") as self:
    with before.all:
        project = ProjectTools()
        project.ticket("pet-visits", *DISCOVERY_DONE, title="Pet visits")
        (project.root / "docs").mkdir()
        (project.root / "docs" / "map.md").write_text("".join(f"line {number}\n" for number in range(1, 21)), encoding="utf-8")
        project.report("pet-visits", "stories-story-map-20261031T041200", _GRAPH)
        with patch.object(SessionGraph, "_graph_made", side_effect=AssertionError("the session's whole graph was made")) as self.made:
            self.report = project.call("fidelity-progress.report", ticket="pet-visits", fidelity="stories-story-map")

    with after.all:
        OPEN_PROJECTS.close_all()

    with it("should count them without making the session's graph"):
        expect(self.made.call_count).to(equal(0))

    with it("should still list the rules a scanner checks"):
        expect([rule["rule"]["slug"] for rule in self.report["rules"]]).to(equal(["verb-noun-format"]))
