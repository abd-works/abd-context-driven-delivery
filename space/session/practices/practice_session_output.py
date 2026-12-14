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
from harness.guidance.declared_outputs import DeclaredFile, DeclaredOutputs
from harness.installation.data_class import data_field, identity, language_adapter
from harness.mcp.mcp_annotations import mcp
from harness.whiteboard import Whiteboard
from harness.installation.context_config import CONTEXT_FOLDER
from harness.markdown.format import Format
from harness.process.answer_reads import HeldForAnswer
from space.session.files.file_manager import DESIGN_CANVAS_KIND, WHITEBOARD_KIND, FileEntry, Publication, inside_version_control
from space.session.practices.proposed_roots import ProposedRoots, code_extensions
from space.session.validation.validation_report import ValidationReports

if TYPE_CHECKING:
    from harness.guidance.guidance import FidelityGuidance, GuidanceCollection, PracticeGuidance
    from harness.graph.practice_files import PracticeFiles
    from space.session.session import Session
    from space.session.session_record import FidelityFields, PracticeFields

_OUTPUT_PATTERN_MARKS = {"*", "{"}


@identity("session_file", "name")
@language_adapter(language="typescript")
@agent_toolset
class PracticeSessionOutput:
    """What one practice has in one session: the session's own instance of the practice, which the session's graph
    holds too, whether it is on, the folder it writes under, and the files each of its fidelities declares."""

    def __init__(self, guidance: PracticeGuidance, session: Session) -> None:
        self._guidance = guidance
        self._name = guidance.key
        self._session = session
        # The folder the project's ``.context/config.json`` names for this practice, read once for each answer.
        self._configured_folder = HeldForAnswer[str | None]()
        # What each fidelity has in this session, held once it is first asked for.
        self._fidelity_outputs: dict[FidelityGuidance, FidelitySessionOutput] = {}

    @classmethod
    @tool_subject
    def load(cls, session: str, practice: str, *, call: ToolCall) -> PracticeSessionOutput:
        """The practice named practice in the session whose session.json is session, a path from the project the call
        names."""
        return call.session_named(session).practice(practice)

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

    def of_fidelity(self, fidelity: FidelityGuidance) -> FidelitySessionOutput:
        """What fidelity, one of this practice's, has in this session: made the first time it is asked for, then held,
        so each fidelity has one output in the session."""
        held = self._fidelity_outputs.get(fidelity)
        if held is None:
            held = self._fidelity_outputs[fidelity] = FidelitySessionOutput(self, fidelity)
        return held

    @property
    def fidelity_outputs(self) -> list[FidelitySessionOutput]:
        """What each of the practice's fidelities has in this session, each held once."""
        return [self.of_fidelity(fidelity) for fidelity in self.fidelities]

    def holds(self, file: Path) -> bool:
        """Whether file is one of the files a fidelity of this practice writes in this session."""
        return any(output.written.holds(file) for output in self.fidelity_outputs)

    @property
    def fidelities(self) -> GuidanceCollection:
        """The practice's fidelities, such as story_map, by name, each able to list its files in this session."""
        return self._guidance.fidelities

    @property
    def fields(self) -> PracticeFields:
        """What session.json keeps for this practice: whether it is on, the root a person chose, and what each of its
        fidelities keeps, which each fidelity's FidelitySessionOutput reads and saves for itself."""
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
        return [fidelity.slug for fidelity in self.fidelities]

    @property
    @data_field
    def enabled(self) -> bool:
        """Whether the session works on this practice: true until a person turns it off."""
        return self.fields.enabled

    @mcp
    @agent_tool
    @noSessionLog
    def enable(self, is_enabled: bool) -> PracticeSessionOutput:
        """Turn this practice on or off for its session, saved in its session.json; its guidance selection changes."""
        self.change(lambda fields: setattr(fields, "enabled", is_enabled), f"enabled {is_enabled}")
        self._session.guidance.changed()
        return self

    @property
    def _chosen_or_configured_root(self) -> str | None:
        """Where this practice writes, relative to the session's root, when someone said: the root a person chose in
        this session, else the folder the project's ``.context/config.json`` names for the practice."""
        return self.fields.root or self._configured_folder.get(
            self._session.answer, lambda: self._session.context_config.practice_folder(self.name)
        )

    @property
    def folder(self) -> Path:
        """The folder this practice writes its code under: the root chosen or configured,
        else the practice's own default folder under the session's root, such as src for BDD, or the folder holding the
        project's UX map for UX."""
        relative = self._chosen_or_configured_root or self._guidance.default_folder
        return self._session.paths.folder_under_root(relative)

    @property
    def output_root(self) -> Path:
        """The folder this practice's fidelities declare their outputs under: the root chosen or configured, else the
        session's root itself. A declared output such as `.context/story-map.md` or `**/*_spec.py` is named from the
        workpath, so the practice's own default folder is not added."""
        return self._session.paths.folder_under_root(self._chosen_or_configured_root or ".")

    @property
    def output_folders(self) -> set[Path]:
        """Every folder this practice's fidelities write their declared outputs in, up to the first part a name or a
        pattern fills in, such as ``story_tests`` for ``story_tests/{epic}/{sub-epic}/...``: a viewer of the session's
        files reads each of them."""
        paths = (path for fidelity in self.fidelities.entries.values() for paths in fidelity.session_output.written.output_paths().values() for path in paths)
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

    @property
    @data_field
    def root(self) -> str:
        """The folder this practice writes under, as a path from the project: the one a person chose, or the
        workpath plus the practice's default folder."""
        return self._session.paths.from_project(self.folder)

    @property
    @data_field
    def is_root_chosen(self) -> bool:
        """Whether a person chose this practice's root, rather than it being the default."""
        return bool(self.fields.root)

    @property
    def is_root_default(self) -> bool:
        """Whether nobody said where this practice writes: no root chosen in the session, none configured for the
        project, so it writes under its own default folder."""
        return not self._chosen_or_configured_root

    @mcp
    @agent_tool
    @noSessionLog
    def choose_root(self, path: str) -> PracticeSessionOutput:
        """Write this practice's files under path, a folder in the repository. An empty path, a file, and a folder outside the project are refused: the practice writes its documents into this folder."""
        root = self.root_named(path)
        if root.is_file():
            raise OutputRootRefused(path, f"{path} is a file, and a practice writes its documents into a folder")
        self.keep_root(root)
        return self

    @mcp
    @agent_tool
    @noSessionLog
    def add_root(self, path: str) -> PracticeSessionOutput:
        """Add path, a file or a folder in the repository, as a root of every fidelity of this practice, beside the roots each has, kept in session.json, as the Files app's file menu does with Add to practice. An empty path, one outside the project, one inside a .git folder, and one that is already a root of every fidelity of the practice are refused, and no fidelity takes it."""
        root = self.root_named(path)
        if all(root in output.roots for output in self.fidelity_outputs):
            raise OutputRootRefused(path, f"{path} is already a root of {self.short_name}")
        for output in self.fidelity_outputs:
            output.add_root(path)
        return self

    def root_named(self, path: str) -> Path:
        """The file or folder path names as a root, read from the repository; an empty path, which names nothing, a path
        outside the project, and a path inside a .git folder, which holds git's own record and no one's work, raise
        *OutputRootRefused*. A folder that is not there yet is a root the practice writes into."""
        if not str(path or "").strip():
            raise OutputRootRefused(path, "an empty path names no folder")
        project = self._session.checkout.root.resolve()
        root = (project / path).resolve()
        # A ticket's session works in its own worktree, beside the repository's own folder; a root may be in either.
        checkouts = {project, self._session.sessions.repo.root.resolve()}
        checkout = next((checkout for checkout in checkouts if root.is_relative_to(checkout)), None)
        if checkout is None:
            raise OutputRootRefused(path, f"{path} is outside the project {project.as_posix()}")
        if inside_version_control(root.relative_to(checkout).parts):
            raise OutputRootRefused(path, f"{path} is inside a .git folder, which holds git's own record, not anyone's work")
        return root

    @property
    def kept_roots(self) -> set[Path]:
        """Every root session.json keeps for a fidelity of this practice, a file or a folder, besides its own root."""
        return {root for output in self.fidelity_outputs for root in output.kept_roots} - {self.output_root}

    @property
    @data_field
    def added_roots(self) -> list[str]:
        """The files and folders a person added to this practice's fidelities as roots, each a path from the project,
        in name order: the Files app's file bar shows each at its top, under its own name, the project's top folder as ``.``."""
        return sorted(self._session.paths.from_project(root) or "." for root in self.kept_roots)

    def keep_root(self, root: Path) -> None:
        """Write this practice's files under root, kept in session.json relative to the workpath, so the root still
        names the same folder after the workpath moves."""
        relative = Path(os.path.relpath(Path(root).resolve(), self._session.work_root)).as_posix()
        self.change(lambda fields: setattr(fields, "root", relative), f"root {relative}")

    @mcp
    @agent_tool
    @noSessionLog
    def use_default_root(self) -> PracticeSessionOutput:
        """Write this practice's files under its default root again: the workpath plus the practice's own folder."""
        self.change(lambda fields: setattr(fields, "root", ""), "root default")
        return self


