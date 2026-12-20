"""Session — one named piece of work in a project: its folder, its workpath, its practices, its log, and its handoffs."""

from __future__ import annotations

import os
from pathlib import Path
from typing import TYPE_CHECKING

from harness.agent_tools import agent_instructions, agent_tool, agent_toolset, tools
from harness.agent_tools.agent_tools import noSessionLog, subAgent, tool_subject
from harness.agent_tools.tool_call import ToolCall
from harness.annotations.annotation import hosted_only
from harness.chat.chat import Chat
from harness.graph.graph import Graph
from harness.graph.pattern_overlays import PatternOverlays
from harness.installation.data_class import data_field, identity, language_adapter
from harness.installation.files import command, skill
from harness.mcp.mcp_annotations import idempotent, long_call, mcp, waits_for_news
from harness.graph.format_settings import FormatSettings
from harness.installation.context_config import CONTEXT_FOLDER, ContextConfig
from space.repo.cdd_written import VALIDATION_REPORTS_FOLDER
from space.repo.repo import Repo
from space.session.chat_injections import ChatInjections
from space.session.decision_records import FORMAT_FILE, DecisionRecords
from space.session.files.file_manager import FileEntry, FileText, FolderEntry, LinkedFile
from space.session.files.file_view_filter import FileViewFilter
from space.session.files.session_explorer import SessionExplorer
from space.session.files.session_file import RuleReads, SessionFile
from space.session.files.session_files import SessionFiles
from space.session.handoffs import HANDOFF_FORMAT_FILE, Handoffs
from space.session.idea_file import IdeaFile
from space.session.practices.guidance_selection import GuidanceSelection, SelectionPart, ViolationsReport
from space.session.practices.rules_chosen import SessionRulesChosen
from space.session.practices.practice_session_output import PracticeSessionOutput
from space.session.practices.session_practices import SessionPractices
from space.session.session_checkout import SessionCheckout
from harness.panes.panes import PaneLayout
from space.session.session_folder import SessionFolder
from space.session.session_graph import SessionGraph
from space.session.session_hierarchy import SessionHierarchy
from space.session.session_log import SessionLog
from space.session.session_paths import SessionPaths
from space.session.session_record import SESSION_FILE, SessionFields, SessionRecord
from space.session.session_filter import Area, AreaFileAdded, AreaNode, SessionFilter
from space.session.test_tiers import TestTiers
from space.session.validation.accepted_violations import ACCEPTED_VIOLATIONS_FILE, AcceptedViolations
from space.session.validation.changed_artifact import AfterEditChecks, ChangedArtifact
from space.work_state import COMPLETE_FOLDER, SESSIONS_FOLDER

if TYPE_CHECKING:
    # Named only for typing: a toolset the module holds at run time would be published again as this toolset's tools.
    from space.session.files.file_comments import FileComments
    from space.session.sessions import Sessions

MAIN_SESSION_NAME = "main"
_DECISION_RECORDS_FOLDER = "cdr"


class SessionNotFoundError(LookupError):
    """A tool named a session.json that is not there, such as a session closed or moved since the board read it."""

    def __init__(self, session: str) -> None:
        super().__init__(f"no session at {session!r}: name the session.json of the session to work on")
        self.session = session


class MainStaysOpenError(ValueError):
    """Raised when a tool would close main, the default session, which stays open on the board, or a board tool would
    archive, delete, or shelve it, or edit its text or tags, which the board keeps for no ticket's work. It names what
    was asked of main."""

    def __init__(self, action: str) -> None:
        self.action = action
        super().__init__(f"main is the default session and stays open; it cannot {action}")


class NoSessionWorksInError(PermissionError):
    """A project folder holding no .sessions folder and no clone, so no session works there and none of its files is
    served. It names the folder."""

    def __init__(self, folder: str) -> None:
        super().__init__(f"no session works in {folder}: it holds no .sessions folder and is no clone, so none of its files is served")
        self.folder = folder


class NotAPatternError(ValueError):
    """An overlay was asked for by a name that is no registered pattern."""

    def __init__(self, names: list[str], patterns: list[str]) -> None:
        self.names = names
        super().__init__(f"{', '.join(names)} is no pattern; the patterns are {', '.join(patterns)}")


class UnknownPracticeError(ValueError):
    """A session was asked for a practice it does not know, such as astrology. It names the practice, so a caller can
    say which request was refused."""

    def __init__(self, practice: str) -> None:
        self.practice = practice
        super().__init__(f"Unknown practice {practice}")


