"""A validation report: the rules a fidelity's latest validation found broken, with each violation at its file and line."""

from __future__ import annotations

from functools import cached_property
from pathlib import Path, PurePosixPath
from typing import TYPE_CHECKING

from harness.graph.graph import Source
from harness.graph.location import Location
from harness.graph.saved_graph import SavedGraph, SavedGraphOutdated
from harness.graph.violation import FoundBy, Violation
from harness.guidance.guidance import FidelityGuidance, PracticeGuidance
from harness.guidance.rule import Rule
from harness.installation.data_class import data_field
from harness.chat.comments import CommentSubject
from space.session.validation.judged_findings import JudgedFindings
from space.session.validation.validation_report import ValidationReport

if TYPE_CHECKING:
    from space.repo.repo import Repo
    from space.session import Session
    from harness.guidance.practice import Fidelity
    from space.session.validation.accepted_violations import AcceptedViolations


class ViolationNotInReportError(LookupError):
    """A person accepted, or took back the acceptance of, a violation the fidelity's latest report does not list, such
    as one a newer validate no longer finds. It names the rule and the place asked for, and the report read."""

    def __init__(self, shown: Violation, report: Path) -> None:
        self.rule = shown.rule
        self.location = shown.location
        self.line = shown.line
        self.report = report
        super().__init__(f"{report.name} lists no violation of {shown.rule} at {shown.location}:{shown.line or ''} saying {shown.message!r}; read the report again")


class ListedViolation:
    """One violation of a report as its finder names it (found), which is what an acceptance is matched on, and as the
    report shows it (shown), named from the project with the lines around it."""

    def __init__(self, found: Violation, shown: Violation) -> None:
        self.found = found
        self.shown = shown

    def is_shown_as(self, asked: Violation) -> bool:
        """Whether asked, a violation a page sends back, is this one as the report showed it."""
        shown = self.shown
        return (shown.rule, shown.node_id, shown.message, shown.location, shown.line) == (asked.rule, asked.node_id, asked.message, asked.location, asked.line)


# A fix in one format alone leaves the fidelity's other formats still breaking the rule, so every fix asks for all of them.
_EVERY_FORMAT = "Fix every format of the fidelity: its documents, its diagrams, and its code."
# A finding cleared by changing what the code does is not fixed, so every fix names the tests that state the behaviour.
_KEEP_BEHAVIOUR = (
    "Keep what the code does: before changing code, name the scenarios and tests that state what it does today, write the missing test first "
    "where none covers the behaviour you are about to reshape and see it pass on the code as it is, and run them again after the change. "
    "A finding cleared by changing what the code does is not fixed."
)
# What a prompt's lines are joined with.
_LINE = "\n"


def _in_session(prompt: str, session_file: str) -> str:
    """prompt naming the session of the report's ticket by session_file, its session.json as a path from the project: a
    prompt runs in whichever chat it is sent to, whose open session can be another ticket's, as the session's action
    commands name it."""
    return f"{prompt} session={session_file}"


def _error_lines(violation: Violation) -> list[str]:
    """Where a violation is and what it says, then the lines around it, the failing line marked >, so the agent edits
    the content validate judged, not a line near it."""
    place = f"{violation.location}:{violation.line}" if violation.line else violation.location
    return [f"{place}: {violation.message}", *(f"{'>' if line.number == violation.line else ' '} {line.number} | {line.text}" for line in violation.source)]


