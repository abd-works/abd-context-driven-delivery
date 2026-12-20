"""What each practice and each of its fidelities has in one session: where it writes and the files it declares."""

from __future__ import annotations

import os
from functools import cache
from pathlib import Path, PurePosixPath
from typing import TYPE_CHECKING, Callable, Iterable

from harness.agent_tools import agent_tool, agent_toolset
from harness.agent_tools.agent_tools import noSessionLog, tool_subject
from harness.agent_tools.tool_call import ToolCall
from harness.design_canvas.versions import CanvasVersions
from harness.graph.change_log import FidelityFormat, FormatState
from harness.guidance.declared_outputs import DeclaredFile, DeclaredOutputs
from harness.installation.data_class import data_field, identity, language_adapter
from harness.mcp.mcp_annotations import mcp
from harness.whiteboard import Whiteboard
from harness.installation.context_config import CONTEXT_FOLDER
from harness.markdown import format as markdown_format
from harness.process.answer_reads import HeldForAnswer
from space.session.files.file_manager import DESIGN_CANVAS_KIND, WHITEBOARD_KIND, FileEntry, Publication
from space.session.validation.validation_report import ValidationReports

if TYPE_CHECKING:
    from harness.guidance.guidance import FidelityGuidance, PracticeGuidance
    from harness.guidance.rule import RulesCollection
    from harness.graph.practice_files import PracticeFiles
    from space.session.session import Session
    from space.session.session_record import FidelityFields, PracticeFields

_OUTPUT_PATTERN_MARKS = {"*", "{"}
# The extensions of a code format that writes more than one kind of file; any other writes its format's own extension.
_CODE_EXTENSIONS = {"typescript": (".ts", ".tsx"), "javascript": (".js", ".jsx")}


def code_extensions(label: str) -> tuple[str, ...]:
    """The extensions of the files a code format such as python writes."""
    return _CODE_EXTENSIONS.get(markdown_format.Format(label).name, (markdown_format.Format(label).extension,))


@identity("session_file", "name")
@language_adapter(language="typescript")
@agent_toolset
class Practice:
    """What one practice has in one session: the session's own instance of the practice, which the session's graph
    holds too, whether it is on, the folder it writes under, and the files each of its fidelities declares."""

    def __init__(self, guidance: PracticeGuidance, session: Session) -> None:
        self._guidance = guidance
        self._name = guidance.key
        self._session = session
        # The folder the project's ``.context/config.json`` names for this practice, read once for each answer.
        self._configured_folder = HeldForAnswer[str | None]()
        # What each fidelity has in this session, held once it is first asked for.
        self._fidelities: dict[FidelityGuidance, Fidelity] = {}

    @classmethod
    @tool_subject
    def load(cls, session: str, practice: str, *, call: ToolCall) -> Practice:
        """The practice named practice in the session whose session.json is session, a path from the project the call
        names."""
        return call.session_named(session).practices[practice]

    @property
    @data_field
    def name(self) -> str:
        return self._name

    @property
    def session(self) -> Session:
        return self._session

    @property
    @data_field
    def session_file(self) -> str:
        """Its session's session.json as a path from the project, which names the session this practice is in."""
        return self._session.session_file_from_project

    @property
    def guidance(self) -> PracticeGuidance:
        """The session's one instance of the practice: the one its graph holds and its actions work with. It works in
        this session, so each of its fidelities finds the files it declares here."""
        return self._guidance

    def of_fidelity(self, fidelity: FidelityGuidance) -> Fidelity:
        """What fidelity, one of this practice's, has in this session: made the first time it is asked for, then held,
        so each fidelity has one output in the session."""
        held = self._fidelities.get(fidelity)
        if held is None:
            held = self._fidelities[fidelity] = Fidelity(self, fidelity)
        return held

    @property
    def fidelities(self) -> list[Fidelity]:
        """Each of the practice's fidelities as this session has it, in the order its guidance declares them, each held
        once: it reads its name, stage and rules from the practice's own fidelity and adds the formats the session
        chose."""
        return [self.of_fidelity(fidelity) for fidelity in self._guidance.fidelities]

    def holds(self, file: Path) -> bool:
        """Whether file is one of the files a fidelity of this practice writes in this session."""
        return any(fidelity.written.holds(file) for fidelity in self.fidelities)

    @property
    def fields(self) -> PracticeFields:
        """What session.json keeps for this practice: whether it is on, and what each of its fidelities keeps, which
        each fidelity's Fidelity reads and saves for itself."""
        return self._session.record.fields.practice(self.name)

    def change(self, change: Callable[[PracticeFields], object], said: str) -> None:
        """Change what session.json keeps for this practice, as the file holds it now; said names the change."""
        self._session.record.update(lambda fields: change(fields.practice(self.name)), f"{self.name} {said}")

    @property
    @data_field
    def short_name(self) -> str:
        """The practice's short name, such as DDD, which a toggle for it shows."""
        return self._guidance.short_name

    @property
    @data_field
    def colour(self) -> str:
        """The practice's colour, which its toggles and fidelity dots are drawn in."""
        return self._guidance.colour

    @property
    @data_field
    def fidelity_slugs(self) -> list[str]:
        """The slugs of this practice's fidelities, such as stories-story-map, so a page listing a stage's files knows
        which of them this practice owns and hides them while it is off."""
        return [fidelity.slug for fidelity in self._guidance.fidelities]

    @property
    @data_field
    def enabled(self) -> bool:
        """Whether the session works on this practice: true until a person turns it off."""
        return self.fields.enabled

    @property
    def violation_count(self) -> int:
        """How many violations of this practice's rules the session counts, each once however many of its chosen
        collections carry its rule: what its chip shows, and what the Knowledge Graph app counts on its root. It is no
        data field, so an answer sending the session's practices counts nothing."""
        return len(self._session.guidance.violations_counted_on(self.name))

    @mcp
    @agent_tool
    @noSessionLog
    def enable(self, is_enabled: bool) -> Practice:
        """Turn this practice on or off for its session, saved in its session.json; its guidance selection changes."""
        self.change(lambda fields: setattr(fields, "enabled", is_enabled), f"enabled {is_enabled}")
        self._session.guidance.changed()
        return self

    @property
    def _configured_folder_name(self) -> str | None:
        """Where this practice writes, relative to the session's root, as the project's ``.context/config.json`` names
        it (``practice_folders``); none when it names none. A session chooses no folder of its own (the person,
        2026-12-14: "session now has a filter property remove all roots; and add that to the repo")."""
        return self._configured_folder.get(self._session.answer, lambda: self._session.context_config.practice_folder(self.name))

    @property
    def folder(self) -> Path:
        """The folder this practice writes its code under: the folder the project's config names, else the practice's
        own default folder under the session's root, such as src for BDD, or the folder holding the project's UX map
        for UX."""
        relative = self._configured_folder_name or self._guidance.default_folder
        return self._session.paths.folder_under_root(relative)

    @property
    def output_root(self) -> Path:
        """The folder this practice's fidelities declare their outputs under: the folder the project's config names,
        else the session's root itself. A declared output such as `.context/story-map.md` or `**/*_spec.py` is named
        from the workpath, so the practice's own default folder is not added."""
        return self._session.paths.folder_under_root(self._configured_folder_name or ".")

    @property
    def output_folders(self) -> set[Path]:
        """Every folder this practice's fidelities write their declared outputs in, up to the first part a name or a
        pattern fills in, such as ``story_tests`` for ``story_tests/{epic}/{sub-epic}/...``: a viewer of the session's
        files reads each of them."""
        paths = (path for fidelity in self.fidelities for paths in fidelity.written.output_paths().values() for path in paths)
        return {Path(DeclaredFile(path).fixed_folder) for path in paths}

    @property
    @data_field
    def design_view(self) -> str:
        """The Claude Design link recorded for the latest version of the design canvas kept in this practice's
        root, the folder it writes under (the UX practice's, ``CanvasVersions.in_practice_root``), which the chat bar's file viewer
        opens; empty while the practice is off or no link is recorded."""
        if not self.enabled:
            return ""
        latest = CanvasVersions.in_practice_root(self.folder).latest
        return (latest.link or "") if latest is not None else ""