@hosted_only
class SessionFileTools:
    """The tools that list, read, and write a session's files, and put a file into a chat's context: each asks the
    session's *SessionFiles*, the part that owns its files."""

    session_files: SessionFiles

    @idempotent
    @long_call
    @mcp
    @agent_tool
    @noSessionLog
    def all_files(self) -> list[FileEntry]:
        """List every file in this session's folders, the folder it works in and the folder each of its practices writes in, each once with its path from the project, its format and where it is published: what the guidance panel's All files shows. Every one is listed (is_listed) whatever stages, practices, fidelities and formats are selected: those filters apply to Session files (ticket.files_under_workpath) and Changes, never to All files, so no file names its fidelities here and the listing never waits on the session's knowledge graph. Each says too whether the branch changed it, and whether it changed since the last commit (is_in_changes). What git ignores, such as node_modules, is left out."""
        files = self.session_files
        return files.every_one_by(self.guidance.listing(self.guidance.fidelities_of_practices), files.in_roots())

    @idempotent
    @mcp
    @agent_tool
    @noSessionLog
    def read_file(self, path: str = "") -> FileText:
        """Return the text of path, a file in this repository or under a folder this session's practices write to, such as its ticket's worktree, with its version, which write_file takes back; no text and no version when the file is gone, such as one deleted since the board listed it. A path inside a .git folder is refused."""
        return self.session_files.read(path)

    @mcp
    @agent_tool
    @noSessionLog
    def write_file(self, path: str, text: str, version: str = "") -> FileText:
        """Save text as the whole of path, a file in this repository or under a folder this session's practices write to, named as read_file names it; the file as saved, with its new version. version is the one read_file, or the last write_file of the file, answered; none for a file not there yet. A file changed on disk since that read is refused and left as it is: read it again and write from what it holds. A path inside a .git folder is refused."""
        return self.session_files.write(path, text, version)

    @mcp
    @agent_tool
    def delete_file(self, path: str) -> str:
        """Delete path, a file, or a folder with every file in it, named from the project or absolute, as the Files app's file menu asks once the person confirmed; answer the path deleted, from the project. Only what lies under the session's roots is deleted: a path outside them is refused (PathOutsideRootsError), as is a root itself or a folder holding one (RootDeleteRefused), a path not there (NamedPathNotFoundError), the session's own session.json or a folder holding it (SessionRecordWriteRefused), a path inside a .git folder or a folder holding one (VersionControlPathRefused), and a read-only file or a folder holding one (ReadOnlyDeleteRefused), and, once the session has areas, a file none of them holds or a folder holding one (PathOutsideAreasError), but for the session's own folders. Every path the delete would remove is checked before anything is deleted; a link is deleted alone, never the folder it points to; and a folder's delete the file system stops part of the way says so (FolderPartlyDeleted). Nothing is kept to undo it. The session's graph then drops what it read from the path, as the check after an edit drops a file deleted by hand."""
        deleted = self.session_files.delete(path)
        ChangedArtifact(self, path).check()
        return deleted

    @mcp
    @agent_tool
    @noSessionLog
    def check_changed_artifact(self, path: str, named_by_person: bool = False, call: ToolCall | None = None) -> ChangedArtifact:
        """Run the graph rules on path, a file just edited or a file or folder the Files app's file menu validates, named as read_file names it, with no explicit validate: Validate runs on that path alone for each fidelity the session's guidance selection shows, of a practice the session works on, that declares it (for a folder, any file in it), saving a report and logging its validate line, so the chat bar's violation count follows the edit. It answers at once, saying the session's after-edit worker checks the path once the checks before it are done; the worker reads the file into the session's graph, runs the rules and logs the validate line, one check after the other, each path once however often it was edited meanwhile. A path outside the session's roots is checked by none, put off for nothing. The chat bar calls it after each edit the agent makes. Once the session has areas, a file none of them holds is not checked after an edit; named_by_person says the person chose the path, as the file menu's Validate does, so it is checked wherever it lies."""
        return ChangedArtifact(self, path, call, named_by_person).check()

    @idempotent
    @mcp
    @agent_tool
    @noSessionLog
    def hand_edit_refusal(self, path: str) -> str:
        """Why the agent's Edit or Write of path, named from the project or absolute, is refused: the project refuses hand edits (``refuse_hand_edits`` in its `.context/config.json`, off unless set) and path is a model file of a practice the session works on, such as the story map, changed only through that practice's node tools, which the answer lists (``PracticeGuidance.hand_edit_refusal``). Empty for any other file, which the agent may edit. Opens no graph, so it answers at once; the chat bar asks it before every Edit and Write the agent makes."""
        if not self.context_config.refuses_hand_edits:
            return ""
        reasons = (output.guidance.hand_edit_refusal(path) for output in self.own_practices.values())
        return next((reason for reason in reasons if reason), "")

    @idempotent
    @long_call
    @mcp
    @agent_tool
    @noSessionLog
    def file(self, path: str, rules: bool = False, cross_file: bool = False, folds: bool = False, follows_selection: bool = False) -> SessionFile:
        """Return path, a file named as read_file names it, as the viewer shows it, refused when the file is not there, such as one deleted or moved since a page listed it, or is longer than the viewer shows: its text and language, the comments on it, and with any of folds, rules or cross_file the folds of its classes, operations, and properties. With folds alone, the folds and no broken rule. With rules, the rules it breaks read on its own, under a second; with cross_file, the rules only the whole working copy finds broken in it, linking files and practices, which takes far longer. Each on its range of lines. All off, browsing never reads a graph. With follows_selection, as every pane of the guidance page reads a file, its callouts follow the session's guidance selection: a link into a file of a stage, practice or format turned off is left out, and so is what a step invokes or observes in such a file, while a file no fidelity declares always shows; whether the session's areas hold the file does not matter, since a link leads out of the session's own work as often as within it. Without it, as an agent reads, the answer holds every callout."""
        return SessionFile(self, path, RuleReads(rules, cross_file, folds), FileViewFilter(self, follows_selection))

    @mcp
    @agent_tool
    @noSessionLog
    def add_to_chat_context(self, chat: str, path: str, start_line: int = 0, end_line: int = 0) -> Chat:
        """Add path, a file named from the project, or its lines start_line to end_line, to the context of chat, a chat's id: a fill in its prompt box that goes with the person's next prompt, as Claude's own file viewer adds a file. The whole file goes as an @ mention of its path; lines go as the path and range with each line quoted. A chat that is not connected refuses it."""
        text = self.file(path).range(start_line, end_line).context if start_line else f"@{path} "
        added_to = Chat.load(chat)
        added_to.mailbox.put("fill", text)
        return added_to

    @mcp
    @agent_tool
    @noSessionLog
    def reveal_file(self, path: str) -> FolderEntry:
        """Show path, a file or folder named from the project or absolute, in the system's file browser on the machine the cdd server runs on, which is the person's own, as the Files app's file menu asks: Windows Explorer with the file selected, Finder revealing it on a Mac, else its folder in the desktop's file manager. Answer it as its folder lists it. A path outside the session's roots is refused (PathOutsideRootsError) and starts no browser, as is one inside a .git folder; a path that names nothing raises FileNotThere."""
        return self.session_files.file_manager.reveal(path)

    @idempotent
    @mcp
    @agent_tool
    @noSessionLog
    def diagram_link(self, diagram: str, link: str) -> LinkedFile:
        """The file a link in diagram, a .drawio file named from the project, names, read beside the diagram as the story map's drawing writes it, such as ../story_tests/a/b_story.test.md or story-map.md#e-register: its path from the project, the heading its anchor names, and whether it is there to open, as the draw.io viewer asks when the person presses the link. A link to a file outside the session's roots is refused (PathOutsideRootsError), so nothing of that file is shown."""
        return self.session_files.file_manager.linked_file(diagram, link)

    @idempotent
    @mcp
    @agent_tool
    @noSessionLog
    def page_files_folder(self) -> str:
        """The folder an HTML page shown in the Files app finds its own scripts, styles and images in: the top folder of the session's project. A folder no session works in, one holding no .sessions folder and no clone, is refused (NoSessionWorksInError), so the Files server serves none of its files; so is a session whose session.json is kept outside the project's .sessions folder, open or closed, such as notes/session.json, which no session the project tracks keeps (SessionNotFoundError)."""
        kept_in = self._sessions.folder.resolve()
        record = self.record_folder.resolve()
        if kept_in != record and kept_in not in record.parents:
            raise SessionNotFoundError(Path(os.path.relpath(record / SESSION_FILE, self._sessions.root)).as_posix())
        root = self.checkout.root
        if not self.repo.is_clone and not (root / SESSIONS_FOLDER).is_dir():
            raise NoSessionWorksInError(str(root))
        return str(root)

    @mcp
    @agent_tool
    @noSessionLog
    def choose_folder(self, title: str) -> str:
        """Open the system's folder chooser on the machine the cdd server runs on, which is the person's own, headed title, as a Browse button asks, and answer the folder the person chose; empty when they cancel."""
        return self.session_files.file_manager.choose_folder(title)

    @idempotent
    @long_call
    @mcp
    @agent_tool
    @noSessionLog
    def listed_files(self, fidelities: list[str]) -> ListedFiles:
        """List the files the Files app shows for Session files and Changes: those a person reviews for each of fidelities, slugs such as stories-story-map that the page's link or the guidance selection names, then every other file under the folder the session works in, each once, keeping only those a page lists (is_listed) for the stages, practices and formats selected and those fidelities, each saying whether it changed since the last commit (is_in_changes); with the formats that left out a file it would list, when the formats chosen did, so the page says why its list is empty."""
        listing = self.guidance.listing(fidelities)
        outputs = {output.fidelity.slug: output for practice in self.own_practices.values() for output in practice.fidelity_outputs}
        of_fidelities = [listing.of_fidelity(slug, entry) for slug in fidelities if slug in outputs for entries in outputs[slug].written.files_to_review().values() for entry in entries]
        return ListedFiles([*of_fidelities, *self.session_files.listed_by(listing, self.session_files.under_root())])


class ListedFiles:
    """The files a page lists for the session's guidance selection and the fidelities its link names, as the Files app's Session files and Changes show them: the files of those fidelities first, then every other file under the session's workpath, each once and only those the session says a page lists; and, when the formats chosen left out a file the page would list, the formats that left it out, so the page can say why its list is empty."""

    def __init__(self, answered: list[FileEntry]) -> None:
        self._answered = answered

    @property
    @data_field
    def files(self) -> list[FileEntry]:
        """Each file a page lists, the fidelities' files first, each once by its path."""
        once: dict[str, FileEntry] = {}
        for entry in self._answered:
            if entry.is_listed:
                once.setdefault(entry.path, entry)
        return list(once.values())

    @property
    @data_field
    def hidden_by_formats(self) -> list[str]:
        """The formats chosen that left out a file the page would list, as the first file they left out says; none when
        no format left one out."""
        return next((entry.hidden_by_formats for entry in self._answered if entry.hidden_by_formats), [])


