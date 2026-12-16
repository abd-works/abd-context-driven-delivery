"""FileViewFilter - which callouts of a file a file view shows: those the session's guidance selection leaves in."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

from space.session.files.file_manager import FileEntry

if TYPE_CHECKING:
    from harness.graph.graph import Node
    from harness.graph.violation import Violation
    from space.session.practices.file_listing import FileListing
    from space.session.session import Session


class FileViewFilter:
    """Which callouts of a file a file view shows. A page of the guidance page reads its files following the session's
    guidance selection, so a callout into a file of a stage, practice or format turned off is left out, as the files
    and nodes of every pane are, and so is what a step invokes or observes in such a file. A file no fidelity declares,
    such as a note, belongs to no practice, so no practice turned off hides a callout into it. Whether the session's
    areas hold the file does not matter: a link leads out of the session's own work as often as within it, such as a
    story's link to the story it replaces. A read that does not follow the selection, as an agent's, shows every
    callout."""

    def __init__(self, session: Session, follows_selection: bool = False) -> None:
        self._session = session
        self._follows_selection = follows_selection
        self._shown: dict[str, bool] = {}
        self._listing: FileListing | None = None

    def shows_file(self, path: str) -> bool:
        """Whether a callout into the file at path, named from the project, shows: every file while the read does not
        follow the selection; else a file no fidelity declares, or one the stages, practices and formats chosen show.
        Asked once for each file, since several callouts of one file reach the same one."""
        if not self._follows_selection:
            return True
        if path not in self._shown:
            self._shown[path] = self._selection_listing.shows(FileEntry(path, True).belonging_to(self._fidelities_holding(path)))
        return self._shown[path]

    def shows_violation(self, violation: Violation) -> bool:
        """Whether a broken rule of the file shows: every one while the read does not follow the selection, as an
        agent's; else only a rule the session's panes show (*SessionRulesChosen*)."""
        return not self._follows_selection or self._session.rules_chosen.shows(violation)

    def shows(self, connector: str, reached: Node) -> bool:
        """Whether what a step reaches by connector, such as invokes or observes, shows: the file it sits in shows."""
        return self.shows_file(self._file_of(reached))

    @property
    def _selection_listing(self) -> FileListing:
        if self._listing is None:
            guidance = self._session.guidance
            self._listing = guidance.listing(guidance.fidelities)
        return self._listing

    def _fidelities_holding(self, path: str) -> list[str]:
        """The fidelities of any practice, turned on for the session or not, that declare the file at path, by slug."""
        file = self._session.paths.path_named(path)
        outputs = self._session.session_practices.every.values()
        return [fidelity.slug for output in outputs for fidelity in output.fidelities if fidelity.session_output is not None and fidelity.session_output.written.holds(file)]

    def _file_of(self, node: Node) -> str:
        """The file node was read from, named from the project."""
        source = node.source
        return self._session.paths.from_project(Path(source.root or self._session.work_root, source.file).resolve())
