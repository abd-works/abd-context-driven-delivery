"""BDD spec — a validation report links each graph hit to its file."""

import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[3]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))
for _cat in ("cdd_guidance/practices", "tools", "cdd_guidance/actions"):
    _p = str(_REPO_ROOT / _cat)
    if _p not in sys.path:
        sys.path.insert(0, _p)

from expects import contain, equal, expect
from mamba import after, before, context, description, it

from harness.graph.location import Location
from harness.graph.violation import FoundBy, FoundOn, Violation
from space.session import Session, Sessions
from cdd_guidance.actions.validate.report_text import ReportText
from space.session.spec_support.spec_folders import SPEC_FOLDERS


class _CheckedGraph:
    """The graph a validate checked, as a report reads it: the session it was checked in, its violations, the files it
    was read from, nothing held beside them, no named path it read no node from, no changed file left to be read after
    the answer, no read of every file under way, and the violations a person accepted, which it leaves out."""

    def __init__(self, session: Session, violations: list[Violation], accepted: list[Violation] | None = None) -> None:
        self.session = session
        self._violations = violations
        self._accepted = accepted or []
        self.files = [Path("graph.json")]
        self.held_beside: list[str] = []
        self.edited: list[str] = []
        self.files_built_from: list[str] = []
        self.unread: list[str] = []
        self.files_left = 0
        self.every_file_said = ""
        self.outside_areas: list = []

    def violations(self) -> list[Violation]:
        return list(self._violations)

    def accepted(self) -> list[Violation]:
        return list(self._accepted)