@hosted_only
class SessionGuidanceTools:
    """The tools that read and change a session's guidance selection, which the session holds (*GuidanceSelection*)."""

    guidance: GuidanceSelection
    checkout: SessionCheckout

    @idempotent
    @mcp
    @agent_tool
    @noSessionLog
    def guidance_selection(self) -> GuidanceSelection:
        """Return the session's guidance selection: each stage and practice selected or not, the formats the selected stages' fidelities of the selected practices offer, each selected or not, those fidelities by slug, and the version every change raises. The chat bar's stage buttons, practice dots and format chips and the Files app's toggles all show it."""
        return self.guidance

    @idempotent
    @long_call
    @mcp
    @agent_tool
    @noSessionLog
    def graph_filter(self) -> dict[str, list[str]] | None:
        """Return what the session's guidance selection narrows every view of the knowledge graph to, as graph.explorer_trees takes it as its filter: the node types the chosen stages and practices write, the format groups shown, and, while a stage is off or only the changes show, the files a node must be written in, named from the folder the session works in. Empty while nothing narrows it, as with All files; none when no file shows, so no node does. A page reads it again whenever the guidance selection changes."""
        return self.guidance.graph_filter

    @mcp
    @agent_tool
    @noSessionLog
    def toggle_guidance(self, part: SelectionPart, name: str) -> GuidanceSelection:
        """Select the stage (such as discovery), practice (such as stories), or format group (such as markdown) called name beside those selected, or no longer, as a press on the chat bar or the guidance panel asks; part is stage, practice, format, or files. Which rules every pane shows is the session's too: part rules turns the collection whose key is name on or off, a practice's shared rules (stories) or one fidelity's (stories/story_map); part rule turns one rule of it on or off alone (stories/story_map/verb-noun-format); part cross_file, with name empty, turns on or off the rules only the whole working copy finds. Which files every pane shows is one choice, all, session or changes: the one pressed takes the place of the one before, and pressed again leaves session. Save it in session.json, raise the version once, and return the selection. Before anyone chose stages, a stage toggles beside the one the session's ticket stands in. A practice selected is one the session works on; a format group selected is chosen for every selected fidelity offering it. A format group pressed while a pane other than the File Explorer is the parent (*PaneLayout.chooses_one_format*) takes the place of the others in the same change, whichever page it was pressed on, the guidance panel or the chat bar. Part master makes the format group called name the master, the one chosen format the others follow, choosing it as well when it was left out; the former master stays chosen, and a master left out is the master no longer."""
        return self.guidance.toggle(part, name, part == "format" and PaneLayout.load(project=self.checkout.root).chooses_one_format)

    @long_call
    @mcp
    @agent_tool
    @noSessionLog
    def synch_format(self, name: str, call: ToolCall | None = None) -> GuidanceSelection:
        """Write every change the format group called name (such as markdown or diagram) has not written, as a press on its count in the guidance panel asks: a group switched off is switched on first, as toggle_guidance chooses it, then every format switched on writes what it has not (graph.synch). A file changed by hand that a waiting edit cannot be written over keeps the group failed, saying why. Raise the version and return the selection, each group with how many changes it is behind and what failed on its last write."""
        return self.guidance.synch(name, call, PaneLayout.load(project=self.checkout.root).chooses_one_format)

    @mcp
    @skill
    @agent_instructions
    def set_up_areas(self, ticket: str = "") -> str:
        """Set up the three areas this session narrows its checkout's knowledge graph to, for its ticket {{ticket}}, from the repository's graph, never from a guess: the primary area of change (the nodes the work adds to and changes), the areas impacted (the nodes that use them, which may change a little and are tested again) and the areas depended on (the nodes they use), in every practice the session has on, then confirm them with the person. Run it when a session opens with no primary area of change, and again when the work turns out to reach further. Pass the same session argument to every session tool this calls."""
        """Step 1 - Read what the ticket works on: its text (session.show, and the title and description its session.json keeps) and the names it uses: epics, sub-epics, stories and scenarios, bounded contexts, aggregates, modules, classes and screens. Write them down as the names to look for."""
        """Step 2 - Read what the branch changed: `git diff --name-only <default branch>...HEAD` plus the uncommitted files in the session's worktree. Each changed file is evidence of a node the work changes."""
        """Step 3 - Read the repository's knowledge graph before assuming anything: for each name, find its node with graph.return_nodes (filter name, practice, type) or session.graph_trees, and for each changed file the nodes read from it; take each node's path, as the explorer's row ends with it (id:<path>), never its name. Look in every practice the session has on (session.guidance_selection): the story map's epics, sub-epics, stories and scenarios, the domain model, the modules, packages and classes of the code, and the screens. In a large repository the work almost always changes nodes that are already there: find them, even when the ticket asks for something new."""
        """Step 4 - Work the areas out: session.work_out_areas with the primary area of change, the node paths by practice key that Step 3 found the work adds to and changes, such as {"stories": ["sell-books/fill-cart"], "clean_engineering": ["shop/cart"]}. It sets the primary area and works out from the graph's links the areas impacted and the areas depended on."""
        """Step 5 - Show the person the three areas: for each, the nodes by practice, each by its path with its name, and the evidence for each node of the primary area (the name the ticket uses, or the file the branch changed). Ask them to confirm or correct them, and correct them as they say with session.set_area, session.add_to_area and session.remove_from_area; generate nothing before they answer."""
        """Step 6 - Add new work to the models that are already there, under the nodes of the primary area of change: a new story under its sub-epic on the story map, a new class in its module, a new screen in the UX map. Never start a new, empty story map, model or module beside the ones the repository keeps. Whenever a later step reaches a node outside the areas, add it with session.add_to_area and tell the person."""
        return "Session areas worked out from the graph and confirmed."

    @idempotent
    @waits_for_news
    @long_call
    @mcp
    @agent_tool
    @noSessionLog
    def guidance_selection_after(self, version: int, changes_mark: str = "", changes_at: int = -1) -> GuidanceSelection:
        """Return the session's guidance selection once its version is past version, or, with changes_mark as the page last read it, once other files are changed since the last commit, or, with changes_at as the page last read it, once the session graph's change log holds a change past it, so each format's count of changes behind is drawn after every edit: at once when it already is, else as soon as a change raises it, else after GUIDANCE_WAIT_SECONDS with it unchanged. A page holds one such call open, so a selection made anywhere reaches it in a fraction of a second."""
        self.guidance.wait_past(version, changes_mark, changes_at)
        return self.guidance

    @idempotent
    @long_call
    @mcp
    @agent_tool
    @noSessionLog
    def open_report(self, practice: str, fidelities: list[str]) -> ViolationsReport:
        """Return the violations report of practice's rules, a practice's key such as stories, for each of fidelities, each a fidelity such as story_map or empty for the practice's shared rules, as the guidance panel's count of one collection, or the Knowledge Graph's count of the practice over every fidelity counted, opens it in the right panel: each violation of the rules each count counts (every rule of a collection while it is off) in each file the session lists for its fidelity, every fidelity of the practice the selection covers for its shared rules, each read in turn with its rules through file, so the report lists what the counts count; its title, the practice and its one fidelity in words or the practice alone for several; how many files it listed and read; and why each file it could not read was not. A file listed but not there yet is not read. It tells whoever listens to the call which file it reads."""
        return ViolationsReport(self, practice, fidelities).read()


@hosted_only
class SessionTestTierTools:
    """The tool that records a test tier a module uses, which the session holds (*TestTiers*)."""

    test_tiers: TestTiers

    @mcp
    @agent_tool
    def record_test_tier(self, module: str, tier: str, tool: str) -> dict[str, dict[str, str]]:
        """Record in session.json that the tests of module use tier, written with the test tool named, beside the tiers the module already holds, and return the module's tiers. module: the module's folder, named from the project's root, such as space/kanban. tier: unit, which every module uses; server, for a module that publishes operations through the cdd server or another server; or web, for a module that shows a page. tool: the test tool of that tier, such as mamba, vitest, or playwright. A generate or a render that writes tests records the tiers it can tell; call this for a tier it asks you to decide. A story of a module whose record names the server or web tier needs a test at that tier. Another tier, or an empty tool, is refused and nothing is recorded."""
        tiers = self.test_tiers.record(module, {tier: tool})
        return {self.test_tiers.path_of(module): tiers}