class FormatNotOfferedError(ValueError):
    """A format was chosen for a fidelity that does not write it."""

    def __init__(self, fidelity: FidelityGuidance, format: str) -> None:
        super().__init__(f"{fidelity.name} does not write {format}; it writes {', '.join(fidelity.session_output.offered_formats) or 'nothing'}")
        self.fidelity = fidelity
        self.format = format


class LastFormatLeftOut(ValueError):
    """Every format chosen for a fidelity was left out: the fidelity would write in no format, and generate would still
    hand over its rules with nothing to write them in."""

    def __init__(self, fidelity: FidelityGuidance, formats: list[str]) -> None:
        named = ", ".join(formats)
        only = "is the only format" if len(formats) == 1 else "are the only formats"
        super().__init__(f"{named} {only} chosen for {fidelity.name}; choose another format before leaving it out")
        self.fidelity = fidelity
        self.formats = formats


class FidelityNotInPractice(LookupError):
    """A fidelity was named that the practice does not have, by its name or its slug."""

    def __init__(self, practice: PracticeGuidance, fidelity: str) -> None:
        names = ", ".join(item.name for item in practice.fidelities)
        super().__init__(f"{practice.slug} has no fidelity named {fidelity}; it has {names}")
        self.practice = practice
        self.fidelity = fidelity


