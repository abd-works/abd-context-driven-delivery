"""Which files every pane of a session shows, one choice of three, and what that choice, with the stages, practices and
formats chosen, narrows every view of the session's knowledge graph to."""
from __future__ import annotations

from typing import TYPE_CHECKING, Literal

from harness.agent_tools import agent_tool, agent_toolset
from harness.agent_tools.agent_tools import noSessionLog, tool_subject
from harness.agent_tools.tool_call import ToolCall
from harness.graph.pattern_overlays import GraphOverlay
from harness.graph.schema_edges import SchemaKey
from harness.graph.schema_rules import SchemaOverlays
from harness.guidance.stages import STAGES
from harness.installation.data_class import data_field, identity, language_adapter
from harness.mcp.mcp_annotations import mcp
from space.session.practices.file_listing import FileListing

if TYPE_CHECKING:
    from space.session.files.session_files import UncommittedFiles
    from space.session.session import Session
    from space.session.session_record import SessionFields

# Which files every pane shows, one of them at a time: every file in the session's folders, whatever else is chosen; those
# of the chosen stages, practices, fidelities and formats; or of these, the ones changed since the last commit.
FilesShown = Literal["all", "session", "changes"]
ALL_FILES, SESSION_FILES, CHANGES = FILES_SHOWN = ("all", "session", "changes")


class UnknownFilesShownError(LookupError):
    """A press named a choice of files the panes do not offer: they offer all, session and changes."""

    def __init__(self, value: str) -> None:
        super().__init__(f"the panes show no files {value!r}: they show {', '.join(FILES_SHOWN)}")
        self.value = value