@hosted_only
class SessionFilterTools:
    """The tools that read and edit the three areas a session narrows its checkout's graph to, which the session holds
    (*SessionFilter*)."""

    filter: SessionFilter
    session_files: SessionFiles
    session_graph: SessionGraph

    @idempotent
    @mcp
    @agent_tool
    @noSessionLog
    def areas(self) -> dict[str, Area]:
        """Return the three areas this session narrows its checkout's knowledge graph to, each with the node paths it holds by practice: primary_area_of_change, the new code or the packages, epics, sub-epics, stories, scenarios and model nodes the work changes; areas_impacted, the nodes that use the primary area, which may change a little and are tested again; areas_depended_on, the nodes the primary area uses. An area nothing was put in holds none."""
        return self.filter.areas

    @mcp
    @agent_tool
    def set_area(self, area: str, practice: str, paths: list[str]) -> dict[str, Area]:
        """Make paths the nodes of practice (its key, such as stories or clean_engineering) that area holds, in place of those it held, keep it in session.json, and return every area. area is primary_area_of_change, areas_impacted or areas_depended_on. Each path is a node's path in the session's knowledge graph, as the explorer's row ends with it (id:<path>), such as sell-books/fill-cart/add-book-to-cart, never its name: a path no node of the practice is at is refused, naming it, and nothing is kept."""
        return self.filter.set(area, practice, paths)

    @mcp
    @agent_tool
    def work_out_areas(self, primary_area_of_change: dict[str, list[str]]) -> dict[str, Area]:
        """Set primary_area_of_change, the node paths by practice key the work adds to and changes, such as {"stories": ["sell-books/fill-cart"], "clean_engineering": ["shop/cart"]}, and work out from the session's knowledge graph the other two areas in place of what they held: areas_impacted, the nodes whose links (calls, a step's invoked operation, a story's realizing class) reach a node in it or under it, and areas_depended_on, the nodes its links reach. Keep them in session.json and return every area, for the person to confirm or correct with set_area, add_to_area and remove_from_area. A path no node is at is refused, naming it, and nothing is kept."""
        return self.filter.work_out(primary_area_of_change)

    @mcp
    @agent_tool
    def add_to_area(self, area: str, practice: str, paths: list[str]) -> dict[str, Area]:
        """Add paths, node paths of practice as set_area takes them, to those area holds, each once, as the work reaches further; keep it in session.json and return every area. A path no node of the practice is at is refused, naming it, and nothing is kept."""
        return self.filter.add(area, practice, paths)

    @mcp
    @agent_tool
    def remove_from_area(self, area: str, practice: str, paths: list[str]) -> dict[str, Area]:
        """Take paths, node paths of practice, out of area, such as a story the work no longer touches or a node renamed or removed since; keep it in session.json and return every area."""
        return self.filter.remove(area, practice, paths)

    @idempotent
    @long_call
    @mcp
    @agent_tool
    @noSessionLog
    def area_nodes(self, call: ToolCall | None = None) -> dict[str, list[AreaNode]]:
        """Return the three areas this session narrows its checkout's knowledge graph to, as areas does, each with its nodes as a person reads them: every node's practice, path, name and kind, such as Story. A path no node is at any more, such as a story renamed since, comes with no name, so it can be taken out with remove_from_area. The graph is made current first, unless every area is empty."""
        if self.filter.shown_areas:
            self.session_graph.current(call)
        return self.filter.nodes

    @idempotent
    @long_call
    @mcp
    @agent_tool
    @noSessionLog
    def matching_nodes(self, text: str, call: ToolCall | None = None) -> list[AreaNode]:
        """Find nodes to put in an area: at most 20 nodes of the whole graph, whatever the areas hold now, each with its practice, path, name and kind. text is a node's whole path, or part of its name in any case; the node of that very name comes first, then names starting with text, then names holding it, the highest in its tree first. A file nothing has read yet that names text is read first. Put one in an area with add_to_area, by its practice and path."""
        self.session_graph.current(call)
        self.graph.reads.open_files_naming(text)
        return self.filter.matching(text)

    @idempotent
    @long_call
    @mcp
    @agent_tool
    @noSessionLog
    def file_nodes(self, path: str, call: ToolCall | None = None) -> list[AreaNode]:
        """Find the nodes a file or a folder holds, to put in an area: the highest nodes the knowledge graph reads from it, each with its practice, path, name and kind, such as a package for its folder, each class of a code file, the epics of a story map, or the scenarios of a scenarios file. path is named from the project's root, or absolute. A file the graph has not read yet is read first. A file no practice reads a node from, such as plain notes, answers none; one that is not there is refused, naming it. Put them in an area with add_to_area, by each one's practice and path."""
        named = self.session_files.existing(path)
        self.session_graph.current(call)
        return self.filter.read_from(named)

    @long_call
    @mcp
    @agent_tool
    def add_file_to_area(self, path: str, area: str, call: ToolCall | None = None) -> AreaFileAdded:
        """Add the nodes a file or folder holds, as file_nodes finds them, to area (primary_area_of_change, areas_impacted or areas_depended_on), each once, as the Files app's file menu asks: those the area holds already stay as they are, the rest are added practice by practice and kept in session.json. Answer what was added, what the area held already and the sentence the page says; a file the knowledge graph reads nothing from adds nothing and says so, and one that is not there is refused, naming it."""
        nodes = self.file_nodes(path, call)
        held = self.filter.areas.get(area, {})
        already = [node for node in nodes if node.path in held.get(node.practice, [])]
        new = [node for node in nodes if node not in already]
        for practice in dict.fromkeys(node.practice for node in new):
            self.filter.add(area, practice, [node.path for node in new if node.practice == practice])
        return AreaFileAdded(path, area, new, already)