@identity("session_file", "practice_name", "name")
@language_adapter(language="typescript")
@agent_toolset
class Fidelity:
    """What one fidelity of a practice has in one session: where it writes each format, the files it declares there,
    the formats chosen for it, and the folder its validation reports go in. It reads and saves its own part of
    session.json, which its practice keeps under the fidelity's name."""

    # chosen_formats only ever holds formats the fidelity offers, each once. The chat bar's chips, the board's chips
    # and the Story UI's toggles all change them through choose_format, so every page shows one choice.

    def __init__(self, practice: Practice, fidelity: FidelityGuidance) -> None:
        self._practice = practice
        self._fidelity = fidelity
        # Its validation reports in the session.
        self.validation_reports = ValidationReports(self)
        # The files it writes in the session: where each format goes, which are there, and which the branch changed.
        self.written = WrittenFiles(self)
        # The formats it offers, worked out from the outputs it declared: kept until it declares others.
        self._offered: tuple[DeclaredOutputs, list[str]] | None = None

    @classmethod
    @tool_subject
    def load(cls, session: str, practice: str, fidelity: str, *, call: ToolCall) -> Fidelity:
        """The fidelity fidelity names, by its name (story_map, story-map) or its slug (stories-story-map), of the
        practice named practice in the session whose session.json is session, a path from the project the call names."""
        output = call.session_named(session).practices[practice]
        guidance = output.guidance
        found = guidance.fidelities.called(fidelity) or guidance.answers_to(fidelity)
        # The practice's own slug answers the practice, which is not one of its fidelities.
        if found is None or found is guidance:
            raise FidelityNotInPractice(guidance, fidelity)
        # The named session's own output: a session sharing the checkout's practices with main keeps its own choices.
        return output.of_fidelity(found)

    @property
    @data_field
    def session_file(self) -> str:
        """Its session's session.json as a path from the project, which names the session this fidelity is in."""
        return self._practice.session_file

    @property
    @data_field
    def practice_name(self) -> str:
        return self._practice.name

    @property
    @data_field
    def name(self) -> str:
        """The fidelity's name in its practice, such as story_map."""
        return self._fidelity.name

    @property
    @data_field
    def stage(self) -> str:
        """The stage of the CDD approach the fidelity works at, such as specification, read from its guidance."""
        return self._fidelity.stage

    @property
    def rules(self) -> RulesCollection:
        """The fidelity's own rules, the collection its guidance holds: turned on and counted for the session through
        that collection, never a copy of it."""
        return self._fidelity.rules

    @property
    @data_field
    def offered_formats(self) -> list[str]:
        """The formats this fidelity writes, in the order its practice declares them: what a person can choose. An output
        named for what it holds, such as thin_slice, is files the fidelity writes, not a format, so it is not offered.
        Worked out once for the outputs the fidelity declares: every chip and command of every ticket asks it."""
        declared = self._fidelity.declared
        held = self._offered
        if held is None or held[0] is not declared:
            held = self._offered = (declared, [name for name in declared.outputs if markdown_format.Format(name).is_offered])
        return list(held[1])

    @property
    @data_field
    def chosen_formats(self) -> list[str]:
        """The formats chosen for this fidelity in the session, in the order chosen: what a story map edit renders to
        and what a chip shows picked. Until a person or an action chooses, the formats the project switches on for it,
        else its own format."""
        chosen = self.fields.formats
        return self.switched_on if chosen is None else chosen

    @mcp
    @agent_tool
    @noSessionLog
    def choose_format(self, format: str, is_chosen: bool) -> Fidelity:
        """Choose format for this fidelity in its session, or leave it out when is_chosen is false, saved in its
        session.json. A format the fidelity does not write is refused, as is leaving out the last format chosen. A
        practice switched off for the session takes the choice too, since an action sent to the agent still works on it."""
        named = markdown_format.Format(format).name
        if named not in self.offered_formats:
            raise FormatNotOfferedError(self._fidelity, format)
        return self.choose_formats([named], is_chosen)

    def choose_formats(self, names: list[str], is_chosen: bool) -> Fidelity:
        """Choose each of names, formats this fidelity writes, or leave out each one, in one change of session.json.
        Refused when leaving them out would leave the fidelity no format chosen (*LastFormatLeftOut*), so it always writes
        in at least one. One newly chosen whose files are there already starts where the change log stands
        (``_started_in_log``), and one left out keeps its place there, so it is owed what is edited until it is chosen
        again. A master kept for formats compared nowhere before the change, as a session an older CDD saved can keep
        one, is let go of, so a format chosen now is compared with what the others hold, never drawn over it."""
        if not names:
            return self
        changed = [name for name in names if (name in self.chosen_formats) != is_chosen]
        # Before the session says it is chosen, so no synch meanwhile writes it the changes it is not owed.
        self.follow_in_log(changed if is_chosen else [], [] if is_chosen else changed)
        defaults = self.switched_on
        # Decided before the change, from the formats and files as they were: once chosen, the formats are compared.
        drawn_from_nothing = bool(changed) and bool(self.drawn_from) and not self.is_compared

        def chosen(fields: FidelityFields) -> None:
            # Worked out from the formats the file holds inside the change, so a format another chat chooses at the
            # same moment stays chosen, and the last format is never left out by two changes at once.
            held = defaults if fields.formats is None else fields.formats
            others = [each for each in held if each not in names]
            if not is_chosen and held and not others:
                raise LastFormatLeftOut(self._fidelity, held)
            fields.formats = held + [name for name in names if name not in held] if is_chosen else others
            if drawn_from_nothing:
                fields.drawn_from = ""

        self._change(chosen, f"format {', '.join(names)} {'chosen' if is_chosen else 'left out'}")
        self._session.guidance.changed()
        return self

    def follow_in_log(self, chosen: list[str], left_out: list[str]) -> None:
        """Keep the session's change log in step with formats this fidelity is about to have chosen or left out, before
        the session says so, whatever chooses them, a fidelity's own toggle (``choose_formats``) or a format chip of
        the guidance panel: each newly chosen whose files are there already starts where the log stands
        (``_started_in_log``), and each left out keeps its place, so it is owed what is edited until it is chosen again.
        A chip that chose Python for the scenarios of session graph-fixes without this left it no place, so it was
        written 1,250 old changes from the log's start (GitHub #287)."""
        if chosen:
            self._started_in_log(chosen)
        for name in left_out:
            self._session.session_graph.changes.keep_following(FidelityFormat.of(self._fidelity, name))

    def _started_in_log(self, names: list[str]) -> None:
        """Have each format of names, newly chosen, start where the session's change log stands when its practice has a
        file in it already, whichever fidelity declares it, since every fidelity writes a node in the files it is in: those are today's files, and an old change written over them would undo what was done since.
        A format the log followed until it was left out goes on from its place, since its files lack each change made
        meanwhile. One with no file yet goes on from its place too, and so does a drawing, which is drawn whole from
        the graph as it is now, never change by change."""
        log = self._session.session_graph.changes
        for name in names:
            written = FidelityFormat.of(self._fidelity, name)
            if markdown_format.Format(name).is_written_with_its_group or not log.waiting_for(written) or log.follows_after(written) is not None:
                continue
            if any(each.written.has_any(name) for each in self._practice.fidelities if name in each.fidelity.outputs):
                log.follow_from_now(written)

    @property
    def _session(self) -> Session:
        return self._practice.session

    # A line an action logs names what it worked on: the practice's name and folder, which the practice answers, and
    # the fidelity and the format it worked at, which the fidelity answers. An action hands the log this object.

    @property
    def practice(self) -> Practice:
        """What its practice has in the session."""
        return self._practice

    @property
    def fidelity(self) -> FidelityGuidance:
        """The fidelity, which holds its name and the format it works in."""
        return self._fidelity

    @property
    def is_enabled(self) -> bool:
        """Whether the session works on this fidelity's practice."""
        return self._practice.enabled

    @property
    def reports_folder(self) -> Path:
        return self._session.reports_folder

    @property
    def fields(self) -> FidelityFields:
        """What session.json keeps for this fidelity: the formats chosen, and a file name per format for a single-file
        output."""
        return self._practice.fields.fidelity(self._fidelity.name)

    @property
    def drawn_from(self) -> str:
        """The format group that was the master when this fidelity's formats were last drawn from it; none before any
        was kept."""
        return self.fields.drawn_from

    def record_drawn_from(self, group: str) -> None:
        """Keep in session.json that this fidelity's formats were drawn from group, the master now, or, with no group,
        that they were drawn from none; nothing is written when it is kept already."""
        if group != self.drawn_from:
            self._change(lambda fields: setattr(fields, "drawn_from", group), f"drawn from {group or 'no master'}")

    def _change(self, change: Callable[[FidelityFields], object], said: str) -> None:
        self._practice.change(lambda fields: change(fields.fidelity(self._fidelity.name)), f"{self._fidelity.name} {said}")

    @property
    def root(self) -> Path:
        """The first folder this fidelity writes under (``roots``)."""
        return self.roots[0]

    @property
    def roots(self) -> list[Path]:
        """The folders this fidelity writes under: its practice's output root."""
        return [self._practice.output_root]

    @property
    def formats(self) -> list[Format]:
        """Each format the fidelity writes, as its chip names it (markdown, code, diagram), in the order an action bar
        offers them: what the session's formats group by name (*Formats*)."""
        offered = [markdown_format.Format(name) for name in self.offered_formats]
        names = [group for group, _ in sorted(dict.fromkeys((each.group, each.group_order) for each in offered), key=lambda group: group[1])]
        return [Format(self, name) for name in names]

    @property
    def switched_on(self) -> list[str]:
        """The formats the project switches on for this fidelity until its session chooses, as the ``formats`` section
        of its ``.context/config.json`` says through the session's *FormatSettings*, each the fidelity writes and each
        once; its own format when the project switches on none, or none it writes. A fidelity that writes nothing, such
        as hardening, switches on nothing of its own."""
        own = [self._fidelity.own_format.name] if self._fidelity.own_format else []
        if not self.offered_formats:
            return own
        configured = self._session.format_settings.switched_on_of(self._fidelity)
        if configured is None:
            return own
        offered = [name for name in dict.fromkeys(markdown_format.Format(each).name for each in configured) if name in self.offered_formats]
        return offered or own

    @property
    def default_master(self) -> str:
        """The format its other formats are drawn from while no person made a master for the session, as its guidance
        names it (*FidelityGuidance.default_master*): the story map's diagram, the scenarios' markdown."""
        return self._fidelity.default_master

    @property
    def leading_format(self) -> str:
        """The format, by its chip's name, its other formats are drawn from, of those chosen for it: the master a person
        made for the session (*Formats.master*), else its own default master, else the first chosen in the order its files
        are shown (``Format.FILE_ORDER``); none while none is chosen. Format alignment and the format chips both ask it,
        so the chip marked Master is the format the others are rendered from."""
        chosen = list(dict.fromkeys(markdown_format.Format(name).group for name in self.chosen_formats))
        preferred = [self._session.formats.master, self.default_master, *markdown_format.Format.FILE_ORDER]
        return next((name for name in preferred if name and name in chosen), chosen[0] if chosen else "")

    @property
    def compared_formats(self) -> list[str]:
        """The chosen formats a render saves, which format alignment compares: those of the format it is drawn from
        first (``leading_format``), then the rest as chosen."""
        leading = self.leading_format
        return sorted((name for name in self.chosen_formats if markdown_format.Format(name).is_saved_by_render), key=lambda name: markdown_format.Format(name).group != leading)

    @property
    def is_compared(self) -> bool:
        """Whether format alignment compares this fidelity's formats: in at least one document, a file of one group a
        render saves is there beside a file of the other. Only then are its formats drawn from a master, so Align and
        the guidance selection both keep a master by this one answer."""
        return any(len({markdown_format.Format(name).group for name, file in files.items() if file.is_file()}) > 1 for files in self.written.documents())