@identity("session_file")
@language_adapter(language="typescript")
@agent_toolset
class FilesFilter:
    """Which files every pane of a session shows: all, session or changes, one at a time; session before anyone chose.
    With the stages, practices and formats the session covers, it narrows every view of the session's knowledge graph."""

    def __init__(self, session: Session) -> None:
        self._session = session
        # The session's overlays last named, with what each pattern gives the graph (``_overlays_chosen``).
        self._overlays_made: tuple[tuple[str, ...], tuple[GraphOverlay, ...]] | None = None

    @classmethod
    @tool_subject
    def load(cls, session: str, *, call: ToolCall) -> FilesFilter:
        """The files filter of the session whose session.json is session, a path from the project the call names."""
        return call.session_named(session).files_filter

    @property
    @data_field
    def session_file(self) -> str:
        """Its session's session.json as a path from the project."""
        return self._session.session_file_from_project

    @property
    @data_field
    def value(self) -> FilesShown:
        """Which files every pane shows; those of the chosen stages, practices, fidelities and formats before anyone
        chose."""
        chosen = self._session.record.fields.guidance.files_shown
        return chosen if chosen in FILES_SHOWN else SESSION_FILES

    @mcp
    @agent_tool
    @noSessionLog
    def show(self, value: str) -> FilesFilter:
        """Show value, all, session or changes, in every pane of the session, in place of the files shown before; value
        pressed again shows session. Saved in session.json, raising the guidance version once. A value the panes do not
        offer is refused (*UnknownFilesShownError*)."""
        if value not in FILES_SHOWN:
            raise UnknownFilesShownError(value)

        def chosen(fields: SessionFields) -> None:
            fields.guidance.files_shown = SESSION_FILES if fields.guidance.files_shown == value else value

        self._session.record.update(chosen, f"guidance files {value} pressed")
        self._session.guidance_version.changed()
        return self

    def listing(self, linked: list[str]) -> FileListing:
        """What a page lists of the session's files for the stages, practices and formats chosen and linked, the
        fidelities its link names."""
        session = self._session
        return FileListing(session, linked, self._uncommitted if session.is_repository else None, session.paths, session.filter)

    @property
    def graph_filter(self) -> dict[str, list[str]] | None:
        """What every view of the knowledge graph is narrowed to, as the graph's filter takes it: the node types the
        fidelities covered write (``node_types_shown``), the format groups shown, and the files a node must be written
        in, those of the fidelities covered while a stage is off, and of these the ones changed while only the changes
        show; the node types alone while every file shows. Two stages write nodes of one type, such as the scenario of a
        scenarios file and that of a story test, so the files tell them apart. None when no file shows, so no node does."""
        if self.value == ALL_FILES:
            # Every file shows, yet a stage left out still hides the node types only it writes: Discovery alone shows
            # stories without their scenarios whatever files are shown (the person, 2026-12-17).
            types = self.node_types_shown
            return {"types": types} if types else {}
        chosen = {"types": self.node_types_shown, "formats": self._session.formats.shown}
        files = self._files_shown_of(are_all_covered=not chosen["types"])
        if files is not None:
            if not files:
                return None
            chosen["written_in"] = files
            # Of a few files changed, the folders the graph has not read yet say nothing, so no view stands them in its tree.
            chosen["paths"] = files if self.value == CHANGES else []
        return {key: named for key, named in chosen.items() if named}

    @property
    def node_types_shown(self) -> list[str]:
        """The node types the fidelities covered write, as each practice's schema declares them: those a fidelity
        creates and those of a lower one, which it builds out, so Discovery shows stories without their scenarios. A
        type whose schema names no fidelity, such as a context mapping, shows with any of its practice's. With them, the
        types each pattern the session overlays adds that refine a type shown, or that refine none and that no fidelity
        creates (SchemaOverlays.node_types_shown_with), so a view kept to these types by name keeps an overlay's nodes,
        such as the cdd_tool overlay's domain module. Empty, so every type shows, while every fidelity of the practices
        on is covered."""
        stages = self._session.stages
        covered = stages.covered
        if len(covered) == len(stages.fidelities_at(list(STAGES.names))):
            return []
        selected: dict[str, set[str]] = {}
        for fidelity in covered:
            selected.setdefault(fidelity.practice_guidance.key, set()).add(fidelity.name)
        shown: set[str] = set()
        overlays = self._overlays_chosen()
        for practice in {fidelity.practice_guidance.key: fidelity.practice_guidance for fidelity in covered}.values():
            writing = practice.schema.node_fidelities(list(practice.fidelities.entries))
            keys = {key for key in practice.schema.types if key not in writing or selected[practice.key].intersection(writing[key])}
            shown.update(node_type for key in keys for node_type in SchemaKey(key).node_types)
            if overlays:
                shown.update(SchemaOverlays(practice.key, overlays).node_types_shown_with(practice.schema, keys))
        return sorted(shown)

    @property
    def shows_scenarios(self) -> bool:
        """Whether the stages chosen show the scenarios a story holds, so every page that draws stories, such as the
        Story UI, shows or hides them as this says: shown while every node type shows, else while the types the
        fidelities covered write hold the scenario's. Discovery alone shows stories without their scenarios (the person,
        2026-12-17)."""
        types = self.node_types_shown
        return not types or any(node_type in types for node_type in SchemaKey("scenario").node_types)

    def _files_shown_of(self, are_all_covered: bool) -> list[str] | None:
        """The files Session files lists, or Changes of them, named from the folder the session works in, as the nodes of
        its graph name theirs; none named when no file is left out."""
        changed = self._uncommitted.from_work_root if self.value == CHANGES else None
        if are_all_covered:
            return changed
        files = self._session.session_files
        fidelities = [fidelity.slug for fidelity in self._session.stages.covered]
        listed = files.named_from_work_root(entry.path for entry in files.listed_by(self.listing(fidelities), files.in_roots()) if entry.is_listed)
        return listed if changed is None else sorted(set(changed) & set(listed))

    def _overlays_chosen(self) -> tuple[GraphOverlay, ...]:
        """What each pattern the session overlays on its graph gives it, made once for each choice of overlays, since
        every view of the graph asks for the node types shown."""
        named = tuple(self._session.overlays)
        if self._overlays_made is None or self._overlays_made[0] != named:
            patterns = self._session.pattern_overlays().patterns if named else []
            self._overlays_made = (named, tuple(pattern.graph_overlay for pattern in patterns))
        return self._overlays_made[1]

    @property
    def _uncommitted(self) -> UncommittedFiles:
        return self._session.session_files.uncommitted