@hosted_only
class SessionLogTools:
    """The tools that mark and read a session's log loops, add notes to it, and hand its work on: each asks the
    session's *SessionLog* or its *Handoffs*."""

    log: SessionLog
    paths: SessionPaths
    handoffs: Handoffs | None

    @mcp
    @command(name="mark-loop")
    @agent_tool
    def mark_loop(self, call: ToolCall) -> str:
        """Mark the next loop in this session's log (slash ``/mark-loop``); returns its number.

        ``session`` is the session's session.json; ask ``sessions.current`` for it when the user names no session.
        Pass ``conversation_id``, ``transcript_path``, and ``transcript_lines`` (cumulative JSONL range for this chat)
        on the call; the ``--- N`` marker carries that chat's pointer."""
        return str(self.log.by(call.request.chat).next_loop().number)

    @idempotent
    @mcp
    @command(name="read-loop")
    @agent_tool
    def read_loop(self, number: int | None = None) -> str:
        """Read one loop from this session's log with chat transcript lines inlined.

        ``session`` is the session's session.json; ask ``sessions.current`` for it when the user names no session.
        ``number`` defaults to the latest loop with log lines. Run via MCP ``session.read_loop`` or slash ``/read-loop``."""
        return self.log.read_loop(number)

    @mcp
    @command(name="append-log")
    @agent_tool
    def append_log(self, call: ToolCall, note: str = "", loop: int | None = None, paths: list[str] | None = None) -> str:
        """Append a correction or audit note to this session's log (slash ``/append-log``).

        **Agent steps:** name the session by its session.json in ``session`` (ask ``sessions.current`` when the user
        names none); resolve ``loop`` (argument or latest loop with entries — use ``read_loop`` to inspect); capture
        conversation id, transcript JSONL path, and line range for this turn; write a short ``note`` (what changed,
        ``paths``, cross-refs to earlier ``session.log`` lines); call MCP ``session.append_log`` with those fields.

        Omit ``loop`` to target the latest loop with log lines. Pass ``conversation_id``,
        ``transcript_path``, and ``transcript_lines`` on the call so the note points at this chat.
        Do not edit ``session.log`` by hand.

        **Session artifacts:** write large or temporary outputs (MCP ``graph_return_nodes`` JSON, diagnostics dumps,
        probe results) under the session's work folder (``.sessions/{name}/``, in its ticket's worktree when it has one),
        not only under Cursor
        ``.cursor/projects/.../agent-tools``. Reference those files in ``paths`` on this call."""
        return self.log.by(call.request.chat).append_note(note, loop, paths)

    @mcp
    @skill
    @agent_tool
    def write_handoff(self, content: str = "", paths: list[str] | str | None = None, call: ToolCall | None = None) -> str:
        """Write a handoff into this session's work folder, .sessions/{session}/handoff-{timestamp}.md in its ticket's worktree when it has one, else in the main checkout (.sessions/main/ for the main session).
        The calling chat's prompt queue, when it holds cards, is saved beside it without being asked, as handoff-{timestamp}.prompt-queue.json, so a chat that opens this session takes the queue up exactly.
        Returns the absolute path of the written file.
        paths: a file, a list of files, or a folder. Pass paths. This action reads them locally. Do not pass the handoff body in content.
        content: in-process text. Leave this empty on an MCP call."""
        document = self.paths.document_named(content, paths)
        if not document.strip():
            return "Nothing written: draft the handoff to a file and pass its path in paths."
        return str(self.handoffs.write(document, call.chat_id if call is not None else ""))

    @mcp
    @skill
    @agent_tool
    def read_handoff_format(self) -> str:
        """Return HANDOFF-FORMAT.md - the structure of a handoff, where to find the corrections document, and how to
        write the approach for the next agent. Read this before drafting a handoff."""
        return HANDOFF_FORMAT_FILE.read_text(encoding="utf-8")

    @subAgent
    @mcp
    @skill
    @agent_instructions
    def handoff_session(self, next_focus: str = "") -> str:
        """Write a compact handoff for this session so the next agent can continue, then commit and push it. Tailor it to {{next_focus}} when provided. Pass the same session argument to every session tool this calls. The caller hands the sub-agent the conversation's outcome, open work, corrections and decisions in the prompt, since the sub-agent cannot read this chat. When the chat's prompt queue is switched on, the caller also passes the chat's id, so the handoff carries that queue and its robots. write_handoff saves the calling chat's queue beside the handoff by itself, and the chat that next opens this session loads it exactly while it holds a card not done."""
        """Step 1 - Read the handoff format once via read_handoff_format."""
        tools(self.read_handoff_format)
        """Step 2 - Draft the handoff markdown from what the caller passed in that format, tailored to {{next_focus}} when provided. When the chat's prompt queue is switched on, call queue.hand_off with chat set to that chat's id and paste the section it answers whole as the handoff's Prompt Queue section: it copies the queue file and gives each robot its own part, so the next chat rebuilds the whole queue in one queue.load_from_file call and restarts each robot exactly where it was left."""
        """Step 3 - Write the handoff markdown to a file and call write_handoff with paths set to that file. Do not pass the handoff body."""
        tools(self.write_handoff)
        """Step 4 - Commit and push the handoff on the current branch with repo.push_commit (message: "Handoff: {session}"). Report the handoff path and the pushed commit."""
        return "Handoff written, committed and pushed."

    @mcp
    @skill
    @agent_instructions
    def debug_session(self, choice: str = "", details: str = "") -> str:
        """Debug what went wrong in this session: capture as much context as can be found, always log it as a defect on GitHub, then fix it or leave it logged for a person or an agent to fix. The chat bar's debug button starts this with no choice; its Fix buttons start it with {{choice}} set to fix and {{details}} naming the failure. Pass the same session argument to every session tool this calls."""
        """Step 1 - Capture the context. Gather, as fully as can be found: {{details}} when given; every failure and stack trace this chat met (tool errors, tracebacks, failed commands with their output), quoted whole; the failures the CDD chat bar shows; the latest lines of this session's session.log; server-health.report; the diagnostics.json of the install folder; the session's name, branch, and git status; cdd-version.read; and the operating system. Say what could not be read rather than leaving it out."""
        """Step 1b - When {{details}} names a failure as "Failure: ... Context: ...", a page shows it and waits for its fix: report each stage with failure-fix.report, failure set to the words between "Failure: " and " Context:" exactly as written. Report state fixing now; report fixing again with root_cause once the cause is found. Hand the sub-agent of Step 6 those words and these stages too: fixed once the fix is served, reload when the page must be reloaded to get it (with a note naming the page), reinstall when CDD must be installed again (with the command in the note). When the issue is only logged or left for later, report fixed with a note saying it is logged, with the issue's link, so the page stops waiting."""
        """Step 2 - Write it as markdown with session.write_file to .sessions/<session>/debug/debug-{time}.md, the path from the project of the debug folder in this session's record folder (<session> is the session's name; a path with no .sessions folder lands at the project's root) (time as YYYYMMDDTHHMMSS), always as a themed report, so the fixes remove causes instead of patching each symptom apart: a one-line summary first; then the failures grouped into themes, each theme one root cause shared by its failures, under "## Theme N — <the cause in plain words>", holding "What happens" (how the cause shows, with the evidence and counts found), "The fix" (one change that removes the cause for every failure in the theme, never one patch per failure), and "Failures this removes" (their numbers); a single failure is a report with one theme. Then "Every failure found", a table of each failure with its number, symptom, theme, where it was recorded, and what is fixed so far; then the captured context, each part under its own heading, stack traces in fences. End it with "Suggested fix", the fix of the theme to make first and why, and "Status: raised". Tell the person its path."""
        """Step 3 - Always log the defect, whatever happens next, so it is never lost: open an issue on the CDD repository on GitHub with `gh issue create --repo <owner>/<repo>`, the repository read from `git -C ~/.cdd/runtime remote get-url origin`, its title "CDD defect: " and the summary, its body the summary, {{details}}, the steps that led to it, the first stack trace in a fence, each theme with its one fix, the suggested fix, "Status: raised", and the report's path, written so a person or an agent can fix it from the issue alone. Tell the person the issue's link. When gh cannot create it, say why and how to fix gh (gh auth login), and keep the report as the log."""
        """Step 4 - Unless {{choice}} is fix, log, later, or fix on a named branch, ask the person with AskUserQuestion, one question: what to do, with the options "Fix the bug" (a sub-agent fixes it on this branch and serves it on the dev lane; on main, it pushes to main and serves it on the stable lane; with no permission to push, it opens a pull request; it links the fix in the issue), "Fix on another branch" (the fix goes to the chat that works that branch, such as a release branch's chat, on its prompt queue; the person names the branch in Other or its notes), "Log a defect" (the issue stays open, raised, for a person or an agent to fix), and "Fix later" (the issue stays open with the status to come later). Its notes and Other take more detail: add what the person writes to the report with session.write_file and to the issue with `gh issue comment` before going on."""
        """Step 5 - Log a defect: the issue is the log, its status raised; tell the person its link and stop. Fix later: set the status to come later in the report with session.write_file and in the issue with `gh issue comment` ("Status: to come later"); tell the person its link and stop."""
        """Step 5b - Fix on another branch: find the chat that works that branch with chats.list (its worktree's branch), and put the fix on its prompt queue with queue.new_item, chat set to that chat, its text and steps in one call: the report's path, the issue's link, the suggested fix, and Step 6's steps (b) to (f) to follow in its own worktree on its own branch, ending with "Status: resolved" in the report and the issue and `gh issue close`. Comment on the issue that the fix is queued on that branch, its status still raised. When no chat works that branch, say so and treat it as Fix the bug in that branch's worktree. Tell the person where it was queued and stop."""
        """Step 6 - Fix the bug: start a background sub-agent with the Agent tool and run_in_background, so this chat stays free, and tell the person it is running. Hand it the report's path, the issue's link, and these steps: (a) Find where to work: when this project is the CDD checkout and the chat works in a ticket's worktree (any branch but main), work in that worktree on that branch; when it is the CDD checkout's main, work in the main checkout on main; else CDD is installed in another project, so work on a new branch in a worktree of the clone at the origin of `git -C ~/.cdd/runtime remote get-url origin`. (b) Fix the cause with the diagnose action's discipline: a failing spec first, then the fix, then the unit tier. (c) Check whether the person may push to the CDD repository: `gh repo view <owner>/<repo> --json viewerPermission` answers WRITE, MAINTAIN or ADMIN. (d) With permission, send it where it goes live. On a ticket's branch: commit and push to that branch with repo.push_commit, then repin the dev lane with `python scripts/install.py --ide Claude --pin-runtime` from the worktree, and run `app.open` for each app the fix changed (Files, Kanban, Story UI) so it rebuilds on the dev lane; never merge it to main unless the person asked for that in their own words. On main: commit and push to main with repo.push_commit, message the chats that use the stable lane, then repin the stable lane with the same command from the main checkout. (e) With no permission to push, or with CDD installed in another project: never push to its main; fork with `gh repo fork --remote`, push the branch, and open a pull request with `gh pr create --repo <owner>/<repo>`, its body the report's summary, what was changed, and "Fixes #<issue>". (f) Link the fix in the issue with `gh issue comment`: the commit pushed and the lane it was served on, or the pull request's link. Once pushed and served, set the status to resolved: "Status: resolved" in the report with session.write_file and in the comment, then `gh issue close`; a pull request leaves it raised until merged, and a fix that could not be finished leaves it raised with what is left. (g) When the failure came from a page, report its last stage with failure-fix.report as Step 1b says: fixed, reload or reinstall, with the root cause. (h) Report the cause, the change, where it went, and the status."""
        """Step 7 - When the sub-agent reports, pass its result on to the person: the cause, the change, where it went, the status (raised, resolved, or to come later), and the issue's link."""
        return "Debug report written and logged as an issue; fix under way or left logged."