class WrittenFiles:
    """The files one fidelity writes in a session: where it writes each format under its root, the files it declares
    there, whether any is there yet, and which the session's branch changed, so a page can show only those."""

    def __init__(self, output: Fidelity) -> None:
        self._output = output
        # Where it writes each format, worked out once for each answer: one board answer asks it for every action and
        # command of every ticket, and each asks the practice where every declared name lands under its root.
        self._output_paths = HeldForAnswer[dict[str, list[str]]]()

    @property
    def _fidelity(self) -> FidelityGuidance:
        return self._output.fidelity

    @property
    def _session(self) -> Session:
        return self._output.practice.session

    def output_paths(self) -> dict[str, list[str]]:
        """Where this fidelity writes each format in the session: its declared paths under its root. session.json can
        name a file per format for a single-file output. Worked out once for each answer the session gives, as what it
        reads from session.json is."""
        held = self._output_paths.get(self._session.answer, self._read_output_paths)
        return {label: list(paths) for label, paths in held.items()}

    def _read_output_paths(self) -> dict[str, list[str]]:
        chosen = self._output.fields.file_names
        # A file kept as a root holds no declared output: only a folder has paths under it.
        roots = [root for root in self._output.roots if not self._session.paths.is_file(root)]
        return {
            label: list(dict.fromkeys(path for root in roots for name in self._output_names(declared, chosen.get(label)) if (path := self._under_root(name, root))))
            for label, declared in self._fidelity.outputs.items()
        }

    def _listed_paths(self) -> dict[str, list[str]]:
        """The declared paths a page lists files by. A code format written as a folder for each module is listed by its
        folders alone, as the code the session worked on: the file it declares in that folder, such as
        ``{module}/{module}.py``, says where a render writes and is one of those files once the session changes it, so
        it is not searched for across every module."""
        folders = self._fidelity.declared.code_folders()
        return {label: [path for path in paths if path.endswith("/")] if label in folders else paths for label, paths in self.output_paths().items()}

    def files(self) -> dict[str, list[FileEntry]]:
        """The files this fidelity declares in the session, by format, each with its path from the project, whether it
        exists, and whether the session's branch changed it, so a page can show only the changed ones."""
        # Asking git what the branch changed is slow, so it is asked only once a file is there.
        changed = cache(self._session.session_files.branch_changes.files)
        output_paths = self._listed_paths()
        found = self._found_by_pattern(self._listed(path) for paths in output_paths.values() for path in paths)
        return {label: _once_each(entry for path in paths for entry in self._declared_files(label, path, changed, found)) for label, paths in output_paths.items()}

    def _found_by_pattern(self, declared: Iterable[DeclaredFile]) -> dict[str, list[Path]]:
        """The files each pattern among declared finds in the session's checkout, by its glob, all searched in one go; a
        path that names one file is looked at where it is, not searched for."""
        return self._session.session_files.find_each(file.glob for file in declared if not file.names_one_path)

    def holds(self, file: Path) -> bool:
        """Whether file, in the session's checkout, is one of this fidelity's, changed by the session or not: the
        session's sketch, a file one of its outputs names, or production code under a folder it writes code to, and either way one its practice
        claims, since a pattern such as DDD's ``{bounded_context}/{aggregate}/{aggregate}.py`` fits files of no domain.
        A page lists every file of the fidelities it shows. The session's sketch is every fidelity's, since it holds a
        section for each practice."""
        return bool(self.held_among([file]))

    def held_among(self, files: Iterable[Path]) -> list[Path]:
        """The files among files that are this fidelity's, each as ``holds`` decides it, asked in one go: a page asks
        every fidelity about every file under the session's root, some 6,000 on a whole repository, so the extensions
        it writes as code and the real paths of its roots are found once for all of them, not again for each file. A
        file the session's graph placed at another fidelity of the practice that declares it is that fidelity's, not
        this one's, and one it placed here needs no claim of the practice's; the practice's claim decides only the
        files the graph placed nowhere (``practice.files``). A practice whose files are placed by what they hold, such as
        UX, has a file it placed here held whatever the fidelity's declared paths call it, and a file its reading says
        holds none of its model held by none of its fidelities."""
        paths = self._session.paths
        code_suffixes = frozenset(extension for label in self._fidelity.declared.code_folders() for extension in code_extensions(label))
        roots = [_PathText(paths.resolved(root)) for root in self._output.roots] if code_suffixes else []
        practice = self._fidelity.practice_guidance
        placed = self._graph_files()
        files = list(files)
        candidates = [
            file for file in files
            if not paths.is_sketch(file)
            and not (placed is not None and self._listed_elsewhere(placed, file))
            and (self._placed_here_by_content(placed, file) or self._names_or_writes_code_to(file, code_suffixes, roots))
        ]
        placed_here = {file for file in candidates if placed is not None and placed.fidelity_of(file) == self._fidelity.name}
        # The practice is asked about every file it decides in one go, so one that reads them into the graph reads them together.
        claimed = set(practice.claims_among([file for file in candidates if file not in placed_here])) if practice is not None else set(candidates)
        kept = {file for file in candidates if (file in placed_here or file in claimed) and not (placed is not None and placed.holds_none_of(file))}
        return [file for file in files if paths.is_sketch(file) or file in kept]

    def _names_or_writes_code_to(self, file: Path, code_suffixes: frozenset[str], roots: list[_PathText]) -> bool:
        """Whether one of the fidelity's outputs names file, or file is production code in a format it writes as a
        folder per module, under one of roots, its real roots. The extension is looked at before the file's real path,
        which asks the file system, and that real path is found once for the session (``SessionPaths.resolved``), not
        again for every fidelity asked."""
        if self._fidelity.declared.includes(self._session.repo.path_from_top(file)):
            return True
        if file.suffix not in code_suffixes:
            return False
        real = _PathText(self._session.paths.resolved(file))
        return any(root.holds(real) for root in roots) and self._is_production_code(file.as_posix())

    def checks_after_edit(self, file: Path) -> bool:
        """Whether file, in the session's checkout, is this fidelity's to check after an edit: the fidelity the session's
        knowledge graph placed it at, as the graph reads the file now, or, for a file the graph placed at none, a
        fidelity one of whose declared outputs names it. The graph decides a file it placed, so a spec whose examples
        gained bodies is checked at development alone, though the pattern every BDD fidelity declares names it. The
        graph's placing is read from the nodes that name the file's lines alone, never from every file of the practice."""
        practice = self._held_practice()
        written_at = practice.reading.fidelity_of(file) if practice is not None else ""
        if written_at:
            return written_at == self._fidelity.name
        return self._fidelity.declared.includes(self._session.repo.path_from_top(file))

    def placed(self) -> list[Path]:
        """The files the session's knowledge graph placed at this fidelity from the nodes of its practice it read there
        (``FidelityGuidance.files``), whatever format; none before the graph reads the practice."""
        return self._fidelity.files if self._graph_files() is not None else []

    def every_file(self, format: str = "") -> list[Path]:
        """Every file this fidelity declares that is in the session's checkout, worked on by the session or not: what a
        reader links to, such as each acceptance test of a story; with format, only those it declares in that format."""
        repo = self._session.repo
        listed = [(label, self._listed(path)) for label, paths in self._listed_paths().items() if not format or label == format for path in paths]
        searched = self._found_by_pattern(declared for _label, declared in listed)
        found: list[Path] = []
        for label, declared in listed:
            named = [repo.root / declared.glob] if declared.names_one_path else self._found(label, declared, searched)
            found += [file for file in named if file.is_file()]
        return found

    def has_any(self, format: str) -> bool:
        """Whether a file of this fidelity's in format is in the session's checkout: one its outputs declare, or, for a
        code format it writes as a folder for each module, any file of that code under its roots."""
        if self.every_file(format):
            return True
        if format not in self._fidelity.declared.code_folders():
            return False
        roots = [self._session.repo.path_from_top(root.as_posix()) for root in self._output.roots]
        patterns = ["/".join(part for part in (root.strip("/."), "**", f"*{extension}") if part) for root in roots for extension in code_extensions(format)]
        return any(self._session.session_files.find_each(patterns).values())

    def saved_beside(self, source: Path, format: str) -> Path | None:
        """Where a render of the file at source into format is saved in the session: the file the fidelity's declared
        outputs place for it (``DeclaredOutputs.file_beside``), under the root of this fidelity that holds source. None
        when source is under none of its roots, or no file is placed for it."""
        resolved = source.resolve()
        for root in (root.resolve() for root in self._output.roots):
            if root in resolved.parents:
                placed = self._fidelity.declared.file_beside(resolved.relative_to(root).as_posix(), format)
                return root / placed if placed else None
        return None

    def files_to_review(self) -> dict[str, list[FileEntry]]:
        """The files a person reviews for the fidelity, by format: its own, or those of the fidelities of its practice it
        reviews files of, in the order it names them, each file once."""
        names = self._fidelity.reviews_files_of
        if not names:
            return self.files()
        practice = self._output.practice
        reviewed: dict[str, list[FileEntry]] = {}
        for name in names:
            fidelity = practice.guidance.fidelities.entries.get(name)
            for label, entries in (practice.of_fidelity(fidelity).written.files() if fidelity is not None else {}).items():
                known = {entry.path for entry in reviewed.get(label, [])}
                reviewed.setdefault(label, []).extend(entry for entry in entries if entry.path not in known)
        return reviewed

    def has_named_output(self) -> bool:
        """Whether a file this fidelity names by its whole path is there: one look each, quick enough for every read."""
        return any(self._exists(file) for _label, file in self._declared_outputs() if file.names_one_path)

    def has_found_output(self) -> bool:
        """Whether a pattern this fidelity declares finds a file, which searches the session's folders: slow enough that
        the board keeps the answer. A pattern counts only in a session with a folder of its own, since on the whole
        repository a pattern also finds other sessions' files."""
        if self._session.work_root == self._session.repo.root:
            return False
        patterns = [(label, file) for label, file in self._declared_outputs() if not file.names_one_path]
        searched = self._found_by_pattern(file for _label, file in patterns)
        return any(self._found(label, file, searched) for label, file in patterns)

    def _declared_outputs(self) -> list[tuple[str, DeclaredFile]]:
        return [(label, self._declared(path)) for label, paths in self._listed_paths().items() for path in paths]

    def _declared(self, path: str) -> DeclaredFile:
        """A declared path under this fidelity's root, as a path from the project."""
        return DeclaredFile(self._session.repo.path_from_top(path))

    def _listed(self, path: str) -> DeclaredFile:
        """A declared path as a page lists it. A session on the whole repository, such as main, holds every module's
        documents, so where this fidelity writes at the repository's own folder, a path in ``.context`` is searched for
        in every ``.context`` folder and the folders inside it, such as ``harness/.context/stories/story-map.md``, as
        its patterns already find its tests anywhere."""
        from_top = PurePosixPath(self._session.repo.path_from_top(path))
        if all(root.resolve() != self._session.repo.root.resolve() for root in self._output.roots) or from_top.parts[:1] != (CONTEXT_FOLDER,):
            return DeclaredFile(from_top.as_posix())
        return DeclaredFile(PurePosixPath("**", CONTEXT_FOLDER, "**", *from_top.parts[1:]).as_posix())

    def _declared_files(self, label: str, path: str, changed: Callable[[], set[Path]], searched: dict[str, list[Path]]) -> list[FileEntry]:
        """A declared path, or each file the fidelity declares where a pattern searches (searched holds what each
        pattern found), each marked when the session's branch changed it; a pattern that finds none lists nothing, a
        pattern being no file. A path widened to every ``.context`` folder that finds none lists the declared path
        itself, so a page still shows where it goes."""
        repo = self._session.repo
        if path.endswith("/") and markdown_format.Format(label).is_code:
            return self._code_under_roots(label, changed)
        listed, declared = self._listed(path), self._declared(path)
        found = [] if listed.names_one_path else self._found(label, listed, searched)
        if found:
            # A search names each file from the session's resolved workpath, so it is looked up as it is: resolving each
            # of thousands of files asked the disk once for each.
            return [FileEntry(repo.path_from_top(file), True, file in changed()).linked(publication_of(file)) for file in found]
        if declared.names_one_path:
            named = latest_version(repo.root / declared.glob)
            path = repo.path_from_top(named) if named.exists() else declared.glob
            return [FileEntry(path, named.exists(), named.exists() and named.resolve() in changed()).linked(publication_of(named))]
        return []

    def _code_under_roots(self, label: str, changed: Callable[[], set[Path]]) -> list[FileEntry]:
        """The code a fidelity that declares a folder per module writes, such as Clean Engineering's ``{module}/``: every
        file in that format under its roots, each marked when the session's branch changed it. A fidelity's files are
        all of them, and only the Changed filter narrows a page to the branch's changes. Specs, tests, and what only
        they use are the acceptance tests' and the development specs' files, not production code, so they are left out."""
        repo = self._session.repo
        roots = [root.resolve() for root in self._output.roots]
        extensions = code_extensions(label)
        # A root that is the top of the repository is named "" from it, so its pattern starts at "**", never at "/",
        # which a search reads as the top of the drive.
        patterns = [PurePosixPath(repo.path_from_top(root), "**", f"*{extension}").as_posix() for root in roots if root.is_dir() for extension in extensions]
        # A search names each file from the roots, resolved above, so it is looked up as it is: resolving each of
        # thousands of files asked the disk once for each.
        found = {file for files in self._session.session_files.find_each(patterns).values() for file in files}
        found |= {root for root in roots if root.is_file() and root.suffix in extensions}
        code = sorted(file for file in found if self._is_production_code(file.as_posix()))
        return [FileEntry(repo.path_from_top(file), True, file in changed()) for file in code]

    def _found(self, label: str, declared: DeclaredFile, searched: dict[str, list[Path]]) -> list[Path]:
        """The files a declared pattern names: each file the session's knowledge graph placed at this fidelity from the
        nodes of its practice it read there (``FidelityGuidance.files``), and each file the pattern's search found (searched, by
        glob) but the ones the graph placed at another fidelity of the practice that declares them. A file belongs to
        the fidelity its nodes say, whatever pattern it fits; for a practice whose files are placed by what they hold,
        such as UX, a file placed here in the format label is listed whatever the pattern calls it, and a file its
        reading says holds none of its model is left out. The search is kept for the files the practice's reading reads
        into no node, or has not read yet, and waits on that reading. A name used twice in one declared path must be the
        same text both times."""
        placed = self._graph_files()
        if placed is None:
            return [file for file in searched[declared.glob] if self._names(label, declared, file)]
        kept = [file for file in searched[declared.glob] if not self._listed_elsewhere(placed, file) and not placed.holds_none_of(file)]
        here = self._fidelity.files
        named = {file for file in [*kept, *here] if self._names(label, declared, file)}
        by_content = {file for file in here if self._by_content and markdown_format.Format.from_extension(file.suffix) == markdown_format.Format(label)}
        return sorted(named | by_content, key=lambda file: file.as_posix())

    def _listed_elsewhere(self, placed: PracticeFiles, file: Path) -> bool:
        """Whether the graph placed file at another fidelity of this practice, one whose declared outputs list it, or,
        for a practice whose files are placed by what they hold, one that writes the file's format."""
        fidelity = placed.fidelity_of(file)
        if not fidelity or fidelity == self._fidelity.name:
            return False
        other = self._output.practice.guidance.fidelities.entries.get(fidelity)
        if other is None:
            return False
        written_there = self._by_content and markdown_format.Format.from_extension(file.suffix) in {markdown_format.Format(label) for label in other.outputs}
        return written_there or other.declared.includes(self._session.repo.path_from_top(file))

    def _placed_here_by_content(self, placed: PracticeFiles | None, file: Path) -> bool:
        """Whether the graph placed file at this fidelity, for a practice whose files are placed by what they hold."""
        return placed is not None and self._by_content and placed.fidelity_of(file) == self._fidelity.name

    @property
    def _by_content(self) -> bool:
        """Whether a file the graph placed at a fidelity of this fidelity's practice is that fidelity's whatever the paths
        it declares call it (``PracticeReading.places_files_by_content``)."""
        practice = self._fidelity.practice_guidance
        return practice is not None and practice.reading.places_files_by_content

    def _names(self, label: str, declared: DeclaredFile, file: Path) -> bool:
        """Whether the declared pattern, of the format label, names file."""
        return self._fidelity.declared.includes(file.as_posix(), label) or bool(declared.pattern.search(file.as_posix()))

    def _graph_files(self) -> PracticeFiles | None:
        """The files the session's knowledge graph placed at each fidelity of this fidelity's practice
        (``practice.files``), the graph made first when no call has made it yet; none for a fidelity of no practice, or
        of one the graph does not hold."""
        practice = self._held_practice()
        return practice.files if practice is not None else None

    def _held_practice(self) -> PracticeGuidance | None:
        """This fidelity's practice, the session's graph made first when no call has made it yet; none for a fidelity of
        no practice, or of one the graph does not hold."""
        practice = self._fidelity.practice_guidance
        if practice is None or practice.key not in self._session.session_graph.graph.practices.held:
            return None
        return practice

    def _exists(self, declared: DeclaredFile) -> bool:
        """Whether the file the declared path names outright is in the repository."""
        return (self._session.repo.root / declared.glob).exists()

    def _output_names(self, declared: str | list[str], chosen_name: str | None) -> list[str]:
        """The file names a declared output writes: the chosen name in place of the declared one for a single-file
        output."""
        names = [declared] if isinstance(declared, str) else list(declared)
        is_single_file = len(names) == 1 and not set(names[0]) & _OUTPUT_PATTERN_MARKS
        return [PurePosixPath(names[0]).with_name(chosen_name).as_posix()] if chosen_name and is_single_file else names

    def _is_production_code(self, file: str) -> bool:
        """Whether file is production code rather than a test of it, as its practice tells them apart."""
        practice = self._fidelity.practice_guidance
        return practice is None or practice.is_production_code(file)

    def _under_root(self, name: str, root: Path) -> str:
        """A declared name under root, this fidelity's root, where its practice places it (``placed_under``); empty
        when it lands nowhere under root. A declared folder keeps its closing slash."""
        folder_mark = "/" if name.endswith("/") else ""
        practice = self._fidelity.practice_guidance
        declared = PurePosixPath(name)
        placed = practice.placed_under(declared, root) if practice is not None else root / declared
        return f"{placed.as_posix()}{folder_mark}" if placed is not None else ""

    def documents(self) -> list[dict[str, Path]]:
        """Each document of the fidelity as the file every format alignment compares writes it to, by format, the
        leading format first: the files the fidelity declares beside one another (``saved_beside``), found from each
        file that is there. A document with a file of one format alone is left out, as is every document while fewer
        than two such formats are chosen."""
        formats = self._output.compared_formats
        if len(formats) < 2:
            return []
        leading, listed = formats[0], self.files()
        there = [(name, self._session.paths.path_named(entry.path)) for name in formats for entry in listed.get(name, []) if entry.exists]
        leads = [file if name == leading else self._beside(file, leading) for name, file in there]
        documents = {lead: {leading: lead, **self._others_beside(lead, formats[1:])} for lead in dict.fromkeys(leads) if lead is not None}
        return [files for files in documents.values() if len(files) > 1]

    def _others_beside(self, lead: Path, formats: list[str]) -> dict[str, Path]:
        placed = ((name, self._beside(lead, name)) for name in formats)
        return {name: file for name, file in placed if file is not None}

    def _beside(self, file: Path, format: str) -> Path | None:
        """The file the fidelity writes format to for the document file is of, as a render of file places it: where
        the fidelity declares it, else beside file under the name the fidelity writes format to; none when it names
        none."""
        named = self._fidelity.declared.file_name_beside(file.as_posix(), format)
        return self.saved_beside(file, format) or (file.parent / named if named else None)


