"""The graph one validate call checks, and the files it is built from."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING

from harness.agent_tools.tool_call import ToolCall
from harness.guidance.guidance import FidelityGuidance, PracticeGuidance
from harness.guidance.stages import HARDENING
from harness.graph.saved_graph import SavedGraph
from harness.graph.violation import Violation

from cdd_guidance.actions.validate.checked_fidelity import CheckedFidelity
from cdd_guidance.actions.validate.report_files import ReportFiles


if TYPE_CHECKING:
    from space.session.session import Session


@dataclass(frozen=True)
class NamedToCheck:
    """What one validate call names to check: the files being edited (paths), the call naming them, which says where a
    graph build runs, none in process; whether it asks for the judged pass (judge_all), which lists the candidates of the judged rules that
    run over the whole working copy; and whether it checks the edited files alone (edited_only), as the check after
    each edit does, refreshing just them in the graph as it stands without reading the whole working copy first. whole
    checks everything the listed fidelities have written, though the session has areas."""

    paths: list[str] | None = None
    call: ToolCall | None = None
    judge_all: bool = False
    edited_only: bool = False
    whole: bool = False

    @property
    def follows_areas(self) -> bool:
        """Whether what the fidelities have written is narrowed to the session's areas: a call that names a file checks
        what it names, and one that asks for the whole checks everything."""
        return not self.paths and not self.whole

    @property
    def joins(self) -> bool:
        """Whether the check joins the after-edit checks waiting for the graph, reading the edited files alone in the
        graph as it stands: only a call that checks the edited files alone, and never the judged pass, which lists
        candidates over the whole."""
        return self.edited_only and not self.judge_all


class NothingInAreas(ValueError):
    """A validate named no file, and the session's areas hold none of the fidelities it lists: it would check nothing
    and read as if they had passed."""

    def __init__(self, fidelities: list[str]) -> None:
        self.fidelities = fidelities
        super().__init__(
            f"nothing was checked: the session's areas hold no file of {', '.join(fidelities)}. Name the files to check in "
            "paths, put the nodes written there in an area with session.add_to_area, or pass whole: true to check "
            "everything written in the repository."
        )


class CheckedGraph:
    """The graph a validate call checks: the checkout's graph, checked at just the files the call names, or at the
    folders its fidelities have written when it names none, narrowed to the session's areas once it has any, its nodes
    there written beside the call's reports. Graph node files are named from the session's root, so every path is kept
    that way here too.

    It holds each fidelity the call checks (its *CheckedFidelity*), which says the format the call checks and where each
    of its formats is written, and the report files it claims for them, which it saves the call's report into."""

    def __init__(self, session: Session, checked: list[CheckedFidelity], to_check: NamedToCheck) -> None:
        self._session = session
        self._call = to_check.call
        self._checked_fidelities = list(checked)
        self._judge_all = to_check.judge_all
        self._joins = to_check.joins
        # Read now, so a path that is not there is refused before the call claims any report file.
        self._named_paths = self._from_session_root(to_check.paths)
        self._edited = self._edited_in_checked_format()
        self._built_from = self._graph_prefixes()
        self._outside_areas = self._found_outside_areas()
        # A fidelity nothing is checked of saves no report and records no run, which would read as its files passing.
        self._checked_fidelities = [each for each in self._checked_fidelities if each.fidelity not in self._outside_areas]
        self._reports = ReportFiles(session, self._checked_fidelities)
        self._checked: SavedGraph | None = None
        # How many files a practice reads that the check did not read, which the rules that compare files did not see.
        self.files_left = 0
        try:
            self._files: list[Path] = self._graph_files()
        except BaseException:
            # The call ends here, so its claim on its checked graph ends with it: it is logged and raised as it was.
            self._reports.release()
            raise

    @property
    def session(self) -> Session:
        return self._session

    @property
    def edited(self) -> list[str]:
        """The paths the call names in the checked format, from the session's root."""
        return list(self._edited)

    @property
    def files_built_from(self) -> list[str]:
        """The files and folders the graph is built from, from the session's root; none for a graph the call names."""
        return list(self._built_from)

    @property
    def files(self) -> list[Path]:
        """The graph file this call checks, written where its reports keep the call's graph; none when nothing was
        checked."""
        return list(self._files)

    @property
    def reports(self) -> ReportFiles:
        return self._reports

    def save(self, text: str) -> None:
        """Save text, the call's report, into each claimed report file, with the violations of the graph this call
        checked kept beside each under the same name, and record each in the session's violation history: the hits its
        fidelity's practice found in the files the call checked, accepted or not. The report's text is written last, so
        a call cut off before then leaves each report saying it has not finished. Once the history holds the run, which
        folds in the judgment of the run before it, each fidelity keeps only its new report and the one before it."""
        for checked in self._checked_fidelities:
            self.save_at(checked.report.saved_graph)
        self._reports.save(text)
        history = self._session.folder.violation_history
        for checked in self._checked_fidelities:
            history.record(checked.report, self.found_by(checked.fidelity), self._built_from)
        self._reports.drop_older()

    @property
    def _checked_files(self) -> set[str]:
        return {file for checked in self._checked_fidelities for file in checked.checked_files}

    @property
    def _other_format_files(self) -> set[str]:
        return {file for checked in self._checked_fidelities for file in checked.other_format_files}

    def _edited_in_checked_format(self) -> list[str]:
        """The paths the call names in the checked format, from the session's root."""
        other_formats = self._other_format_files
        return [path for path in self._named_paths if path not in other_formats]

    def _graph_prefixes(self) -> list[str]:
        """The files the graph is checked at: the paths the call names in the checked format, with the folders holding
        what each fidelity named only in formats it does not check has written, as a call listing that fidelity alone
        checks; else the folders holding what each graph-backed fidelity has written."""
        written = self._from_session_root(self._written_by(self._checked_as_written))
        return [*self._edited, *(folder for folder in written if folder not in self._edited)]

    @property
    def _checked_as_written(self) -> list[CheckedFidelity]:
        """The fidelities the call names no file of in the format it checks, so it checks what each has written."""
        if self._edited:
            return [checked for checked in self._checked_fidelities if checked.is_named_only_in_other_formats(self._named_paths)]
        return self._checked_fidelities

    def _found_outside_areas(self) -> list[FidelityGuidance]:
        """The fidelities the session's areas hold no file of, when the call checks what is written in them; refused
        (*NothingInAreas*) when that is every one, since the call would check nothing."""
        outside = [checked.fidelity for checked in self._checked_as_written if checked.follows_areas and not checked.written_folders]
        if outside and len(outside) == len(self._checked_fidelities):
            raise NothingInAreas([fidelity.slug for fidelity in outside])
        return outside

    @property
    def outside_areas(self) -> list[FidelityGuidance]:
        """The fidelities the call lists and checks nothing of, since it names no file and the session's areas hold none
        of theirs: what it answers says nothing about them."""
        return list(self._outside_areas)

    def violations(self) -> list[Violation]:
        """The listed practices' violations in the graph this call checks that nobody accepted: what the call reports,
        counts, and logs."""
        return self._session.accepted_violations.open_among(self.found())

    def accepted(self) -> list[Violation]:
        """The violations the graph found that a person accepted as they are, which the call leaves out of its report
        and counts there."""
        return self._session.accepted_violations.accepted_among(self.found())

    def found(self) -> list[Violation]:
        """The listed practices' violations in the graph this call checks, accepted or not: those in the files it was
        built from, and, of a rule that runs over the whole working copy, those anywhere, its candidates outside those
        files only when the call asks for the judged pass."""
        keys = [checked.fidelity.practice_guidance.key for checked in self._checked_fidelities]
        found = self._checked.violations(keys) if self._checked is not None else []
        written_in_paths = self._nodes_written_in_paths(keys)
        found = [violation for violation in found if violation.is_reported_for(self._built_from, self._judge_all) or violation.node_id in written_in_paths]
        found = self._on_session_stories(found)
        return self._in_one_format(found)

    def _in_one_format(self, found: list[Violation]) -> list[Violation]:
        """The violations of one format: those in the files of a format the call does not check are dropped only when
        the graph also found some in the checked format's files, so a finding is not reported once for each mirror. A
        graph that reads only the other format, as it reads a model from its markdown while drawio is checked, keeps
        what it found there, which is then no copy of anything."""
        if not any(violation.location in self._checked_files for violation in found):
            return found
        other_formats = self._other_format_files
        return [violation for violation in found if violation.location not in other_formats]

    def _on_session_stories(self, found: list[Violation]) -> list[Violation]:
        """The violations inside the work's scope, when the session's ticket links its stories by their paths: on
        those stories and on everything held under them. A violation on a node of a type a checked practice scopes by stories
        (``PracticeNodeTypes.scope_types``, such as the story map's epics, stories, scenarios, steps, and examples)
        that lies outside them is another increment's work and is left out; files, and every other node, are already
        scoped by the paths the call names."""
        stories = self._session.story_paths
        if not stories or self._checked is None:
            return found
        outside: set[str] = set()
        for practice in self._scoped_practices:
            saved = self._checked.practices.get(practice.key)
            scope = practice.reading.types.scope_types
            if saved is not None and scope:
                outside |= saved.outside(stories, scope)
        return [violation for violation in found if violation.node_id not in outside]

    @property
    def _scoped_practices(self) -> list[PracticeGuidance]:
        """The practices whose violations the call reports: those of the fidelities it checks, else every practice of
        the session, as a call that names only graph files reports every practice's violations."""
        checked = list({id(practice): practice for practice in (each.fidelity.practice_guidance for each in self._checked_fidelities)}.values())
        return checked or [output.guidance for output in self._session.practices.every]

    @property
    def unread(self) -> list[str]:
        """The paths the call names, or those of the session's areas when it names none, that gave the graph it built
        from them no node of a listed practice, such as a sketch or a document no graph reading reads: no graph rule ran
        on them, so a report with no violation says nothing about them."""
        if self._checked is None:
            return []
        keys = [checked.fidelity.practice_guidance.key for checked in self._checked_fidelities]
        practices = [self._checked.practices[key] for key in keys if key in self._checked.practices]
        return [path for path in self._asked_for if not any(node.is_in([path]) for practice in practices for node in practice.nodes)]

    @property
    def _asked_for(self) -> list[str]:
        """The paths the call names in the checked format, else those of the session's areas it checks instead."""
        if self._edited:
            return self._edited
        return self._built_from if any(checked.follows_areas for checked in self._checked_as_written) else []

    def _nodes_written_in_paths(self, keys: list[str]) -> set[str]:
        """The ids of the nodes of the practices keys names that are written in one of the files the graph was built
        from besides their own file (``SavedNode.files``), such as a scenario its markdown writes and a story test the
        call names writes again, and of every node held under them, such as that scenario's steps: their violations are
        the named file's too. None for a graph built from no paths."""
        if not self._built_from or self._checked is None:
            return set()
        practices = [self._checked.practices[key] for key in keys if key in self._checked.practices]
        return {
            node_id
            for practice in practices
            for node_id in practice.held_under({node.node_id for node in practice.nodes if node.is_in(self._built_from)})
        }

    @property
    def held_beside(self) -> list[str]:
        """The folders of the other files the session's graph held when this call checked its files, which a rule over a
        whole practice compared them with."""
        return self._checked.held_beside if self._checked is not None else []

    def save_at(self, destination: Path) -> None:
        """Keep the violations of the graph this call checked at destination, beside a report, each with the node it
        was found on, so the board shows the report's violations on their nodes. Only those, since the whole graph of a
        repository runs to a hundred megabytes and the board reads none of the rest. Each of those nodes is kept at its
        path in the session's graph, which a comment on the violation names its node by."""
        if destination in self._files or self._checked is None:
            return
        destination.write_text(self._checked.violated.with_paths_from(self._session.graph).text, encoding="utf-8")

    def found_by(self, fidelity: FidelityGuidance) -> list[Violation]:
        """The violations fidelity's practice found in the graph this call checks, accepted or not: what the session's
        violation history records, so an accepted violation is never recorded as fixed."""
        key = fidelity.practice_guidance.key
        return [violation for violation in self.found() if violation.practice == key]

    def judged_files(self, on_graph: bool) -> str:
        """Each checked format and its files, for the fidelities judged on this call's graph (on_graph) or on their
        files: a model or code fidelity is judged on the graph when the call checks one. The files are the ones the call
        names when it names any, else the ones the fidelity writes in that format."""
        judged = [checked for checked in self._checked_fidelities if (bool(self._files) and checked.fidelity.is_judged_on_graph) == on_graph]
        return "; ".join(checked.judged_files(self._edited) for checked in judged)

    def _graph_files(self) -> list[Path]:
        if self._built_from and self._checked_fidelities:
            return [self._built_at(self._reports.graph_file())]
        return []

    def _built_at(self, destination: Path) -> Path:
        """Check the files the call names in the session's graph, keep the nodes read from them as this call's graph,
        written at destination for the report. The check and the nodes it keeps are one change to the graph
        (``graph.refreshed``), so another call's refresh never comes between them, and each call writes its own file, so
        calls running at once never read each other's report graph.

        The session's graph holds every practice, because one builds on another (DDD building blocks come from the
        clean engineering classes); the report keeps only the listed guidance's practice. A call that checks the edited
        files alone refreshes just them in the graph as it stands, and joins the refreshes of the other after-edit checks
        waiting for the graph, so a burst of edits costs one more build, not one each (defect #129); every other call is
        a whole check of its files, which reads with them what they use and what uses them (*WholeCheck*)."""
        practices = [practice.key for practice in self._scoped_practices]
        self.files_left = self._session.graph.reads.refreshed(self._built_from, destination, joins=self._joins, practices=practices, every_file=not self._joins and self._at_hardening)
        self._checked = SavedGraph.from_file(destination)
        return destination

    @property
    def _at_hardening(self) -> bool:
        """Whether the check is made at hardening: a fidelity it checks is in the Hardening stage, or the session's guidance
        selection selects Hardening, as it does before anyone chose while the session's ticket stands there. Only then, or
        with the guidance panel's Cross-file switch on, do the rules that compare files see every file (the person,
        2026-12-16), so the check begins the read of every file in the background (*EveryFileRead*)."""
        if any(checked.fidelity.stage == HARDENING for checked in self._checked_fidelities):
            return True
        return any(stage.name == HARDENING and stage.is_selected for stage in self._session.guidance.stages)

    @property
    def every_file_said(self) -> str:
        """What the read of every file a check at hardening began says of itself: how far it is while it runs, or that it
        failed; nothing when no read runs, or once it ended well."""
        return self._session.graph.reads.every_file_said

    def _from_session_root(self, paths: list[str] | None) -> list[str]:
        """Each named path as graph node files record it, relative to the session's root.

        A relative path is read from the project's checkout, where the agent works and every path it sees starts. The
        session's files refuse a path that is not there, or not under the session's root: the graph would be built
        from nothing, and its empty report would read as a clean validate."""
        return [self._session.session_files.from_root(item) for item in paths or []]

    @staticmethod
    def _written_by(fidelities: list[CheckedFidelity]) -> list[str]:
        """The folders holding what each of fidelities declares in its checked format and has already written."""
        return sorted({folder for checked in fidelities for folder in checked.written_folders})
