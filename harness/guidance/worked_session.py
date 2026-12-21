"""What guidance and the guidance actions ask of the session they work in. space/session's *Session*,
*Practice* and *Fidelity* answer these questions; space/session imports the framework, so the
framework names each by the questions it asks of it, extending the *CallSession* every call works in, as the action
catalogue names the fidelity an action runs on (*WorkedFidelity*)."""
from __future__ import annotations

from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import TYPE_CHECKING, Protocol

from harness.agent_tools.tool_call import CallSession

if TYPE_CHECKING:
    from harness.agent_tools.chat_pointer import ChatPointer
    from harness.agent_tools.tool_call import ToolCall
    from harness.graph.pattern_overlays import PatternOverlays
    from harness.guidance.guidance import FidelityGuidance

# The files a call names: one path, several, or none, written from the project's root or absolute.
NamedPaths = list[str] | str | None


class _FileText(Protocol):
    """A file of a session as it reads now: its text, and whether it is there at all."""

    @property
    def text(self) -> str:
        """The file's text; empty for a file that is not there."""

    @property
    def exists(self) -> bool:
        """Whether the file is there."""


class _SessionFiles(Protocol):
    """The files under a session's root, which the session finds for guidance, and reads for the comments on them."""

    def read(self, path: str) -> _FileText:
        """The file at path, named from the project, as it reads now."""

    def find(self, pattern: str) -> list[Path]:
        """Each file under the session's root that the glob pattern matches."""

    def from_root(self, entry: str) -> str:
        """A path a listing names, written from the session's root."""


class _SessionPaths(Protocol):
    """The paths of a session's project, which read the document a call names."""

    def document_named(self, content: str = "", paths: NamedPaths = None) -> str:
        """The text content holds, or the files at paths, read from the session's project."""

    def path_named(self, named: str | Path) -> Path:
        """The path a call names, read from the session's project."""

    def from_project(self, path: Path | str) -> str:
        """path, named from the session's project."""


class _InjectedRules(Protocol):
    """The rules a session's log holds until its next line names them."""

    def note(self, rules: object, path: str) -> None:
        """Hold rules as given to the agent after it edited the file at path."""


class _SessionLog(Protocol):
    """A session's log, which names the rules the agent was given after each edit."""

    @property
    def injected_rules(self) -> _InjectedRules:
        """The rules given since the log's last line."""

    def by(self, chat: ChatPointer | None) -> object:
        """The log as one chat writes it, each line pointing at that chat."""


class _SessionRecord(Protocol):
    """A session's record, the session.json it keeps, whose typed fields write themselves as a dict."""

    @property
    def fields(self) -> object:
        """The record's fields."""


class _TestTiers(Protocol):
    """The test tiers a session records for each module, each tier with its test tool."""

    @property
    def recorded(self) -> Mapping[str, Mapping[str, str]]:
        """Each module's tiers, by the module's path from the project."""

    def of(self, module: str) -> Mapping[str, str]:
        """The tiers module uses, each with its test tool."""

    def record(self, module: str, tiers: dict[str, str]) -> Mapping[str, str]:
        """Keep tiers beside the tiers module already holds, and answer the module's tiers."""


class _SessionGraph(Protocol):
    """The session's knowledge graph as a render asks it: made current before it is read."""

    def current(self, call: ToolCall | None = None) -> object:
        """Read again only the files changed since the graph read them, so it holds the working copy as it is now."""

    def read_again(self, files: list[Path]) -> None:
        """Read again exactly files, which the call has just written, waiting while another call changes the graph."""

    def node_at(self, practice: str, path: str) -> object | None:
        """The node of practice at path, as every pane names it, typed as *Node* only inside harness/graph; none when no
        node is at it now."""


class _FixSending(Protocol):
    """How the repository sends a chat its fixes: into its prompt for the person to send, or straight to it."""

    @property
    def kind(self) -> str:
        """The kind of command a fix goes to a chat as."""


class _Sessions(Protocol):
    """Every session of a session's repository, and how they send fixes to a chat."""

    @property
    def fix_sending(self) -> _FixSending:
        """How fixes are sent to a chat."""