# Whether paths on this system name one file whatever their case, as Windows' do: pathlib compares them so.
_CASE_FOLDED = os.path.normcase("Aa") != "Aa"


class _PathText:
    """A path as text compared the way pathlib compares paths, folded to lower case where case names no other file,
    so whether one folder holds a file is read off the text: a page asks it of thousands of files for every fidelity,
    and walking a path's parents makes a path for each of them."""

    def __init__(self, path: Path) -> None:
        text = str(path)
        self.text = text.lower() if _CASE_FOLDED else text
        self._as_folder = self.text if self.text.endswith(os.sep) else f"{self.text}{os.sep}"

    def holds(self, other: _PathText) -> bool:
        """Whether this folder is one of other's parents: other lies under it and is not it."""
        return other.text != self.text and other.text.startswith(self._as_folder)


def latest_version(file: Path) -> Path:
    """The latest version of file kept beside it, ``story-map.version-2.whiteboard`` for ``story-map.whiteboard``: a
    board regenerated after people edited it is published as a new version, so a page opens the newest; file itself
    when no version is kept."""
    numbered = {}
    for sibling in file.parent.glob(f"{file.stem}.version-*{file.suffix}") if file.parent.is_dir() else []:
        number = sibling.name[len(file.stem) + len(".version-"): -len(file.suffix) or None]
        if number.isdigit():
            numbered[int(number)] = sibling
    return numbered[max(numbered)] if numbered else file