class ReportedViolation:
    """One violation as a report lists it, with what the report's Fix and False buttons send a ticket's chat about it,
    in the report's own words, so the agent needs no second validate to find out what failed, and what a comment on it
    is on."""

    def __init__(self, fidelity: FidelityGuidance, rule: Rule, violation: Violation, report_path: str, session_file: str, node_path: str = "") -> None:
        self._fidelity = fidelity
        self._rule = rule
        self._violation = violation
        # The path, in its practice, of the node the violation was found on, as the checked graph kept it.
        self._node_path = node_path
        # The report, as a path from the project, that lists the violation, which a comment on it names.
        self._report_path = report_path
        # The session.json, as a path from the project, of the session the report was kept in, which its prompts name.
        self._session_file = session_file

    @property
    @data_field
    def violation(self) -> Violation:
        """The violation, at its file and lines, with the lines around it."""
        return self._violation

    @property
    @data_field
    def practice(self) -> str:
        """The practice of the node the violation was found on, which a comment on it is added to; empty for a finding
        on no node."""
        return self._violation.practice

    @property
    @data_field
    def node_path(self) -> str:
        """The path of the node the violation was found on in its practice, as the graph validate checked held it, which
        a comment on it is added at; empty for a finding on no node, or a report saved before paths were kept."""
        return self._node_path

    @property
    @data_field
    def fix(self) -> str:
        """Fix this violation, and nothing the error does not name, in every format of the fidelity, then validate it
        with this rule on the files changed."""
        slug, rule = self._fidelity.slug, self._rule.slug
        return _in_session(_LINE.join([
            f"Fix this violation of the {slug} rule.",
            "",
            f"{rule}: {self._rule.body}",
            "",
            f"1. {_LINE.join(_error_lines(self._violation))}",
            "",
            f"Change each file so the content marked > follows the rule, and change nothing the errors do not name. {_EVERY_FORMAT} {_KEEP_BEHAVIOUR} Then validate {slug} with rule {rule} on the files you changed.",
        ]), self._session_file)

    @property
    @data_field(key="false")
    def false_positive(self) -> str:
        """The person says the finding is wrong, a defect in the rule or the check behind it: the chat looks there and
        leaves the judged content alone."""
        slug, rule = self._fidelity.slug, self._rule.slug
        return _in_session(_LINE.join([
            f"This violation of the {slug} rule is false. Investigate the rule for errors.",
            "",
            f"{rule}: {self._rule.body}",
            "",
            _LINE.join(_error_lines(self._violation)),
            "",
            f"Find why {rule} reported this: read the rule's text and the check that judges it, and run it on the content marked >. Say whether the rule's wording, its check, or what the check read is wrong, then correct that test first. Change none of the content the finding names. If the finding turns out to be right, say why and change nothing.",
        ]), self._session_file)

    @property
    @data_field
    def comment_subject(self) -> CommentSubject:
        """What a comment on this violation is on, one comment to each finding of a rule in a fidelity, and what the
        chat is told it is: the rule and what it asks for, the fidelity, the report that lists it, and the error with
        the content around it. The comment's prompt names the session, as every file comment's does.

        A finding is named by the node it was found on, or its file when it names no node, and its message, never by
        its line: an edit above it moves its line, and a comment named by line would then sit on whichever finding of
        the rule moved onto that line."""
        slug, rule, violation = self._fidelity.slug, self._rule.slug, self._violation
        found = f"{violation.node_id or violation.location}: {violation.message}" if violation.message else violation.node_id or violation.location
        return CommentSubject(f"{slug} violation {rule} on {found}", _LINE.join([
            f"A violation of the {slug} rule {rule}, listed in the validation report {self._report_path}.",
            f"{rule}: {self._rule.body}",
            *_error_lines(violation),
        ]))


class ReportRule:
    """One rule a report finds broken, in the one shape the board reads for graph hits and judged findings alike, with
    the prompts its Fix buttons send."""

    def __init__(self, fidelity: FidelityGuidance, rule: Rule, violations: list[Violation], report_path: str, session_file: str, node_paths: dict[str, str] | None = None) -> None:
        self._fidelity = fidelity
        self._rule = rule
        self._violations = list(violations)
        # The path of each node the checked graph kept, by its id, which each violation's comment is added at.
        self._node_paths = dict(node_paths or {})
        # The report, as a path from the project, that found the rule broken, which a fix of the whole rule reads.
        self._report_path = report_path
        # The session.json, as a path from the project, of the session the report was kept in, which its prompts name.
        self._session_file = session_file

    @property
    def session_file(self) -> str:
        """The session.json, as a path from the project, of the session whose report found the rule broken."""
        return self._session_file

    @property
    @data_field(reference=True)
    def fidelity(self) -> FidelityGuidance:
        """The fidelity whose report found the rule broken, which a fix of the rule validates again; sent by its slug,
        since the board sends each fidelity in full with its stage."""
        return self._fidelity

    @property
    @data_field
    def rule(self) -> Rule:
        """The broken rule, with its name and what it asks for. A rule no fidelity describes, such as one only a graph
        scanner checks, has its name alone."""
        return self._rule

    @property
    @data_field
    def count(self) -> int:
        return len(self._violations)

    @property
    @data_field
    def candidate_count(self) -> int:
        """How many of its violations are candidates: places a rule that requires a judge listed for a reading, which
        nothing has decided are wrong, so they are shown as candidates and left out of the count of violations."""
        return sum(1 for violation in self._violations if violation.is_candidate)

    @property
    @data_field
    def violations(self) -> list[ReportedViolation]:
        """Each violation of the rule, with what its Fix and False send."""
        return [ReportedViolation(self._fidelity, self._rule, violation, self._report_path, self._session_file, self._node_paths.get(violation.node_id, "")) for violation in self._violations]

    @property
    @data_field
    def fix_prompt(self) -> str:
        """Fix every violation of the rule the report found, read from the report itself."""
        return _in_session(f"Fix all violations of {self._rule.slug} found in this report: {self._report_path}. {_EVERY_FORMAT} {_KEEP_BEHAVIOUR}", self._session_file)

    def within(self, place: PurePosixPath, nodes: set[str]) -> ReportRule:
        """This rule holding only its violations in place, a file or a folder named from the project: each on one of
        nodes, the nodes the graph places there, or naming a file there."""
        inside = [violation for violation in self._violations if (violation.node_id and violation.node_id in nodes) or PurePosixPath(violation.location) == place or place in PurePosixPath(violation.location).parents]
        return ReportRule(self._fidelity, self._rule, inside, self._report_path, self._session_file, self._node_paths)

    @property
    def identity(self) -> tuple:
        """A saved graph holds its whole practice's hits, so two fidelities of one practice report the same broken rule."""
        return (self._rule.slug, *((violation.practice, violation.location, violation.line, violation.message) for violation in self._violations))