class _BrokenPlace(Protocol):
    """One place in a file a rule breaks: its lines, the violation, and the words Fix this one comments with."""

    @property
    def range(self) -> object:
        """The lines it is on, typed as *Range* only inside harness/chat."""

    @property
    def violation(self) -> object:
        """The violation, with the rule it breaks."""

    @property
    def correction_comment(self) -> str:
        """What a comment asking for its fix says."""


class _CheckedFile(Protocol):
    """One file of a session, read with the rules it breaks."""

    @property
    def violations(self) -> Sequence[_BrokenPlace]:
        """Each place in the file a rule breaks."""

    def node_holding(self, lines: object) -> object | None:
        """The innermost node read from the file whose lines hold lines, a *Range* inside harness/chat; none when no
        node of any practice does."""


class _SessionFilter(Protocol):
    """The three areas a session works in: what its work changes, what uses that, and what that uses."""

    @property
    def areas(self) -> Mapping[str, Mapping[str, list[str]]]:
        """The node paths each area holds, by practice; an area nothing was put in holds none."""


class _Practices(Protocol):
    """A session's one instance of every practice."""

    @property
    def every(self) -> list[PracticeOutput]:
        """Every practice, switched on or off, without opening the session's graph."""

    def __getitem__(self, key: str) -> PracticeOutput:
        """The practice whose key is key, opened in the session's graph."""


class _SessionCheckout(Protocol):
    """The one checkout a session works in."""

    @property
    def root(self) -> Path:
        """The top folder of the session's one project."""


class WorkedSession(CallSession, Protocol):
    """The session a practice or a guidance action works in: its name and record, the checkout it works in, the folder
    it works in, its paths, which read the document a call names from its project, the files under its root, its log,
    which notes the rules an edit was checked against, the practices it works on, its graph, and the areas it narrows
    them to; and what a chat's comments read of it: its files and the rules they break, its nodes, and how it sends a chat
    its fixes."""

    @property
    def name(self) -> str:
        """The session's name."""

    @property
    def checkout(self) -> _SessionCheckout:
        """The one checkout the session works in."""

    @property
    def session_file(self) -> Path:
        """Its session.json."""

    @property
    def record_folder(self) -> Path:
        """The folder of its record on main."""

    @property
    def overlays(self) -> list[str]:
        """The patterns it overlays on its graph, by name."""

    @property
    def story_paths(self) -> Sequence[str]:
        """The paths of the stories its idea file links."""

    @property
    def record(self) -> _SessionRecord:
        """Its session.json."""

    @property
    def test_tiers(self) -> _TestTiers:
        """The test tiers it records for each module."""

    @property
    def practices(self) -> _Practices:
        """Its one instance of every practice, switched on or off, each found by its key."""

    @property
    def graph(self) -> object:
        """Its knowledge graph, typed as *Graph* only inside harness/graph."""

    @property
    def session_graph(self) -> _SessionGraph:
        """What keeps its knowledge graph, which makes it current before it is read."""

    @property
    def filter(self) -> _SessionFilter:
        """The areas it narrows its graph, its files and its checks to."""

    @property
    def pattern_overlays(self) -> PatternOverlays:
        """The pattern overlays it can lay on its graph, with those it applies."""

    def overlay_for_call(self, overlays: list[str]) -> None:
        """Overlay the patterns named on its graph for a call that only reads, without choosing them."""

    @property
    def work_root(self) -> Path:
        """The folder the session works in."""

    @property
    def session_files(self) -> _SessionFiles:
        """The files under the session's root."""

    @property
    def paths(self) -> _SessionPaths:
        """The paths of the session's project."""

    @property
    def log(self) -> _SessionLog:
        """The session's log."""

    @property
    def session_file_from_project(self) -> str:
        """Its session.json, named from the project, as a comment's prompt names the session it was written in."""

    @property
    def sessions(self) -> _Sessions:
        """Every session of its repository, and how they send fixes to a chat."""

    def file(self, path: str, rules: bool = False, cross_file: bool = False) -> _CheckedFile:
        """The file at path, named from the project, with the rules it breaks when rules is asked; with cross_file, the
        rules only the whole working copy finds count too."""

    def written_files_of(self, fidelity: object) -> WrittenOutput:
        """The files fidelity, a *Fidelity* of one of its practices, writes in the session, made once for it: they are
        read through the session's file manager, which harness/guidance does not import."""

    def validation_reports_of(self, fidelity: object) -> FidelityValidationReports:
        """The validation reports of fidelity, a *Fidelity* of one of its practices, in the session."""