def publication_of(file: Path) -> Publication:
    """Where a file is published, which a page opens instead of the file: a ``.whiteboard`` file on the board in Claude
    the file keeps in its own ``board`` field, and a design canvas version's ``canvas.json``
    (``<design-canvas>/version-N/project/canvas.json``) at the link its versions record (``versions.json``), under the
    title it is published with (``ux-mockup``, or ``ux-mockup.version-N`` while versions are kept); nowhere for any
    other file. A whiteboard or a canvas not yet published is still named as one, with no link."""
    if file.suffix == Whiteboard.SUFFIX:
        return Publication(Whiteboard.board_of(file), WHITEBOARD_KIND)
    if file.name != "canvas.json" or file.parent.name != "project":
        return Publication()
    version = file.parent.parent
    versions = CanvasVersions(version.parent)
    return Publication(versions.published.of(version.name) or "", DESIGN_CANVAS_KIND, versions.version_named(version.name).title)


def _once_each(entries: Iterable[FileEntry]) -> list[FileEntry]:
    """entries with each file once, where it is first listed: two patterns a fidelity declares for one format, such as a
    story test below a sub-epic and below an epic, can both find one file, and a page shows each file as one tab."""
    kept: dict[str, FileEntry] = {}
    for entry in entries:
        kept.setdefault(entry.path, entry)
    return list(kept.values())


