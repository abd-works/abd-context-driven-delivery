"""Validate and create_rule — run on each listed guidance."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

from harness.guidance.guidance import FidelityGuidance, Guidance
from harness.guidance_actions import GuidanceArg, GuidanceAction
from harness.guidance.action_catalogue import CHECKS, STEP, on_stage
from harness.agent_tools import agent_instructions, agent_toolset
from harness.agent_tools.tool_call import ToolCall
from harness.annotations.annotation import noDeploy
from harness.installation.files import skill
from harness.mcp.mcp_annotations import long_call, mcp
from harness.guidance.rule import Rule

from cdd_guidance.actions.validate.checked_fidelity import CheckedFidelity
from cdd_guidance.actions.validate.checked_graph import CheckedGraph, NamedToCheck
from cdd_guidance.actions.validate.report_text import ReportText

if TYPE_CHECKING:
    from space.session.practices.practice_session_output import FidelitySessionOutput
    from space.session.session import Session

_VALIDATE_MARKDOWN = Path(__file__).with_name("validate.md").read_text(encoding="utf-8")

# How many graph hits a validate line in the session log names; the report holds every one.
_LOGGED_VIOLATIONS = 40


class UnknownRule(ValueError):
    """A validate call named a rule none of its listed guidance checks. The message lists the rules there are."""

    def __init__(self, rule: str, rules: list[str]) -> None:
        super().__init__(f"no rule {rule!r} among the rules the listed guidance checks; the rules are {', '.join(rules)}")
        self.rule = rule
        self.rules = tuple(rules)


@agent_toolset
class Validate(GuidanceAction):
    """Validate artifacts for the listed guidance."""

    def __init__(self, session: Session | None = None, call: ToolCall | None = None) -> None:
        super().__init__(session, call)
        # What this call checks, made by each validate; the cdd server makes a new action for each call.
        self._graph: CheckedGraph | None = None
        self._report_of: ReportText | None = None
        # The one rule this call names, read once from the listed guidance; none when it walks every rule.
        self._rule: Rule | None = None

    @on_stage(2, STEP, CHECKS)
    @long_call
    @mcp
    @skill
    @agent_instructions
    def validate(
        self,
        guidance: GuidanceArg,
        rule: str | None = None,
        graph: bool | str | list[str] | None = None,
        paths: list[str] | None = None,
        judge_all: bool = False,
        edited_only: bool = False,
        whole: bool = False,
    ) -> str:
        """Check artifacts against rules.
        rule: the name of one rule to check, such as verb-noun-format. A name none of the listed guidance checks is refused. Omit it to walk each guidance's rules.
        graph: true for the session's graph (graph.json in the session's own folder, created for the session and loaded
        when it is missing), or path(s) to graph_return_nodes JSON
        or a saved graph.json. When set, append a graph-rule report for each guidance's practice and still run AI validation.
        paths: the files or folders being edited, named from the project's root or absolute (e.g. src/my-paradise/order.ts).
        For graph-backed guidance, the session's graph is refreshed with exactly these files as they are now and its rules
        run on them; the saved graph is not read or rebuilt. A path that is not there, or not under the session's root, is refused.
        With no paths and no graph file, the folders holding the fidelity's written output are checked, narrowed to what the
        session's areas hold once it has areas; when they hold none of them, the call is refused. A graph rule of scope
        all runs over the whole working copy whatever paths are given, and what it finds outside them is reported, marked.
        judge_all: true to run the judged pass, which lists for the judge the candidates of the judged rules of scope all,
        over the whole working copy. Without it those rules list their candidates inside paths only; checked rules run on
        every validate.
        edited_only: true to check paths alone, as the check after each edit does: the session's graph refreshes just
        them as it stands, without reading the whole working copy first, so a rule of scope all compares them only with
        what the graph already holds. judge_all still reads the whole.
        whole: true to check everything the fidelity has written in the repository, though the session has areas. Set it
        only when the person asks for the whole repository, since another part of it is another session's work."""
        self._work_on(guidance)
        self._rule = self._rule_named(rule, paths)
        self._check(NamedToCheck(paths, graph, self.call, judge_all, edited_only, whole))
        report = self._report_released(graph_named=bool(graph))
        return report

    def _rule_named(self, name: str | None, paths: list[str] | None) -> Rule | None:
        """The rule name names among the rules the listed guidance checks, each at the fidelity this call works at, and
        the rules of the patterns the work at paths is held to; none when the call names none. A name none of them has
        raises *UnknownRule*, before anything is checked or saved."""
        if not name:
            return None
        guidance = [self.work.at_fidelity(item) for item in self.listed() if isinstance(item, Guidance)]
        rules = [*(rule for worked in guidance for rule in worked.checked_rules()), *self.brief.pattern_rules(paths)]
        found = next((rule for rule in rules if rule.slug == name), None)
        if found is None:
            raise UnknownRule(name, list(dict.fromkeys(rule.slug for rule in rules)))
        return found

    def _report_released(self, graph_named: bool) -> str:
        """The report, saved, with this call's claim on its checked graph ended once it is saved or has failed: a newer
        report of its fidelity may then drop the graph, as it drops every earlier one."""
        try:
            return self._saved(self._report(graph_named))
        finally:
            self._graph.reports.release()

    def _saved(self, report: str) -> str:
        """Save the report into this call's report files, with the violations of the graph it checked beside them, and
        answer the call with report, the report as the judge reads it, and where it was saved. The saved report points
        at each rule's text instead of copying it, and leaves out how to judge, which the judge has here."""
        self._graph.save(self._report_of.for_saving())
        return f"{report}\n\nValidation report for these artifacts: {self._graph.reports.where()}"

    def _check(self, to_check: NamedToCheck) -> None:
        """Claim this call's report files and build, or read, the graph it checks beside them."""
        checked = [CheckedFidelity(self.session, fidelity, to_check.follows_areas) for fidelity in self._fidelities()]
        self._graph = CheckedGraph(self.session, checked, to_check)
        guidance = [self.work.at_fidelity(item) for item in self.listed() if not isinstance(item, str)]
        self._report_of = ReportText([item for item in guidance if item not in self._graph.outside_areas], self._graph, self._rule)

    def _report(self, graph_named: bool) -> str:
        """The report: how to validate, what the judge judges, the graph's violations, each listed guidance's rules
        (or the one rule named), and the overlaid patterns' rules."""
        sections = [
            _VALIDATE_MARKDOWN,
            self._judging_instruction(),
            self._graph_section(graph_named),
            *self.run(self._rules_text, action="validate"),
            self._overlay_section(),
        ]
        return "\n\n".join(section for section in sections if section)

    def _graph_section(self, graph_named: bool) -> str:
        """The graph rules' report when this call checks a graph; when it named one and none was found, how to make one."""
        if self._graph.files:
            return self._graph_and_ai_rule_report()
        if not graph_named:
            return ""
        return (
            "No saved graph found. Run graph.load_working_copy on the session's folder, which saves "
            "graph.json in the session's folder, or pass graph as a path to graph_return_nodes JSON."
        )

    def _rules_text(self, worked: Guidance | str) -> str:
        """What the judge checks worked against: the text itself, the one rule named, or the fidelity's rules; none
        when the graph's report already gives them, or when nothing of the fidelity was checked."""
        if isinstance(worked, str):
            return worked
        if self._graph.files or worked in self._graph.outside_areas:
            return ""
        if self._rule is not None:
            return self._rule.validate() if self._rule in worked.checked_rules() else ""
        return worked.checked_rules_text(self.brief.replaced_rules(self._graph.edited or self._graph.files_built_from))

    def _overlay_section(self) -> str:
        """The rules of the patterns the checked content was generated with; none when it names none. A call that names
        one rule gets that rule alone, when it is a pattern's, and no other pattern rule."""
        checked = self._graph.edited or self._graph.files_built_from
        if self._rule is not None:
            return self._rule.validate() if self._rule in self.brief.pattern_rules(checked) else ""
        overlay_rules = self.brief.overlay_rules(checked)
        if not overlay_rules:
            return ""
        return f"Judge the work against these overlaid patterns' rules too, as you judge the practices' rules.\n\n{overlay_rules}"

    def _fidelities(self) -> list[FidelityGuidance]:
        """The fidelity each listed guidance is validated at. A listed practice is the one this action's session holds,
        so its fidelity's reports go to that session; an item with no current fidelity, or no practice a session works
        on, has none."""
        items = [item for item in self.listed() if not isinstance(item, str)]
        worked = [(item, self.work.fidelity_of(item)) for item in items]
        return [fidelity for item, fidelity in worked if fidelity is not None and self.session_practice(item) is not None]

    def _judging_instruction(self) -> str:
        """What the judge judges for each listed guidance: at a model or code fidelity with a graph, the graph validate
        built; otherwise the checked format's files. Validate checks one format of each fidelity, the one the guidance
        names, else the one its fidelity last used, else the fidelity's default: the formats mirror each other, so
        checking every one reports each finding once per format."""
        sentences = [
            self._graph_judging(self._graph.judged_files(on_graph=True)),
            self._files_judging(self._graph.judged_files(on_graph=False)),
        ]
        return "\n\n".join(sentence for sentence in sentences if sentence)

    def _graph_judging(self, judged: str) -> str:
        """How to judge the fidelities judged on the graph, whose checked files are judged; none when there are none."""
        if not judged:
            return ""
        return (
            f"Judge the graph validate built from the checked format's files ({judged}), "
            f"saved at {', '.join(str(path) for path in self._graph.files)}: its classes, operations, parameters, "
            "properties, relationships, and dependencies, against each rule. Read a file only to see what a node "
            "stands for; whether a model document matches the code is a separate, secondary check."
        )

    def _files_judging(self, judged: str) -> str:
        """How to judge the fidelities judged on their files, the judged ones; none when there are none."""
        if not judged:
            return ""
        return (
            f"Judge only the checked format's files ({judged}). The other formats mirror "
            "them, so judging those too reports every finding twice."
        )

    def _graph_and_ai_rule_report(self) -> str:
        self._log_graph_validation(self._graph.violations())
        return self._report_of.for_judge()

    def _log_graph_validation(self, found: list) -> None:
        """Name each graph violation on the call's validate line, which the session board reads as the fidelity's
        validate having failed. A candidate of a rule that requires a judge is no violation, so it is left out: the
        judgment fails the rule when the reading finds it broken."""
        violations = [violation for violation in found if not violation.is_candidate]
        if self.work.text is not None or not violations:
            return
        synopsis = [
            f"graph-rule {violation.rule} {violation.location}:{violation.line or ''}"
            for violation in violations[:_LOGGED_VIOLATIONS]
        ]
        if len(violations) > _LOGGED_VIOLATIONS:
            synopsis.append(f"graph-rule … and {len(violations) - _LOGGED_VIOLATIONS} more")
        for worked in self._checked_outputs():
            self.log.validation(worked, synopsis)
        # This line is the call's validate line; the session board reads the latest one, so no clean line may follow.
        self._logged_session_action = "validate"

    def _log(self, action: str) -> None:
        """A validate line names each listed practice, which logs its own; any other action logs as every action does."""
        if action != "validate":
            super()._log(action)
            return
        self._log_validation_to_session()

    def _log_validation_to_session(self) -> None:
        if self.work.text is not None:
            return
        for worked in self._checked_outputs():
            self.log.validation(worked, [])

    def _checked_outputs(self) -> list[FidelitySessionOutput]:
        """What each fidelity this call checked has in the session: a fidelity the session's areas hold no file of gets no
        validate line, which would read as its files passing."""
        outside = self._graph.outside_areas if self._graph is not None else []
        return [worked for worked in self._worked_fidelities() if worked.fidelity not in outside]

    @noDeploy
    @mcp
    @skill
    @agent_instructions
    def create_rule(self, guidance: GuidanceArg, failed: str = "", wanted: str = "") -> str:
        """Add a named rule to each listed guidance from a failed example and the wanted behavior. Then validate the asset with that rule so the same mistake is detected.
        failed: path to the example that broke. Pass the file. Do not paste its body.
        wanted: path to the behavior the rule must require. Pass the file. Do not paste its body."""
        self._work_on(guidance)

        def on(item) -> str:
            if isinstance(item, str):
                return ""
            return "\n\n".join(part.strip() for part in (str(item.examples or ""), item.templates or "") if part.strip())

        self.run(on, action="create_rule")
        return (
            "Write a new named rule into this tool. "
            "Then run collection validate on the asset and detect a failure "
            "that matches the Mistake."
        )