class OutputRootRefused(ValueError):
    """A path was chosen as the root a practice or a fidelity writes under that names no folder of the project: an empty
    path, a file, or a folder outside the project. Kept as a root, the agent would be told to write its files there."""

    def __init__(self, path: str, reason: str) -> None:
        super().__init__(f"{reason}; choose a folder in the repository as a root")
        self.path = path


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
class FidelitySessionOutput:
    """What one fidelity of a practice has in one session: where it writes each format, the files it declares there,
    the formats chosen for it, and the folder its validation reports go in. It reads and saves its own part of
    session.json, which its practice keeps under the fidelity's name."""

    # chosen_formats only ever holds formats the fidelity offers, each once. The chat bar's chips, the board's chips
    # and the Story UI's toggles all change them through choose_format, so every page shows one choice.

    def __init__(self, practice: PracticeSessionOutput, fidelity: FidelityGuidance) -> None:
        self._practice = practice
        self._fidelity = fidelity
        # The formats it uses from each group of the formats it writes, and its validation reports in the session.
        self.formats = FidelityFormats(self)
        self.validation_reports = ValidationReports(self)
        # The files it writes in the session: where each format goes, which are there, and which the branch changed.
        self.written = WrittenFiles(self)
        # The folders it proposes for the pieces the session's ticket works on, before a person confirms them as roots.
        self.proposed_roots = ProposedRoots(self)
        # The formats it offers, worked out from the outputs it declared: kept until it declares others.
        self._offered: tuple[DeclaredOutputs, list[str]] | None = None

    @classmethod
    @tool_subject
    def load(cls, session: str, practice: str, fidelity: str, *, call: ToolCall) -> FidelitySessionOutput:
        """The fidelity fidelity names, by its name (story_map, story-map) or its slug (stories-story-map), of the
        practice named practice in the session whose session.json is session, a path from the project the call names."""
        guidance = call.session_named(session).practice(practice).guidance
        found = guidance.fidelities.called(fidelity) or guidance.answers_to(fidelity)
        # The practice's own slug answers the practice, which is not one of its fidelities.
        if found is None or found is guidance:
            raise FidelityNotInPractice(guidance, fidelity)
        return found.session_output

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
    def offered_formats(self) -> list[str]:
        """The formats this fidelity writes, in the order its practice declares them: what a person can choose. An output
        named for what it holds, such as thin_slice, is files the fidelity writes, not a format, so it is not offered.
        Worked out once for the outputs the fidelity declares: every chip and command of every ticket asks it."""
        declared = self._fidelity.declared
        held = self._offered
        if held is None or held[0] is not declared:
            held = self._offered = (declared, [name for name in declared.outputs if Format(name).is_offered])
        return list(held[1])

    @property
    @data_field
    def chosen_formats(self) -> list[str]:
        """The formats chosen for this fidelity in the session, in the order chosen: what a story map edit renders to
        and what a chip shows picked. Until a person or an action chooses, the formats the project switches on for it,
        else its own format."""
        chosen = self.fields.formats
        return self.formats.switched_on if chosen is None else chosen

    @mcp
    @agent_tool
    @noSessionLog
    def choose_root(self, path: str) -> FidelitySessionOutput:
        """Write this fidelity's files under path, a folder in the repository, or read path, a file, as its root, apart from its practice's root; an empty path and one outside the project are refused: such as the stories scenarios and acceptance tests of one epic in story_tests/<epic>, while the story map stays in the practice's root, the project's .context."""
        self.keep_roots([self._practice.root_named(path)])
        return self

    @mcp
    @agent_tool
    @noSessionLog
    def add_root(self, path: str) -> FidelitySessionOutput:
        """Write this fidelity's files under path as well, a folder in the repository, or read path, a file, as one more root, beside the roots it has; an empty path and one outside the project are refused: such as one more sub-epic's folder in story_tests that the session's ticket works on, so the session holds that sub-epic's scenarios and story tests and no other's."""
        added = self._relative(self._practice.root_named(path))
        before = [self._relative(root) for root in self.roots]

        def with_root(fields: FidelityFields) -> None:
            # Added to the roots the file holds inside the change, so a root another chat adds at the same moment stays.
            fields.roots = list(dict.fromkeys([*(fields.roots or before), added]))

        self._change(with_root, f"root {added} added")
        return self

    @mcp
    @agent_tool
    @noSessionLog
    def propose_roots(self, names: list[str]) -> list[str]:
        """Return the folders this fidelity proposes to write under, each a path from the project as choose_root and add_root take it: the narrowest folder holding each piece the session's branch changed, and each piece names name, such as the aggregate or the story a ticket's text names (an aggregate's folder, a package, a sub-epic's folder in story_tests). Show them to the person and set only those confirmed."""
        return self.proposed_roots.proposed(names)

    @mcp
    @agent_tool
    @noSessionLog
    def choose_format(self, format: str, is_chosen: bool) -> FidelitySessionOutput:
        """Choose format for this fidelity in its session, or leave it out when is_chosen is false, saved in its
        session.json. A format the fidelity does not write is refused, as is leaving out the last format chosen. A
        practice switched off for the session takes the choice too, since an action sent to the agent still works on it."""
        named = Format(format).name
        if named not in self.offered_formats:
            raise FormatNotOfferedError(self._fidelity, format)
        return self.choose_formats([named], is_chosen)

    def choose_formats(self, names: list[str], is_chosen: bool) -> FidelitySessionOutput:
        """Choose each of names, formats this fidelity writes, or leave out each one, in one change of session.json.
        Refused when leaving them out would leave the fidelity no format chosen (*LastFormatLeftOut*), so it always writes
        in at least one."""
        if not names:
            return self
        defaults = self.formats.switched_on

        def chosen(fields: FidelityFields) -> None:
            # Worked out from the formats the file holds inside the change, so a format another chat chooses at the
            # same moment stays chosen, and the last format is never left out by two changes at once.
            held = defaults if fields.formats is None else fields.formats
            others = [each for each in held if each not in names]
            if not is_chosen and held and not others:
                raise LastFormatLeftOut(self._fidelity, held)
            fields.formats = held + [name for name in names if name not in held] if is_chosen else others

        self._change(chosen, f"format {', '.join(names)} {'chosen' if is_chosen else 'left out'}")
        self._session.guidance.changed()
        return self

    @property
    def _session(self) -> Session:
        return self._practice.session

    # A line an action logs names what it worked on: the practice's name and folder, which the practice answers, and
    # the fidelity and the format it worked at, which the fidelity answers. An action hands the log this object.

    @property
    def practice(self) -> PracticeSessionOutput:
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
        """What session.json keeps for this fidelity: the formats chosen, its own roots, and a file name per format for
        a single-file output."""
        return self._practice.fields.fidelity(self._fidelity.name)

    def _change(self, change: Callable[[FidelityFields], object], said: str) -> None:
        self._practice.change(lambda fields: change(fields.fidelity(self._fidelity.name)), f"{self._fidelity.name} {said}")

    def keep_roots(self, roots: list[Path]) -> None:
        """Write this fidelity's files under each of roots, such as the folders of the sub-epics a ticket works on in
        story_tests, apart from its practice's root; kept in session.json relative to the workpath, in place of every
        root it had."""
        relative = list(dict.fromkeys(self._relative(root) for root in roots))
        self._change(lambda fields: setattr(fields, "roots", relative), f"roots {', '.join(relative)}")

    def _relative(self, root: Path) -> str:
        """root as session.json keeps it: its path from the folder the session works in."""
        return Path(os.path.relpath(Path(root).resolve(), self._session.work_root)).as_posix()

    @property
    @data_field
    def root_paths(self) -> list[str]:
        """The folders this fidelity writes under (``roots``), each a path from the project, so the answer to a choice of
        root shows the roots it now has."""
        return [self._session.paths.from_project(root) for root in self.roots]

    @property
    def kept_roots(self) -> list[Path]:
        """The roots session.json keeps for this fidelity, files and folders; none while it keeps its practice's."""
        return [self._session.paths.folder_under_root(root) for root in self.fields.roots or []]

    @property
    def root(self) -> Path:
        """The first folder this fidelity writes under (``roots``)."""
        return self.roots[0]

    @property
    def roots(self) -> list[Path]:
        """The folders this fidelity writes under: its own roots when session.json names them, as ``roots`` or one
        ``root``, else its practice's output root."""
        return self.kept_roots or [self._practice.output_root]