class Format:
    """One format of one fidelity in a session, such as the markdown of the scenarios or the diagram of the story map,
    named as its chip is: the formats of the fidelity's own that name stands for (a diagram's draw.io file and its
    Claude Whiteboard board together), whether they are chosen, how far they have written, and whether the fidelity's
    other formats are drawn from it."""

    def __init__(self, fidelity: Fidelity, name: str) -> None:
        self._fidelity = fidelity
        self._name = name

    @property
    @data_field
    def name(self) -> str:
        """The format as its chip names it, such as markdown, code or diagram."""
        return self._name

    @property
    @data_field
    def fidelity(self) -> str:
        """The slug of the fidelity it is a format of, such as stories-story-map."""
        return self._fidelity.fidelity.slug

    @property
    def of(self) -> Fidelity:
        """The fidelity it is a format of, as the session has it."""
        return self._fidelity

    @property
    def names(self) -> list[str]:
        """The formats the fidelity writes that this one stands for, such as drawio and claude_artifact for a diagram."""
        return [name for name in self._fidelity.offered_formats if markdown_format.Format(name).group == self._name]

    @property
    def chosen(self) -> list[str]:
        """The formats of it chosen for the fidelity, in the order chosen."""
        names = self.names
        return [name for name in self._fidelity.chosen_formats if name in names]

    @property
    @data_field
    def enabled(self) -> bool:
        """Whether it is chosen for the fidelity: every format of a diagram it writes, the draw.io file and the Claude
        Whiteboard board, else any of its formats."""
        names, chosen = self.names, self.chosen
        if names and markdown_format.Format(names[0]).is_written_with_its_group:
            return all(name in chosen for name in names)
        return bool(chosen)

    @property
    def wanted(self) -> list[str]:
        """What enabling it chooses: every format of a diagram the fidelity writes; for any other the formats the project
        switches on for the fidelity in it, else the fidelity's own format when it is one of them, else the first."""
        names = self.names
        if names and markdown_format.Format(names[0]).is_written_with_its_group:
            return names
        defaults = [name for name in self._fidelity.switched_on if name in names]
        own = self._fidelity.fidelity.own_format.name
        return defaults or [own if own in names else names[0]]

    @property
    @data_field
    def used(self) -> list[str]:
        """The formats the fidelity uses of it: those chosen, else those enabling it would choose. What an action sends
        while its chip is on."""
        return self.chosen or self.wanted

    @property
    @data_field
    def master(self) -> bool:
        """Whether the fidelity's other formats are drawn from this one (*Fidelity.leading_format*)."""
        return self._fidelity.leading_format == self._name

    @property
    @data_field
    def behind(self) -> int:
        """How many changes of the change log it has not written: as many as its format furthest behind, switched on or
        off, since every fidelity of a practice writes the same changes."""
        return max((state.behind for state in self._standings), default=0)

    @property
    @data_field
    def failure(self) -> str:
        """Why its last write failed, such as a file changed by hand that the waiting edit cannot be written over; empty
        when none failed."""
        return next((state.failure for state in self._standings if state.failure), "")

    @property
    def _standings(self) -> list[FormatState]:
        """Where each of its formats stands against the change log: from the graph, with the files that wait to be
        written, once it is made; from the log alone before, never making the graph."""
        session = self._fidelity.practice.session
        graph = session.session_graph.made
        chosen = self._fidelity.chosen_formats
        written = [(FidelityFormat.of(self._fidelity.fidelity, name), name in chosen) for name in self.names]
        if graph is None:
            return [session.session_graph.changes.state_of(each, active) for each, active in written]
        return [graph.format_state(each, active) for each, active in written]

    def enable(self, is_enabled: bool) -> Format:
        """Choose every format of it the fidelity would use, or leave out every one chosen, in one change, so a refusal
        leaves each as it was; leaving out the fidelity's last format is refused (*LastFormatLeftOut*)."""
        self._fidelity.choose_formats(self.wanted if is_enabled else self.chosen, is_enabled)
        return self
