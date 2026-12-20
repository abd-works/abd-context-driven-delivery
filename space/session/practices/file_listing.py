"""FileListing - which of a session's files a page lists for the stages, practices and formats chosen and the fidelities
its link names."""

from __future__ import annotations

from functools import cached_property
from pathlib import Path
from typing import TYPE_CHECKING

from harness.markdown.format import Format
from space.session.files.file_manager import FileEntry

if TYPE_CHECKING:
    from space.session.area_files import AreaFiles
    from space.session.files.session_files import UncommittedFiles
    from space.session.session import Session
    from space.session.session_filter import SessionFilter
    from space.session.session_paths import SessionPaths


class FileListing:
    """*FileListing* is what a page, such as the Files app, lists of a session's files for the session's guidance
    selection and the fidelities the page's link names, and which of them Changes lists. The fidelities
    listed are those the selection covers once stages were chosen, else the ones the link names of the practices
    selected, in any stage, so a practice turned off hides its files then too, while the stage the selection shows
    for the ticket until someone chooses hides none a link names. A file is listed in the formats its own fidelity
    chose, as that fidelity's chips show them, whatever the stage's other fidelities chose, but for those whose chip a
    person pressed off in the panel or on the chat bar. Once the session has areas,
    a file none of them holds is left out; All files alone goes on listing every file. Each file it answers says ``is_listed`` and
    ``is_in_changes``, so a page draws what Python decided and restates no rule."""

    _CODE = Format("python").group

    def __init__(self, session: Session, linked: list[str], uncommitted: UncommittedFiles | None, paths: SessionPaths, session_filter: SessionFilter) -> None:
        self._session = session
        self._linked = list(linked)
        # The files changed since the last commit; none for a project in no git repository.
        self._uncommitted = uncommitted
        self._paths = paths
        self._filter = session_filter
        self._chosen_by_fidelity: dict[str, list] = {}

    @cached_property
    def listed(self) -> list[str]:
        """The fidelities whose files are listed, by slug: none while every practice is turned off, though the selection
        then covers every practice's fidelities for the actions and the trees, so no file of a practice is listed."""
        if self._is_no_practice_selected:
            return []
        stages = self._session.stages
        if stages.is_chosen:
            return [fidelity.slug for fidelity in stages.covered]
        of_practices = [fidelity.slug for fidelity in stages.of_practices]
        return [slug for slug in self._linked if slug in of_practices]

    @cached_property
    def _areas(self) -> AreaFiles:
        """The files the session's areas hold, asked once for the listing, and only by a list that follows them: what asks
        for it reads the session's knowledge graph, which All files never waits on."""
        return self._filter.area_files

    def of_fidelity(self, slug: str, entry: FileEntry) -> FileEntry:
        """entry, a file fidelity slug declares: listed while slug is listed and the format entry is in is one slug chose,
        and the session's areas hold it or it is yet to be written. The format is the one the fidelity declares the file
        in, such as a design canvas's Claude artifact, else the one its extension names, never the name the fidelity
        keeps its files under, such as the story map's thin_slice."""
        in_format = self._in_formats(entry, [slug])
        is_of_listed = slug in self.listed and (not entry.exists or self._areas.holds(entry.path))
        return entry.listed_as(is_of_listed and in_format, self._is_in_changes(entry, is_declared=True), self._hiding([slug], is_of_listed and not in_format))

    def of_root(self, entry: FileEntry) -> FileEntry:
        """entry, a file under the session's root: listed while it is in a format one of the fidelities listed that hold
        it chose, such as a design canvas in the diagram, and belongs to a fidelity listed, and the session's areas hold
        it. A file no fidelity declares, such as a practice's
        example, belongs to no practice, so it is listed only while no practice is selected, which filters no practice.
        The session's sketch holds a section for every practice and is the next thing its person reviews, so it is
        listed whatever is selected, as a file of the session's own folder is."""
        if self._paths.is_sketch(Path(entry.path)):
            return self.of_folder(entry)
        of_listed = [slug for slug in entry.fidelities if slug in self.listed]
        in_format = self._in_formats(entry, of_listed)
        belongs = (bool(of_listed) if entry.fidelities else self._is_no_practice_selected) and self._areas.holds(entry.path)
        return entry.listed_as(in_format and belongs, self._is_in_changes(entry, is_declared=bool(entry.fidelities)), self._hiding(of_listed, belongs and not in_format))

    def shows(self, entry: FileEntry) -> bool:
        """Whether the stages, practices and formats chosen show entry, a file with the fidelities whose files it is,
        whatever the session's areas hold: what a callout into it follows, since a link leads out of the session's own
        work as often as within it. A file no fidelity declares belongs to no practice, so none turned off hides it."""
        if not entry.fidelities:
            return True
        of_listed = [slug for slug in entry.fidelities if slug in self.listed]
        return bool(of_listed) and self._in_formats(entry, of_listed)

    def of_any(self, entry: FileEntry) -> FileEntry:
        """entry, a file under the session's roots as All files lists it: listed whatever stages, practices, fidelities
        and formats are selected, since those filters apply from Session files onwards."""
        return entry.listed_as(True, self._is_in_changes(entry, is_declared=bool(entry.fidelities)))

    def of_folder(self, entry: FileEntry) -> FileEntry:
        """entry, a file of a session's own folder or workpath, which a page opened on that folder lists whatever is
        selected, since the folder is no fidelity's output."""
        return entry.listed_as(True, self._is_in_changes(entry, is_declared=True))

    def _hiding(self, slugs: list[str], is_hidden_by_formats: bool) -> list[str]:
        """The labels of the format groups the fidelities called slugs chose, such as markdown or diagram, or of the chips
        on when theirs are all pressed off, when they alone leave a file out; none when they do not, so a page tells a
        list the formats emptied from one with no files yet."""
        if not is_hidden_by_formats:
            return []
        chosen = list(dict.fromkeys(format.name for slug in slugs for format in self._chosen_formats_of(slug)))
        shown = self._formats_shown
        return [label for label in chosen if not shown or label in shown] or shown

    def _in_formats(self, entry: FileEntry, slugs: list[str]) -> bool:
        """Whether entry is in a format one of the fidelities called slugs chose and no chip left out: a format one of
        them declares it in, such as the UX mockup's Claude artifact for a design canvas's canvas.json, else the one its
        extension names; a code file is in the code format whatever language its project writes it in, and a file of no
        fidelity listed has no formats chosen for it, so no format leaves it out."""
        groups = [format for slug in slugs for format in self._chosen_formats_of(slug)]
        if not groups:
            return True
        shown = self._formats_shown
        chosen = [format for format in groups if not shown or format.name in shown]
        formats = [declared for slug in slugs for declared in self._session.stages.formats_declaring(slug, entry.path)] or [entry.format]
        return any(format in chosen_format.used or chosen_format.name == self._CODE == Format(format).group for chosen_format in chosen for format in formats)

    def _chosen_formats_of(self, slug: str) -> list:
        """The formats the fidelity called slug enabled in the session (*Format*), each read once for the listing: a
        fidelity's own choice, as its chips show it, whatever the stage's other fidelities chose."""
        if slug not in self._chosen_by_fidelity:
            self._chosen_by_fidelity[slug] = [format for format in self._session.stages.formats_of(slug) if format.enabled]
        return self._chosen_by_fidelity[slug]

    def _is_in_changes(self, entry: FileEntry, is_declared: bool) -> bool:
        """In a git repository, a file changed or added since the last commit; in a plain folder, where nothing is ever
        committed, a file a fidelity declares or holds that is there."""
        return entry.path in self._uncommitted_named if self._uncommitted is not None else entry.exists and is_declared

    @cached_property
    def _uncommitted_named(self) -> frozenset[str]:
        """The files changed since the last commit, from the project's top, asked once for the listing."""
        return frozenset(self._uncommitted.from_top)

    @cached_property
    def _formats_shown(self) -> list[str]:
        """The formats no chip left out, asked once for the listing: each ask works out the ticket's stage."""
        return self._session.formats.shown

    @cached_property
    def _is_no_practice_selected(self) -> bool:
        return not any(practice.enabled for practice in self._session.practices.every)
