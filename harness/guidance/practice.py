"""What each practice and each of its fidelities has in one session: whether it is on, where it writes, the formats
chosen for it, and its rules. The session hands each fidelity the files it writes and its validation reports
(*WorkedSession.written_files_of*, *WorkedSession.validation_reports_of*), so this module imports nothing of space."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING, Callable

from harness.agent_tools import agent_tool, agent_toolset
from harness.agent_tools.agent_tools import noSessionLog, tool_subject
from harness.agent_tools.tool_call import ToolCall
from harness.design_canvas.versions import CanvasVersions
from harness.graph.change_log import FidelityFormat
from harness.guidance.declared_outputs import DeclaredFile, DeclaredOutputs
from harness.guidance.formats import Format
from harness.installation.data_class import data_field, identity, language_adapter
from harness.markdown import format as markdown_format
from harness.mcp.mcp_annotations import mcp
from harness.process.answer_reads import HeldForAnswer

if TYPE_CHECKING:
    from harness.guidance.guidance import FidelityGuidance, PracticeGuidance
    from harness.guidance.rule import RulesCollection
    from harness.guidance.worked_session import FidelityValidationReports, WrittenOutput
    from space.session.practices.violations import Violations
    from space.session.session import Session
    from space.session.session_record import FidelityFields, PracticeFields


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
        return call.session_named(session).practices.named(practice)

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
    def violations(self) -> Violations:
        """The violations of this practice's rules the session counts, each once however many of its chosen collections
        carry its rule: what its chip shows, and what the Knowledge Graph app counts on its root. It is no data field,
        so an answer sending the session's practices counts nothing."""
        return self._session.violations_of(self)

    @mcp
    @agent_tool
    @noSessionLog
    def enable(self, is_enabled: bool) -> Practice:
        """Turn this practice on or off for its session, saved in its session.json; its guidance selection changes."""
        self.change(lambda fields: setattr(fields, "enabled", is_enabled), f"enabled {is_enabled}")
        self._session.guidance_version.changed()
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
        # Its validation reports in the session, which the session makes for it.
        self.validation_reports: FidelityValidationReports = practice.session.validation_reports_of(self)
        # The files it writes in the session: where each format goes, which are there, and which the branch changed;
        # the session makes them for it, as they are read through its file manager.
        self.written: WrittenOutput = practice.session.written_files_of(self)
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
        self._session.guidance_version.changed()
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