with description("a validation report"):
    with context("with a session report folder under the workspace"):
        with before.each:
            self.made = SPEC_FOLDERS.since()
            self.temp = SPEC_FOLDERS.temporary()
            self.root = Path(self.temp.name)
            self.session_dir = self.root / ".sessions" / "LERN alignment"
            self.session_dir.mkdir(parents=True)
            source = self.root / "src" / "customer" / "account" / "account.ts"
            source.parent.mkdir(parents=True)
            source.write_text("\n" * 286 + "export function credentialsFailure() {}\n", encoding="utf-8")
            self.violations = [
                Violation(
                    FoundBy("limit-operation-parameters", found_on=FoundOn(subject="Operation `credentialsFailure`")),
                    "takes 4 parameters.",
                    Location("src/customer/account/account.ts", 287),
                )
            ]

        with after.each:
            made = getattr(self, "made", None)
            if made is not None:
                made.remove()

        with it("should link each finding to its file by absolute path and line"):
            session = Sessions(self.root).named("main")
            session.workpath = self.root
            session.work_folder = self.session_dir
            report_md = ReportText([], _CheckedGraph(session, self.violations)).for_judge()
            report_path = self.session_dir / "validate-clean-engineering-code-src.md"
            report_path.write_text(report_md, encoding="utf-8")
            account = (self.root / "src/customer/account/account.ts").resolve()
            expect(report_md).to(
                contain(f"[src/customer/account/account.ts]({account}#L287)")
            )
            expect(report_md).not_to(contain("vscode://"))
            expect(report_md).not_to(contain("file://"))

        with it("should say how many accepted violations it leaves out and the file that keeps them"):
            session = Sessions(self.root).named("main")
            session.workpath = self.root
            session.work_folder = self.session_dir
            report_md = ReportText([], _CheckedGraph(session, [], self.violations)).for_saving()
            expect(report_md).to(contain("**Accepted violations left out:** 1. A person accepted them as they are, in `.context/violations-accepted.json`"))

        with context("with a candidate a rule that requires a judge listed beside a violation"):
            with before.each:
                session = Sessions(self.root).named("main")
                session.workpath = self.root
                session.work_folder = self.session_dir
                candidate = Violation(
                    FoundBy("when-names-intent-not-interface-gesture", found_on=FoundOn(subject="When `presses the mark`"), requires_judge=True),
                    "names a gesture.",
                    Location("src/customer/account/account.ts", 12),
                )
                self.report = ReportText([], _CheckedGraph(session, [*self.violations, candidate])).for_saving()

            with it("should count the violation alone as a graph violation"):
                expect(self.report).to(contain("**Total graph violations:** 1\n"))

            with it("should count the candidate apart, as one for the judge to read"):
                expect(self.report).to(contain("**Candidates for the judge to read:** 1. A rule that requires a judge listed each; none is a violation until the judge reads it and fails it."))

            with it("should list the candidate as a candidate, not as an error"):
                expect(self.report).to(contain("- [?] **CANDIDATE** **[graph rule]** - "))

            with it("should head the candidate's rule with its candidates, not with graph violations"):
                expect(self.report).to(contain("**Candidates for the judge to read:** 1\n"))

        # The person, 2026-12-18 (card 264895ac17ed): what breaks the schema is listed apart from what breaks a rule.
        with context("with a node that breaks its schema beside a rule's violation"):
            with before.each:
                session = Sessions(self.root).named("main")
                session.workpath = self.root
                session.work_folder = self.session_dir
                schema = Violation(
                    FoundBy("conforms-to-schema", found_on=FoundOn(subject="CddMcpTool `session.show`")),
                    "CddMcpTool 'session.show' has no publishedBy relationship to CddInstaller, which the cdd_tool pattern schema requires.",
                    Location("src/customer/account/account.ts", 5),
                )
                self.report = ReportText([], _CheckedGraph(session, [*self.violations, schema])).for_saving()
                self.answer = ReportText([], _CheckedGraph(session, [*self.violations, schema])).for_judge()

            with it("should count the schema violations apart"):
                expect(self.report).to(contain("**Schema violations:** 1. Nodes that break what their schema asks of them (`conforms-to-schema`)."))

            with it("should count the rule violations apart"):
                expect(self.report).to(contain("**Rule violations:** 1, of 1 rule."))

            with it("should list the schema violation under its own heading, before the rules"):
                report = self.report
                expect(report.index("## Schema violations") < report.index("has no publishedBy") < report.index("## Rules")).to(equal(True))

            with it("should list the rule's violation under the rules"):
                expect(self.report.index("takes 4 parameters.") > self.report.index("## Rules")).to(equal(True))

            with it("should list them apart in the judge's answer too"):
                answer = self.answer
                expect(answer.index("## Schema violations") < answer.index("has no publishedBy") < answer.index("## Rules") < answer.index("takes 4 parameters.")).to(equal(True))

        with context("with no node that breaks its schema"):
            with it("should say that every node conforms to its schema"):
                session = Sessions(self.root).named("main")
                session.workpath = self.root
                session.work_folder = self.session_dir
                report = ReportText([], _CheckedGraph(session, self.violations)).for_saving()
                expect(report).to(contain("**Schema violations:** none. Every node the graph checked has what its schema asks of it."))

        # A rule of scope all runs over the whole working copy, so what it finds outside the paths given is reported too.
        with context("with a violation of a rule that runs over the whole working copy, outside the paths it was given"):
            with before.each:
                session = Sessions(self.root).named("main")
                session.workpath = self.root
                session.work_folder = self.session_dir
                elsewhere = Violation(
                    FoundBy("no-use-delete", found_on=FoundOn(subject="OoadClass `Invoice`"), scope="all"),
                    "nothing uses Invoice.",
                    Location("src/billing/invoice.ts", 3),
                )
                checked = _CheckedGraph(session, [*self.violations, elsewhere])
                checked.files_built_from = ["src/customer"]
                self.report = ReportText([], checked).for_saving()

            with it("should mark it as outside the paths given"):
                expect(self.report).to(contain("invoice.ts#L3): OoadClass `Invoice`: nothing uses Invoice. *(outside the paths this validate was given)*"))

            with it("should not mark a violation inside the paths given"):
                expect(self.report).to(contain("takes 4 parameters.\n"))

        # The lead on 300fb6bcbc31: when changed files are left out of the check, the answer says so in one plain line.
        with context("with changed files it did not read"):
            with before.each:
                session = Sessions(self.root).named("main")
                session.workpath = self.root
                session.work_folder = self.session_dir
                checked = _CheckedGraph(session, self.violations)
                checked.files_left = 3
                self.report = ReportText([], checked).for_saving()

            with it("should say how many, so nobody reads it as a check of everything"):
                expect(self.report).to(contain("**Not a check of everything:** 3 files were not read, so the rules that compare files did not see them."))

        # The person, 2026-12-16: at hardening the rules that compare files see every file, read in the background.
        with context("with changed files it did not read, at hardening while the read of every file runs"):
            with before.each:
                session = Sessions(self.root).named("main")
                session.workpath = self.root
                session.work_folder = self.session_dir
                checked = _CheckedGraph(session, self.violations)
                checked.files_left = 3
                checked.every_file_said = "A read of every file for the rules that compare files is under way: 25 of 40 files read. Check again once it ends."
                self.report = ReportText([], checked).for_saving()

            with it("should say how far the read of every file is, after the files left"):
                expect(self.report).to(contain("3 files were not read, so the rules that compare files did not see them. A read of every file for the rules that compare files is under way: 25 of 40 files read."))

        # The answer to a validate of a whole repository's code named 7,300 hits in 2.4 million characters, more than a
        # chat holds: the judge is answered the counts and the first hits in full, and the saved report keeps every one.
        with context("with more hits than the judge is answered in full"):
            with before.each:
                session = Sessions(self.root).named("main")
                session.workpath = self.root
                session.work_folder = self.session_dir
                many = [
                    Violation(
                        FoundBy(rule, found_on=FoundOn(subject=f"Operation `step{number}`")),
                        f"hit number {number}.",
                        Location(path, number + 1),
                    )
                    for number, (rule, path) in enumerate(
                        [("limit-operation-parameters", "src/customer/account/account.ts")] * 40
                        + [("limit-function-lines", "src/billing/invoice.ts")] * 20
                    )
                ]
                checked = _CheckedGraph(session, many)
                self.answer = ReportText([], checked).for_judge()
                self.saved = ReportText([], checked).for_saving()

            with it("should count the hits of each rule"):
                expect(self.answer).to(contain("| `limit-operation-parameters` | 40 | 0 |"))
                expect(self.answer).to(contain("| `limit-function-lines` | 20 | 0 |"))

            with it("should count the hits in each file, the file with most first"):
                expect(self.answer).to(contain("| src/customer/account/account.ts | 40 | 0 |\n| src/billing/invoice.ts | 20 | 0 |"))

            with it("should give the first fifty hits in full"):
                expect(self.answer.count("**[graph rule]** - [")).to(equal(50))

            with it("should leave the hits after the first fifty to the saved report"):
                expect(self.answer).to(contain("- … and 10 more, listed in the saved report"))

            with it("should keep every hit in the saved report"):
                expect(self.saved).to(contain("hit number 59."))