class SessionFile(Protocol):
    """One file a fidelity declares in a session, as space/session's *FileEntry* answers it."""

    @property
    def path(self) -> str:
        """The file's path from the project."""


class WrittenOutput(Protocol):
    """The files one fidelity writes in a session: where each format goes, which are there, where a render of one of
    them is saved, and which a person reviews."""

    def output_paths(self) -> dict[str, list[str]]:
        """Where the fidelity writes each format in the session."""

    def files(self) -> dict[str, list[SessionFile]]:
        """The files the fidelity declares in the session, by format."""

    def saved_beside(self, source: Path, format: str) -> Path | None:
        """Where a render of the file at source into format is saved in the session."""

    def files_to_review(self) -> dict[str, list[SessionFile]]:
        """The files a person reviews for the fidelity, by format."""

    def every_file(self) -> list[Path]:
        """Every file the fidelity declares that is in the session."""

    def holds(self, file: Path) -> bool:
        """Whether file is one of the files the fidelity writes in the session."""

    def has_any(self, format: str) -> bool:
        """Whether any file of format the fidelity declares is there yet."""

    def documents(self) -> list[dict[str, Path]]:
        """Each document the fidelity writes, as its file in each format a render saves."""


class FidelityValidationReports(Protocol):
    """One fidelity's validation reports in a session, as space/session's *ValidationReports* keeps them."""

    def listed(self) -> list[object]:
        """The fidelity's reports in the session, oldest first."""

    def new(self) -> object:
        """A report of the fidelity made now."""

    def drop_older(self, saved: object) -> None:
        """Remove every report of the fidelity made before the one before saved."""


class FidelityOutput(Protocol):
    """What one fidelity has in the session its practice works in: the formats chosen for it there, and the files it
    declares there."""

    @property
    def chosen_formats(self) -> list[str]:
        """The formats chosen for the fidelity in the session, in the order they were chosen."""

    def choose_format(self, format: str, is_chosen: bool) -> object:
        """Choose format for the fidelity in the session, or stop choosing it."""

    @property
    def roots(self) -> list[Path]:
        """The folders the fidelity writes under in the session."""

    @property
    def written(self) -> WrittenOutput:
        """The files the fidelity writes in the session."""


class _NoWrittenFiles:
    """The files a fidelity writes in no session: none."""

    def output_paths(self) -> dict[str, list[str]]:
        return {}

    def files(self) -> dict[str, list[SessionFile]]:
        return {}

    def every_file(self) -> list[Path]:
        return []

    def saved_beside(self, source: Path, format: str) -> Path | None:
        return None

    def files_to_review(self) -> dict[str, list[SessionFile]]:
        return {}


class NoSessionOutput:
    """What a fidelity has while its practice works in no session: no format chosen, no root, and no file written, so a
    caller asks the same questions in a session or out of one and is never handed none."""

    chosen_formats: list[str] = []
    roots: list[Path] = []
    written = _NoWrittenFiles()

    def choose_format(self, format: str, is_chosen: bool) -> object:
        """Nothing is chosen outside a session."""
        return self


NO_SESSION_OUTPUT = NoSessionOutput()


class PracticeOutput(Protocol):
    """What one practice has in the session it works in: the session, the folder it writes in there, and what each of
    its fidelities has there."""

    @property
    def session(self) -> WorkedSession:
        """The session the practice works in."""

    @property
    def folder(self) -> Path:
        """The folder the session names for the practice."""

    def of_fidelity(self, fidelity: FidelityGuidance) -> FidelityOutput:
        """What fidelity has in the session."""