@hosted_only
class SessionDecisionTools:
    """The tools that list and write a session's Context Decision Records, which its *DecisionRecords* keep."""

    decision_records: DecisionRecords
    paths: SessionPaths

    @mcp
    @skill
    @agent_tool
    def read_cdr_format(self) -> str:
        """Return CDR-FORMAT.md - when to offer a CDR, template, numbering, and optional sections.
        Read this before offering or writing a CDR."""
        return FORMAT_FILE.read_text(encoding="utf-8")

    @idempotent
    @mcp
    @skill
    @agent_tool
    def list_cdrs(self) -> str:
        """List CDR files under this session's workpath .context/cdr/.
        Returns newline-separated paths sorted by filename; empty string if missing or empty."""
        return "\n".join(str(path) for path in self.decision_records.paths)

    @mcp
    @skill
    @agent_tool
    def write_cdr(
        self,
        *,
        slug: str,
        content: str = "",
        paths: list[str] | str | None = None,
    ) -> str:
        """Write one Context Decision Record to this session's workpath .context/cdr/{NNNN}-{slug}.md.
        NNNN is the next sequential number under .context/cdr/. Creates the directory lazily.
        paths: a file, a list of files, or a folder. Pass paths. This action reads them locally. Do not pass the record body in content.
        content: in-process text. Leave this empty on an MCP call.
        slug: kebab-case short name (e.g. 'event-sourced-orders').
        Returns the resolved path. Call immediately when a qualifying decision crystallises - do not batch."""
        return str(self.decision_records.write(slug, self.paths.document_named(content, paths)))

    @mcp
    @skill
    @agent_instructions
    def record_decisions_session(self) -> str:
        """Offer and write Context Decision Records (CDRs) for this session sparingly as decisions crystallise during the wrapped action - never batch; never invent decisions. Pass the same session argument to session.list_cdrs and session.write_cdr."""
        """Step 1 - Read the format once via read_cdr_format. Internalise the three-criteria gate and the minimal template."""
        tools(self.read_cdr_format)
        """Step 2 - Optionally call list_cdrs so you do not re-record an already-captured decision. Records live under the session workpath's .context/cdr/."""
        tools(self.list_cdrs)
        """Step 3 - During the session (grill, sketch, or generate), watch for decisions that meet ALL three: hard to reverse, surprising without context, and a real trade-off. If any criterion is missing, skip the CDR."""
        """Step 4 - When a qualifying decision crystallises, offer a CDR briefly (title + one-line gist). If the user accepts, write the record to a file and call write_cdr immediately with a kebab slug and paths set to that file. Do not pass the record body. Do not batch; do not wait until the end."""
        """Step 5 - Keep CDRs short. Prefer a single paragraph. Add Status / Considered Options / Consequences only when they add genuine value."""
        return "CDR session active."