class ReportSource:
    """Where a report was read from: its path from the project, or the reports folder of several, and its text."""

    def __init__(self, path: str = "", text: str = "") -> None:
        self.path = path
        self.text = text


class SavedGraphStanding:
    """Whether the graph a validation checked is saved beside its report, and whether it was saved in a shape the graph
    no longer writes: either way the graph's rules are missing from the report."""

    def __init__(self, has_saved_graph: bool = False, is_out_of_date: bool = False) -> None:
        self.has_saved_graph = has_saved_graph
        self.is_out_of_date = is_out_of_date


class Report:
    """The rules a validation found broken. With no report it is empty, and it says when it has no saved graph, or its
    saved graph is in a shape the graph no longer writes, because the graph's rules are then missing from it. A report
    whose validate never finished says so, and lists no rules, since it has no result to list them from."""

    def __init__(self, source: ReportSource | None = None, rules: list[ReportRule] | None = None, standing: SavedGraphStanding | None = None, is_finished: bool = True, gone_count: int = 0) -> None:
        source = source or ReportSource()
        self._gone_count = gone_count
        standing = standing or SavedGraphStanding()
        self._is_finished = is_finished
        self._path = source.path
        self._text = source.text
        self._rules = list(rules or [])
        self._accepted: list[ReportRule] = []
        self._has_saved_graph = standing.has_saved_graph
        self._is_out_of_date = standing.is_out_of_date

    @classmethod
    def from_reports(cls, folder: str, reports: list[Report]) -> Report:
        """Every rule broken in reports, each listed once though two fidelities' reports share it, the latest first."""
        rules = {rule.identity: rule for report in reversed(reports) for rule in report.rules}
        accepted = {rule.identity: rule for report in reversed(reports) for rule in report.accepted}
        standing = SavedGraphStanding(all(report.has_saved_graph for report in reports), any(report.is_out_of_date for report in reports))
        is_finished = all(report.is_finished for report in reports)
        gone = sum(report.gone_count for report in reports)
        return cls(ReportSource(folder), list(reversed(rules.values())), standing, is_finished, gone).leaving_out(list(reversed(accepted.values())))

    def within(self, path: str, nodes: set[str]) -> Report:
        """This report holding only the violations in path, a file or a folder named from the project: each on one of
        nodes, the nodes the knowledge graph places in path in any format they are written in, or whose location names a
        file there, as a judged finding on no node does; a rule with none there is left out, and so is an acceptance, and
        so are the violations of files deleted since, which lie in no path asked for."""
        place = PurePosixPath(path.replace(chr(92), "/").strip("/"))
        rules = [rule.within(place, nodes) for rule in self._rules]
        standing = SavedGraphStanding(self._has_saved_graph, self._is_out_of_date)
        return Report(ReportSource(self._path, self._text), [rule for rule in rules if rule.count], standing, self._is_finished)

    def leaving_out(self, accepted: list[ReportRule]) -> Report:
        """This report saying which violations it leaves out because a person accepted them, under the rule each breaks."""
        self._accepted = list(accepted)
        return self

    @property
    @data_field
    def path(self) -> str:
        return self._path

    @property
    @data_field
    def text(self) -> str:
        return self._text

    @property
    @data_field
    def rules(self) -> list[ReportRule]:
        return list(self._rules)

    @property
    @data_field
    def has_saved_graph(self) -> bool:
        return self._has_saved_graph

    @property
    @data_field
    def is_finished(self) -> bool:
        """Whether the validate that wrote the report saved its result. One still running, or cut off, such as by its
        cdd server restarting, has not, so the board shows it as not finished and offers to validate again, never as a
        report with no violations."""
        return self._is_finished

    @property
    @data_field
    def fix_prompt(self) -> str:
        """Fix every violation the report found: the report already holds them, so the chat reads them there rather than
        from a copy in the message. It names the session of the report's rules' ticket; empty for a report of none."""
        if not self._rules:
            return ""
        return _in_session(f"Fix all violations found in this report: {self._path}. {_EVERY_FORMAT} {_KEEP_BEHAVIOUR}", self._rules[0].session_file)

    @property
    @data_field
    def is_out_of_date(self) -> bool:
        """The saved graph was written in a shape the graph no longer reads, so validating again is the way to its rules."""
        return self._is_out_of_date

    @property
    @data_field
    def violation_count(self) -> int:
        """Graph hits and judged findings together, without the ones a person accepted and without the candidates a
        rule that requires a judge listed, which are no violations until a judge fails them."""
        return sum(rule.count - rule.candidate_count for rule in self._rules)

    @property
    @data_field
    def candidate_count(self) -> int:
        """How many candidates the rules that require a judge listed for a reading, which nobody accepted."""
        return sum(rule.candidate_count for rule in self._rules)

    @property
    @data_field
    def accepted(self) -> list[ReportRule]:
        """The violations a person accepted as they are, under the rule each breaks: left out of the rules and the
        count, and listed so a person can take an acceptance back."""
        return list(self._accepted)

    @property
    @data_field
    def accepted_count(self) -> int:
        """How many violations the report leaves out because a person accepted them."""
        return sum(rule.count for rule in self._accepted)

    @property
    @data_field
    def gone_count(self) -> int:
        """How many violations the report leaves out because the file each names was deleted since the validate: they
        point at nothing, so none is counted or offered to fix, and validating again tells what the files now break."""
        return self._gone_count