class WrittenFiles:
    """The files one fidelity writes in a session: where it writes each format under its root, the files it declares
    there, whether any is there yet, and which the session's branch changed, so a page can show only those."""

    def __init__(self, output: FidelitySessionOutput) -> None:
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
            fidelity = practice.fidelities.entries.get(name)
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
        if path.endswith("/") and Format(label).is_code:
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
        by_content = {file for file in here if self._by_content and Format.from_extension(file.suffix) == Format(label)}
        return sorted(named | by_content, key=lambda file: file.as_posix())

    def _listed_elsewhere(self, placed: PracticeFiles, file: Path) -> bool:
        """Whether the graph placed file at another fidelity of this practice, one whose declared outputs list it, or,
        for a practice whose files are placed by what they hold, one that writes the file's format."""
        fidelity = placed.fidelity_of(file)
        if not fidelity or fidelity == self._fidelity.name:
            return False
        other = self._output.practice.fidelities.entries.get(fidelity)
        if other is None:
            return False
        written_there = self._by_content and Format.from_extension(file.suffix) in {Format(label) for label in other.outputs}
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


class FidelityFormats:
    """The formats one fidelity uses from each group of the formats it writes in a session, such as its diagram formats:
    those chosen there, else those choosing the group would choose."""

    def __init__(self, output: FidelitySessionOutput) -> None:
        self._output = output

    @property
    def _fidelity(self) -> FidelityGuidance:
        return self._output.fidelity

    def used_from(self, group: list[str]) -> list[str]:
        """The formats this fidelity uses from a group of the formats it writes, such as its diagram formats: those
        chosen there, else those it would choose. A chip standing for the group does each of them."""
        return self.chosen_from(group) or self.wanted_from(group)

    def chosen_from(self, group: list[str]) -> list[str]:
        """The formats chosen for this fidelity from group, in the order chosen."""
        return [name for name in self._output.chosen_formats if name in group]

    def is_chosen_from(self, group: list[str]) -> bool:
        """Whether group is chosen for this fidelity: every format of a diagram it writes, the draw.io file and the
        Claude Whiteboard board, else any format of the group."""
        chosen = self.chosen_from(group)
        if group and Format(group[0]).is_written_with_its_group:
            return all(name in chosen for name in group)
        return bool(chosen)

    def wanted_from(self, group: list[str]) -> list[str]:
        """What choosing group chooses: every format of a diagram this fidelity writes; for any other group the
        formats the project switches on for this fidelity in it, else its own format when group holds it, else group's
        first."""
        if group and Format(group[0]).is_written_with_its_group:
            return list(group)
        defaults = [name for name in self.switched_on if name in group]
        own = self._fidelity.own_format.name
        return defaults or [own if own in group else group[0]]

    def choose_from(self, group: list[str], is_chosen: bool) -> None:
        """Choose every format this fidelity would use from group, or leave out every one of group chosen for it, in one
        change, so a refusal leaves every format of the group as it was."""
        self._output.choose_formats(self.wanted_from(group) if is_chosen else self.chosen_from(group), is_chosen)

    @property
    def switched_on(self) -> list[str]:
        """The formats the project switches on for this fidelity until its session chooses, as the ``formats`` section
        of its ``.context/config.json`` says through the session's *FormatSettings*, each the fidelity writes and each
        once; its own format when the project switches on none, or none it writes. A fidelity that writes nothing, such
        as hardening, switches on nothing of its own."""
        own = [self._fidelity.own_format.name] if self._fidelity.own_format else []
        if not self._output.offered_formats:
            return own
        configured = self._output.practice.session.format_settings.switched_on_of(self._fidelity)
        if configured is None:
            return own
        offered = [name for name in dict.fromkeys(Format(each).name for each in configured) if name in self._output.offered_formats]
        return offered or own