@identity("session_file")
@language_adapter(language="typescript")
@agent_toolset
class Session(SessionFileTools, SessionExplorer, SessionGuidanceTools, SessionTestTierTools, SessionFilterTools, SessionLogTools, SessionDecisionTools):
    """One named piece of work in a project. Its record, the session.json the board reads, is kept on main in
    ``.sessions/{name}/`` (``record_folder``); everything else it writes goes to its work folder, the same folder in the
    worktree it works in when that is not the main clone (``work_folder``). It holds where it works, the practices it
    uses, and its title; its log, files, handoffs, decision records, and chat injections are objects of their own, made
    with it. It holds the *Sessions* that loaded it and their repository, which keep one Session for each session
    folder, so every call made in the session, from any chat, works on this one object: its graph and its one instance
    of each practice. Every tool on it acts on the session whose ``session.json`` its ``session`` argument names; a
    line a call logs points at that call's chat, which the call holds, never the session.

    A session is made for its record folder, named by it, and is whole from then on; ``placed()`` derives where it works
    now, in one order: its checkout, then its work folder, then its workpath."""

    def __init__(self, sessions: Sessions, record_folder: Path) -> None:
        # The sessions of the checkout that loaded this one, and their repository, which holds this session's ``.sessions``.
        self._sessions = sessions
        self.repo: Repo = sessions.repo
        # The root of the checkout it was last placed in, whose ``.context/config.json`` names the folder each practice
        # writes in and the formats each fidelity is chosen in by default, read again when the session moves to another.
        self._checkout_root: Path = sessions.root
        self.context_config = ContextConfig(self._checkout_root, sessions.answers)
        self._workpath: Path | None = None
        self._record_folder = record_folder
        self._work_folder: Path | None = None
        self._make_parts()
        self.record.kept_in(record_folder)
        self.work_folder = record_folder

    def _make_parts(self) -> None:
        """The parts the session holds, each made once with it: what it reads and writes is theirs to keep."""
        self.paths = SessionPaths(self)
        self.record = SessionRecord(self)
        self.checkout = SessionCheckout(self)
        self.folder = SessionFolder(self)
        self.hierarchy = SessionHierarchy(self)
        self.guidance = GuidanceSelection(self)
        self.rules_chosen = SessionRulesChosen(self)
        self.test_tiers = TestTiers(self)
        self.filter = SessionFilter(self)
        self.decision_records = DecisionRecords(self.work_root / CONTEXT_FOLDER / _DECISION_RECORDS_FOLDER)
        self.handoffs: Handoffs | None = None
        self.log = SessionLog(self)
        self.session_files = SessionFiles(self)
        self.chat_injections = ChatInjections(self)
        # The session's after-edit worker, which runs every after-edit check one after the other.
        self.after_edit_checks = AfterEditChecks(self)
        # The practices and graph this session keeps between calls, made when first asked for.
        self.session_practices = SessionPractices(self)
        self.session_graph = SessionGraph(self, self.session_practices)

    @classmethod
    @tool_subject
    def from_file(cls, session: str, *, call: ToolCall) -> Session:
        """The session whose session.json is session, a path from the call's project or an absolute one, read without
        opening it, from the sessions this process holds for that project. A board command names its ticket's session
        this way, because it runs in whichever chat it is sent to, and that chat's open session can be another. A tool
        is handed the call it answers."""
        return call.session_named(session)

    @property
    @data_field
    def name(self) -> str:
        """Named work session (not the toolset slug): the name of its record folder."""
        return self._record_folder.name

    @property
    def is_main(self) -> bool:
        """Whether this is main, the default session, which works on the whole repository and never closes."""
        return self.name == MAIN_SESSION_NAME

    def refuse_if_main(self, action: str) -> None:
        """Refuse action, such as a close, with ``MainStaysOpenError`` when this is main, which stays open."""
        if self.is_main:
            raise MainStaysOpenError(action)

    def placed(self) -> Session:
        """This session working where it derives now, never saved on a switch: in its checkout (its own worktree, else
        the checkout whose sessions hold it), writing its work in its work folder (its worktree's ``.sessions``, else its
        record folder), at its workpath (a folder a person chose in that checkout, else the checkout). The work folder is
        set before the workpath, so a graph made again for a new workpath is kept in the new work folder."""
        worktree = self.checkout.own_worktree
        root = worktree.root if worktree is not None else self._sessions.root
        if root != self._checkout_root:
            self._checkout_root = root
            self.context_config = ContextConfig(root, self._sessions.answers)
        self.work_folder = self._work_folder_in(root, is_its_own=worktree is not None)
        workpath = self._chosen_workpath(root)
        if self.workpath is None or self.work_root != workpath:
            self.workpath = workpath
        return self

    def _work_folder_in(self, checkout: Path, is_its_own: bool) -> Path:
        """Where the session working in checkout writes its work: ``<checkout>/.sessions/{name}/`` when checkout is a
        worktree, its ticket's own (is_its_own) or one a server serves, such as a scratch worktree whose main session
        reads that worktree's files; else its record folder in the main clone. A closed session works beside its
        record, where its work was brought when it closed, unless the worktree it kept is still its own. Kept in the
        main clone, the graph and progress cache of a session working in another checkout were written over the main
        checkout's own (card 9bdc641bb67d)."""
        main_clone = self.repo.main_clone.root
        # Resolved only when they differ as written: a resolve asks the file system, and a board places every session.
        in_main_clone = checkout == main_clone or checkout.resolve() == main_clone.resolve()
        is_open = self.record_folder.parent == self._sessions.folder
        if in_main_clone or not (is_open or is_its_own):
            return self.record_folder
        return checkout / SESSIONS_FOLDER / self.name

    def _chosen_workpath(self, checkout: Path) -> Path:
        """A workpath a person chose by hand in its session.json, in checkout, while that folder is there; else checkout.
        A chosen workpath that lies in another checkout of the repository, or in another copy of it that keeps this
        session's record too, names the same folder in this one; one no folder can be is not chosen."""
        stored = str(self.record.fields.workpath or "").strip()
        try:
            chosen = self._in_this_copy(checkout, self._sessions.worktrees.in_checkout(checkout, checkout / stored)) if stored else None
            is_folder = chosen is not None and chosen.is_dir()
        except (OSError, ValueError):  # a saved workpath no folder can be, such as one with a null character
            return checkout
        # WHY: older switches saved the checkout itself, or a worktree since removed, as the workpath; neither was chosen.
        if is_folder and chosen not in (self._sessions.root, self.repo.main_clone.root, checkout):
            return chosen
        return checkout

    def _in_this_copy(self, checkout: Path, chosen: Path) -> Path:
        """chosen, when it lies outside checkout in another copy of the repository, at the same place from checkout's
        top; else chosen as it is. Another copy is a checkout (a folder holding ``.git``) whose sessions keep this
        session's record too, as a clone's do once ``.sessions`` is copied into it; an older save wrote the first
        copy's folders absolute, and a clone works in its own (ryder-02). A folder outside every copy, such as a work
        folder a person chose outside the repository, stays as it is."""
        if chosen.is_relative_to(checkout):
            return chosen
        top = next((folder for folder in (chosen, *chosen.parents) if (folder / ".git").exists()), None)
        if top is None or not (top / SESSIONS_FOLDER / self.name).is_dir():
            return chosen
        return checkout / chosen.relative_to(top)

    @property
    def sessions(self) -> Sessions:
        """The sessions of this session's checkout, which loaded it."""
        return self._sessions

    @property
    def workpath(self) -> Path | None:
        """The folder the session works in; none for the whole repository."""
        return self._workpath

    @workpath.setter
    def workpath(self, folder: Path | None) -> None:
        """Work in folder from now on. The practices and graph this session keeps were made on its old root, so they
        are made again on the new one when next asked for."""
        self._workpath = folder
        self.decision_records = DecisionRecords(self.work_root / CONTEXT_FOLDER / _DECISION_RECORDS_FOLDER)
        self._forget_practices()

    @property
    def record_folder(self) -> Path:
        """The folder of the session's record on main, ``<main clone>/.sessions/{name}/`` (``_complete``, ``_archive``
        or ``_backlog`` once it moves there): its session.json, from which the board lists its ticket and tracks where it
        stands, and its idea file. Every checkout of the repository reads the same record. None for a session not yet
        kept in one."""
        return self._record_folder

    @record_folder.setter
    def record_folder(self, folder: Path) -> None:
        """Keep the session's record in folder from now on, the folder it moved to, such as ``.sessions/_complete``."""
        self._record_folder = folder
        self.record.kept_in(folder)

    @property
    def work_folder(self) -> Path | None:
        """The folder everything else the session writes goes to: its log, hook logs, handoffs, validation reports,
        graph, progress cache, violation history, comments, and chat injections. For a session working in a worktree,
        its ticket's own or one a server serves, it is ``<worktree>/.sessions/{name}/``, so the work stays with that
        checkout; in the main clone it is the record folder. None for a session not yet kept in one."""
        return self._work_folder

    @work_folder.setter
    def work_folder(self, folder: Path | None) -> None:
        """Write the session's work in folder from now on. Its handoffs and graph were kept in the old one, so they are
        made again in the new one."""
        if folder == self._work_folder:
            return
        self._work_folder = folder
        self.handoffs = Handoffs(folder) if folder is not None else None
        self._forget_practices()

    def _forget_practices(self) -> None:
        """The practices and graph were made on the session's old root or work folder, so both are made again when next
        asked for."""
        self.session_practices.forget()
        self.session_graph.forget()

    @property
    def is_closed(self) -> bool:
        return self.record_folder is not None and self.record_folder.parent.name == COMPLETE_FOLDER

    @property
    def session_file(self) -> Path:
        """The ``session.json`` in this session's record folder, which holds its title, workpath, practices and
        filter."""
        return self.record_folder / SESSION_FILE

    @property
    @data_field(key="session_file")
    def session_file_from_project(self) -> str:
        """Its session.json as a path from the project: the name every board command gives this session."""
        return self.paths.from_project(self.session_file)

    @property
    def work_root(self) -> Path:
        """The folder the session works in: its workpath, or the whole repository when it chose none. Actions write
        their sketches, grill answers, and partitions under it, each practice's folder is kept relative to it, and the
        file manager reads under it."""
        return self.paths.resolved(Path(self.workpath or self.checkout.root))

    @property
    def graph(self) -> Graph:
        """The knowledge graph this session works with, opened on its root, holding the session's one instance of each
        practice, made once on its root, so every call in the session works on the same graph and the same practices
        and none rebuilds them; an action that writes files refreshes the graph with exactly those files. It reads back
        the graph saved on its root, so a session opened again, such as a ticket just activated, shows what was loaded
        in it before. A session whose root has moved gets a new graph, with new practices, on the new root. It holds
        every practice the session has, switched on or off, so turning one on or off changes only what a view of it
        keeps (``SessionGraph.viewed``) and never makes it again."""
        return self.session_graph.graph

    @property
    def format_settings(self) -> FormatSettings:
        """Which format group each fidelity of its practices is read from and which formats each group is written in,
        from its project's ``.context/config.json`` (CDR 0006), made once for each configuration it reads. Kept apart
        from its graph's, since a practice asks it for the formats it switches on while the graph is being made."""
        config = self.context_config
        held = getattr(self, "_format_settings", None)
        if held is None or held[0] is not config:
            held = self._format_settings = (config, FormatSettings(config, config.root))
        return held[1]

    @property
    @data_field
    def title(self) -> str:
        """The title a person gave the session's ticket; empty when it has none."""
        return self.record.fields.title

    @property
    @data_field
    def repo_name(self) -> str:
        """The repository the session works in, by the name of its main clone's folder, as a page heads it: a ticket's own
        worktree is a folder of the same repository."""
        return self.repo.main_clone.root.name

    @property
    @data_field
    def branch(self) -> str:
        """The branch the session works on: its checkout's branch, as its session.json records it, else named as the
        session, else the one branch holding its name."""
        return self.checkout.branch.name

    @property
    @data_field
    def is_repository(self) -> bool:
        """Whether the session works in a git repository, whose branch says which files the session changed; in a plain
        folder there is no branch, so no file is ever changed and a page lists the session's own files instead."""
        return self.repo.is_clone

    @property
    @data_field
    def root(self) -> str:
        """The whole path of the folder the session works in, as a page heads it."""
        return str(self.work_root)

    @property
    @data_field
    def scope(self) -> str:
        """feature, story, or slice; empty when no one said."""
        return self.record.fields.scope

    @property
    @data_field
    def parent(self) -> str:
        """The name of the session this one was split from; empty when it was not split from one."""
        return self.hierarchy.parent

    @property
    def tags(self) -> list[str]:
        """The words a person tagged this session with, in the order they were added."""
        return list(self.record.fields.tags)

    def add_tag(self, word: str) -> None:
        """Tag this session with word, once however often it is added."""
        if word in self.tags:
            return

        def tagged(fields: SessionFields) -> None:
            # Added to the tags the file holds inside the change, so a tag another chat adds at the same moment stays.
            if word not in fields.tags:
                fields.tags = [*fields.tags, word]

        self.record.update(tagged, f"tags {word}")

    @property
    def idea_file(self) -> IdeaFile:
        """``<name>.md`` in this session's record folder: what its work is about, the backlog item's file when it was
        started from one. The board shows its text on the ticket's card, so it stays with the record on main."""
        return IdeaFile(self.record_folder / f"{self.name}.md")

    @property
    def text(self) -> str:
        """The text of its idea file; empty while it has none."""
        return self.idea_file.text

    @property
    def story_paths(self) -> list[str]:
        """The paths of the stories its idea file links: this session's increment, which generate and validate work
        on, found on the knowledge graph at those paths."""
        return self.idea_file.story_paths

    def keep_text(self, text: str) -> None:
        """Write text under its idea file's heading, making the file, headed with its title, when it has none."""
        idea = self.idea_file
        idea.write(idea.heading or self.title or self.name, text)
        self.record.saved("text")

    @property
    def overlays(self) -> list[str]:
        """The patterns this session overlays on its graph, by name, as its session.json keeps them; none until a
        person chooses some."""
        return list(self.record.fields.overlays)

    def pattern_overlays(self, overlays: list[str] | None = None) -> PatternOverlays:
        """The overlays named, this session's own when none are, chosen among the patterns its checkout's project works
        with: those CDD ships and those the project keeps in its own guidelines folder, less each it disables."""
        return PatternOverlays.from_project(self.context_config.root, self.overlays if overlays is None else overlays)

    def choose_overlays(self, overlays: list[str]) -> None:
        """Overlay the patterns named on this session's graph from now on, in place of those chosen before: kept in its
        session.json, and applied to its graph at once when it has one. A name that is no registered pattern is refused
        with NotAPatternError, and nothing changes."""
        self._refuse_unknown_patterns(overlays)
        self.record.update(lambda fields: setattr(fields, "overlays", list(overlays)), f"overlays {', '.join(overlays)}")
        self.session_graph.overlay(overlays)

    def overlay_for_call(self, overlays: list[str]) -> None:
        """Overlay the patterns named on this session's graph for one call that only reads, such as validate, and leave
        them out of session.json: every change there is committed on main and pushed, and a check must change nothing
        in the project it checks. The graph keeps them laid while it lives, as it keeps every overlay laid on it. A name
        that is no registered pattern is refused with NotAPatternError, and nothing changes."""
        self._refuse_unknown_patterns(overlays)
        self.session_graph.lay(overlays)

    def _refuse_unknown_patterns(self, overlays: list[str]) -> None:
        patterns = self.pattern_overlays([]).names
        unknown = [name for name in overlays if name not in patterns]
        if unknown:
            raise NotAPatternError(unknown, patterns)

    def log_tool(self, call: ToolCall, tool: str) -> None:
        """Log that call ran tool, with the paths it named, pointing at the call's chat (*CallSession*)."""
        self.log.by(call.request.chat).tool(tool, call.named_paths)

    def log_failure(self, call: ToolCall, failure: BaseException) -> None:
        """Log that call failed with failure, its trace in session.err (*CallSession*)."""
        self.log.by(call.request.chat).failure(failure, tool=call.request.tool)

    def log_hook_dispatch(self, text: str) -> None:
        """Stamp text in the hook dispatch log of the session's work folder (*HookSession*)."""
        self.folder.hook_log("dispatch.debug").stamped(text)

    @property
    def answer(self) -> int | None:
        """The answer this session's sessions are giving, which what it reads from its files is held for; none when
        they serve no answer, and it reads them on every ask."""
        return self._sessions.answers.current

    @property
    @data_field(key="workpath")
    def workpath_from_checkout(self) -> str:
        """The folder the session works in, as its session.json saves it and the board shows it: from its checkout's
        top, so a ticket working in its own worktree shows the folder it chose there, and it can never name a folder in
        another checkout of the repository; empty for the whole checkout, and absolute when it lies outside it."""
        root = self.work_root
        checkout = self.paths.resolved(self.checkout.root)
        if not root.is_relative_to(checkout):
            return root.as_posix()
        relative = root.relative_to(checkout).as_posix()
        return "" if relative == "." else relative

    @property
    def accepted_violations(self) -> AcceptedViolations:
        """The violations a person accepted as they are, kept for the whole project in
        ``.context/violations-accepted.json`` under the folder the session works in, where its decision records are, so
        the file is committed with the work and every session on that folder leaves the same violations out. Made from
        wherever the session works now, since its workpath can change."""
        root = self.work_root
        return AcceptedViolations(root / CONTEXT_FOLDER / ACCEPTED_VIOLATIONS_FILE, [root, self.paths.resolved(self.checkout.root)])

    @property
    def reports_folder(self) -> Path:
        """Where Validate saves its reports in this session, each with the graph it checked beside it."""
        return self.work_folder / VALIDATION_REPORTS_FOLDER

    def practice(self, name: str) -> PracticeSessionOutput:
        """The practice called name in this session, on or off for it: the session's one instance of it, so a practice
        turned off can be turned on again. It is opened in the session's graph first, which holds every practice; a
        name the session has no practice of is refused before the graph is opened, since no graph holds it."""
        if name not in self.session_practices.every:
            raise UnknownPracticeError(name)
        found = self.practices.get(name)
        if found is None:
            raise UnknownPracticeError(name)
        return found

    @property
    def practices(self) -> dict[str, PracticeSessionOutput]:
        """The practices the session works on, by practice key, each the session's one instance of it: every one its
        graph holds, switched on or off, since switching a practice off changes only what the board and chat show.
        Opening the graph here gives each practice the graph to work in."""
        outputs = self.session_practices.every
        return {key: outputs[key] for key in self.graph.practices.held}

    @property
    @data_field(key="practices")
    def own_practices(self) -> dict[str, PracticeSessionOutput]:
        """The same practices, without opening the graph, for reading what each one declares, its folder and fidelities:
        a board listing every session would otherwise read every session's saved graph. A practice that runs is reached
        through ``practices``, so it works in the graph."""
        return dict(self.session_practices.every)

    @property
    @data_field(key="handoff")
    def latest_handoff(self) -> str:
        """The newest handoff file, as a path from the project; empty before one is written."""
        latest = self.handoffs.latest
        return self.paths.from_project(latest.path) if latest is not None else ""

    @mcp
    @command(name="close-session")
    @agent_tool
    def close(self, call: ToolCall) -> None:
        """Close this work session: when it is the open session of the calling chat, main becomes the open one.

        ``session`` is the session's session.json; ask ``sessions.current`` for it when the user names no session.
        Main, the default session, stays open, so closing it is refused with MainStaysOpenError."""
        self.refuse_if_main("close")
        self.sessions.opened.close(self, call.chat_id)

    @mcp
    @agent_tool
    @noSessionLog
    def choose_workpath(self, path: str = "") -> Session:
        """Make path, a folder in the repository, this session's workpath: the folder its practices write under and its graph loads from. An empty path is the whole repository."""
        checkout = self.checkout.root
        self.workpath = self._sessions.worktrees.in_checkout(checkout, checkout / path)
        self.record.save()
        return self

    @idempotent
    @mcp
    @agent_tool
    @noSessionLog
    def show(self) -> Session:
        """This session as it stands, changing nothing: its title, workpath, and each practice with whether it is on and its colour."""
        return self

    @property
    def file_comments(self) -> FileComments:
        """The comments a person wrote on this session's files, kept in its folder."""
        from space.session.files.file_comments import FileComments

        return FileComments(self)