class ReportFile:
    """A validation report of one fidelity as the board reads it: the rules it finds broken, with the violations of the
    graph the validation checked, saved beside it, each with the node it was found on. It knows which of its practice's
    rules it answers for, and describes each from its practice, since the saved report points at a rule's text instead
    of copying it."""

    # The report is read from what its fidelity has in one session (output), which lists the reports kept there: that
    # session names the folder the saved graph names its files from, and its repository names the report's files from
    # its top. The sessions of one checkout share the fidelity, so a board reading every ticket's reports in one call
    # reads each from its ticket's own output.

    def __init__(self, report: ValidationReport, output: Fidelity) -> None:
        self._report = report
        self._file = report.file
        self._fidelity = report.fidelity
        self._output = output

    @classmethod
    def from_output(cls, output: Fidelity) -> ReportFile | None:
        """The latest report of output's fidelity in output's session when its validate never finished, so the board says
        so; else the latest that has its result, else its latest; none when it has none. Validate saves a report before
        the agent judges it, so a report with no judgment and no saved graph yet does not hide an earlier one that has
        its result."""
        own = output.validation_reports.listed()
        if not own:
            return None
        latest = cls(own[-1], output)
        if not latest.is_finished:
            return latest
        # Read from the newest back, so a session with hundreds of reports opens only those after the one it answers.
        return next((cls(report, output) for report in reversed(own) if report.has_result), latest)

    @property
    def file(self) -> Path:
        return self._file

    @property
    def version(self) -> str:
        """What changes whenever what this report counts can change: the report itself, which the agent's judgment is
        added to after Validate saves it, the graph saved beside it, the session's reports folder, which a newer
        report of an earlier fidelity joins and so takes over that fidelity's rules, and the project's accepted
        violations, which leave a violation out of the count or bring it back."""
        stamps = [self._changed_at(path) for path in (self._file, self._graph, self._file.parent, self._accepted_violations.file)]
        return ":".join([self._file.name, *map(str, stamps)])

    @property
    def text(self) -> str:
        return self._report.text

    @property
    def has_result(self) -> bool:
        return self._report.has_result

    @property
    def is_finished(self) -> bool:
        return self._report.is_finished

    @property
    def is_judged_failing(self) -> bool:
        """Whether the judgment fails a rule with a finding nobody accepted. The judged files are read, for the content
        an acceptance is matched on, only once the project holds an acceptance: the board asks this on every read."""
        judged = self._judged()
        if not judged:
            return False
        if not self._accepted_violations.holds_any:
            return True
        return bool(self._accepted_violations.open_among([listed.found for findings in judged.values() for listed in findings]))

    @property
    def judged_count(self) -> int:
        """How many findings the validating agent's judgment adds that nobody accepted and whose file is still there:
        violations no graph holds, so the board counts them beside what the session's live graph holds. None for a
        validate that never finished."""
        if not self.is_finished:
            return 0
        findings, _gone = self._still_there(self._judged())
        still_open, _accepted = self._open_and_accepted(findings)
        return sum(rule.count for rule in still_open)

    def report(self) -> Report:
        """The rules broken on the nodes of the saved graph, then each rule the agent's judgment fails that the graph did
        not hit, each without the violations a person accepted, which the report lists apart. The candidates of a rule
        that requires a judge give way to the judgment's findings on that rule, since the judge has then read them. A
        saved graph in a shape the graph no longer writes gives no rules, and the report says it is out of date. A report
        whose validate never finished gives no rules, and says it is not finished. A violation in a file deleted since
        the validate points at nothing, so it is left out and counted apart (``gone_count``)."""
        if not self.is_finished:
            return Report(self._source, [], is_finished=False)
        has_graph = self._graph.is_file()
        graph_hits = self._graph_hits()
        findings = self._judged()
        graph_hits = {rule: hits for rule, hits in graph_hits.items() if rule not in findings or not all(hit.found.is_candidate for hit in hits)}
        graph_hits, gone_hits = self._still_there(graph_hits)
        findings, gone_findings = self._still_there(findings)
        graph_rules, accepted_hits = self._open_and_accepted(graph_hits)
        hit = {rule.rule.slug for rule in graph_rules}
        judged, accepted_findings = self._open_and_accepted({rule: listed for rule, listed in findings.items() if rule not in hit})
        standing = SavedGraphStanding(has_graph, has_graph and self._is_out_of_date)
        return Report(self._source, graph_rules + judged, standing, gone_count=gone_hits + gone_findings).leaving_out(accepted_hits + accepted_findings)

    def named_files(self) -> list[str]:
        """The files this report's violations name, graph hits and judged findings, each once as a path from the project:
        what a deletion since the validate can take a violation away from."""
        if not self.is_finished:
            return []
        listed = [each for by_rule in (self._graph_hits(), self._judged()) for violations in by_rule.values() for each in violations]
        return sorted({each.shown.location for each in listed if each.shown.location})

    def _still_there(self, by_rule: dict[str, list[ListedViolation]]) -> tuple[dict[str, list[ListedViolation]], int]:
        """by_rule without the violations whose file was deleted since the validate, and how many those were."""
        kept: dict[str, list[ListedViolation]] = {}
        gone = 0
        for rule, listed in by_rule.items():
            there = [each for each in listed if self._is_there(each.shown)]
            gone += len(listed) - len(there)
            if there:
                kept[rule] = there
        return kept, gone

    def _is_there(self, shown: Violation) -> bool:
        """Whether the file shown names, a path from the project, is there; a violation that names no file is."""
        return not shown.location or (self._repo.root / shown.location).exists()

    @property
    def _source(self) -> ReportSource:
        """Where the report was read from: its path from the project, and its text."""
        return ReportSource(self._repo.path_from_top(self._file), self.text)

    def accept(self, asked: Violation) -> None:
        """Accept the violation this report shows as asked, so no later report, validate, or count names it while it
        stays the same. *ViolationNotInReportError* when the report lists no such violation."""
        self._accepted_violations.accept(self._listed_as(asked).found)

    def reopen(self, asked: Violation) -> None:
        """Take back the acceptance of the violation this report shows as asked, so it is reported again."""
        self._accepted_violations.reopen(self._listed_as(asked).found)

    def _listed_as(self, asked: Violation) -> ListedViolation:
        """The violation of this report, a graph hit or a judged finding, shown as asked."""
        every = [listed for by_rule in (self._graph_hits(), self._judged()) for violations in by_rule.values() for listed in violations]
        found = next((listed for listed in every if listed.is_shown_as(asked)), None)
        if found is None:
            raise ViolationNotInReportError(asked, self._file)
        return found

    def _open_and_accepted(self, by_rule: dict[str, list[ListedViolation]]) -> tuple[list[ReportRule], list[ReportRule]]:
        """The rules of by_rule with the violations nobody accepted, and the same rules with the accepted ones; a rule
        with none of a kind is left out of that kind."""
        still_open: list[ReportRule] = []
        accepted: list[ReportRule] = []
        for name, listed in by_rule.items():
            left_out = self._accepted_violations.accepted_among([violation.found for violation in listed])
            is_left_out = [any(violation.found is found for found in left_out) for violation in listed]
            for rules, wanted in ((still_open, False), (accepted, True)):
                shown = [violation.shown for violation, out in zip(listed, is_left_out) if out is wanted]
                if shown:
                    rules.append(ReportRule(self._fidelity, self._rule_named(name), shown, self._source.path, self._output.session_file, self._node_paths))
        return still_open, accepted

    @cached_property
    def _accepted_violations(self) -> AcceptedViolations:
        return self._session.accepted_violations

    @property
    def _practice(self) -> PracticeGuidance:
        return self._fidelity.practice_guidance

    @property
    def _session(self) -> Session:
        return self._output.practice.session

    @property
    def _repo(self) -> Repo:
        return self._session.repo

    @property
    def _workpath(self) -> Path:
        """The folder the saved graph names its files from: the session's workpath, else the repository's top."""
        return Path(self._session.workpath or self._repo.root).resolve()

    @property
    def _graph(self) -> Path:
        return self._report.saved_graph

    @cached_property
    def _answered_rules(self) -> list[Rule]:
        """The rules this report answers for: its practice's shared rules, its fidelity's own, and every earlier
        fidelity's but those an earlier fidelity's newer report answers for."""
        earlier = [rule for fidelity in self._earlier_fidelities if not self._has_newer_report(fidelity) for rule in fidelity.rules]
        return [*self._practice.rules, *earlier, *self._fidelity.rules]

    @property
    def _described_rules(self) -> list[Rule]:
        """Every rule of the practice, its fidelity's own last: a saved graph holds the whole practice's hits, so every
        fidelity's rules count, and a rule two fidelities share is described as this one describes it."""
        return [*self._practice.every_rule, *self._fidelity.rules]

    @property
    def _earlier_fidelities(self) -> list[FidelityGuidance]:
        """The fidelities of this report's practice that come before its fidelity."""
        fidelities = list(self._practice.fidelities)
        names = [fidelity.name for fidelity in fidelities]
        return fidelities[:names.index(self._fidelity.name)] if self._fidelity.name in names else []

    def _has_newer_report(self, earlier: FidelityGuidance) -> bool:
        """Whether an earlier fidelity was validated after this report was written, so its own report answers for its rules."""
        latest = ReportFile.from_output(self._output.practice.of_fidelity(earlier))
        return latest is not None and latest.is_finished and latest._report.is_newer_than(self._report)

    def _rule_named(self, name: str) -> Rule:
        """The rule a graph hit or a judgment names, as this report's fidelity describes it; a rule no fidelity
        describes has its name alone."""
        return next((rule for rule in reversed(self._described_rules) if rule.slug == name), None) or Rule(name, "")

    def _graph_hits(self) -> dict[str, list[ListedViolation]]:
        """Each graph hit this report answers for, under its rule, as the saved graph names it and as the report shows it;
        read once, since counting the violations and naming their files both ask. None while no graph is saved beside
        the report, or it is saved in a shape the graph no longer writes, so every read of the report, an acceptance's
        included, answers from its judgment alone."""
        if not self._graph.is_file() or self._is_out_of_date:
            return {}
        return self._listed_graph_hits

    @cached_property
    def _is_out_of_date(self) -> bool:
        """Whether the graph saved beside the report is in a shape the graph no longer writes, which a validate run
        again replaces; asked only while the graph is there."""
        try:
            self._checked_graph
        except SavedGraphOutdated:
            return True
        return False

    @cached_property
    def _listed_graph_hits(self) -> dict[str, list[ListedViolation]]:
        return {name: [ListedViolation(hit, self._violation_of(hit)) for hit in hits] for name, hits in self._hits_by_rule().items()}

    @cached_property
    def _node_paths(self) -> dict[str, str]:
        """The path of each node the graph saved beside the report keeps, by its id: the nodes its violations and its
        judgment's findings were found on. None while no graph is saved there, or it is in a shape no longer read."""
        if not self._graph.is_file() or self._is_out_of_date:
            return {}
        return {node.node_id: node.path for practice in self._checked_graph.practices.values() for node in practice.nodes if node.path}

    @cached_property
    def _checked_graph(self) -> SavedGraph:
        """The violations of the graph the validation checked, and the overlays it was loaded with, read from beside the
        report once: all a report reads of it, so that is all Validate keeps there. SavedGraphOutdated when it was saved
        in a shape the graph no longer writes."""
        return SavedGraph.from_file(self._graph)

    def _hits_by_rule(self) -> dict[str, list[Violation]]:
        """The hits on the rules this report answers for: a saved graph holds its whole practice's hits. A rule no
        fidelity describes belongs to none, so every report keeps it."""
        found = self._checked_graph.violations([self._practice.key])
        answered = {rule.slug for rule in self._answered_rules}
        described = {rule.slug for rule in self._described_rules}
        scanned = self._scanned_rules()
        return {name: rule_hits for name, rule_hits in Violation.by_rule(found).items() if name in scanned and (name in answered or name not in described)}

    def _scanned_rules(self) -> set[str]:
        """The rules a scanner checks now, with the overlays the graph was saved with; a saved graph keeps the hits of a
        scanner deleted since it was saved. The patterns the session's project works with answer, as its graph would,
        without making the session's whole graph, which a board read of every ticket would otherwise make for each."""
        return set(self._session.pattern_overlays.checks_of(self._practice, self._checked_graph.overlays))

    def _judged(self) -> dict[str, list[ListedViolation]]:
        """Each rule the judgment fails, once however many judged files fail it, with its findings on the nodes they
        judge, as the graph saved beside the report keeps them (``JudgedFindings``), each at its judged file's line. A
        finding is accepted as its judge names it, on the content of its line, so an acceptance holds however the judged
        node is read again."""
        findings: dict[str, list[ListedViolation]] = {}
        for judged in JudgedFindings(self._report, self._repo.root, self._workpath).violations:
            shown = judged.quoted_from(judged.location, Source.from_root(str(self._repo.root), Location(self._file_in_repository(judged.location), judged.line)))
            named = Violation(FoundBy(judged.rule), judged.message, Location(judged.location, judged.line))
            findings.setdefault(judged.rule, []).append(ListedViolation(named, shown))
        return findings

    def _violation_of(self, hit: Violation) -> Violation:
        """A hit as the saved graph names it, at its node's Source: the node's file under the folder its practice read
        it from, which the saved graph keeps, named from the project with the lines around it."""
        root = self._source_root_of(hit)
        return hit.quoted_from(self._repo.path_from_top(root / hit.location), Source.from_root(str(root), Location(hit.location, hit.line, hit.end_line)))

    def _source_root_of(self, hit: Violation) -> Path:
        """The folder the practice that found hit read its node's file from, as the saved graph keeps it; the workpath
        for a practice saved with none. Found on disk once for each practice, not for each of its hits."""
        if hit.practice not in self._source_roots:
            saved = self._checked_graph.practices.get(hit.practice)
            root = saved.root_in(self._workpath) if saved is not None else self._workpath
            self._source_roots[hit.practice] = Path(root).resolve()
        return self._source_roots[hit.practice]

    @cached_property
    def _source_roots(self) -> dict[str, Path]:
        """The folder each practice's hits were read from, by practice, as each is found."""
        return {}

    def _file_in_repository(self, location: str) -> str:
        """The file location names, as a path from the repository's top; the top itself, ``.``, which is no file, for a
        location outside the repository, so no file outside it is read."""
        root = self._repo.root
        target = (root / location).resolve()
        return target.relative_to(root).as_posix() if root in target.parents else "."

    def _changed_at(self, path: Path) -> int:
        """When path was last written, in nanoseconds; none while it is not there."""
        return path.stat().st_mtime_ns if path.exists() else 0
