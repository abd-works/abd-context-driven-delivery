"""CddWrittenFiles - the files CDD writes into a project's session folders and .context as it works, which are never a
person's work: one list, so a new repository's .gitignore, what a session's save leaves out and what closing a ticket
warns it loses agree in every repository, whatever its own .gitignore holds."""

from __future__ import annotations

from fnmatch import fnmatchcase
from pathlib import PurePosixPath

from harness.graph.change_log import CHANGE_LOG_FILE_NAME
from harness.graph.drawings_last_drawn import LAST_DRAWN_FOLDER
from harness.graph.drawn_places import DRAWN_PLACES_FOLDER
from harness.graph.kept_findings import FINDINGS_FILE_NAME
from harness.graph.render_stamps_file import RENDER_STAMPS_FILE_NAME
from harness.graph.saved_graph import GRAPH_FILE_NAME
from harness.installation.context_config import CONTEXT_FOLDER
from harness.installation.json_file import LEFT_BESIDE
from space.work_state import E2E_RESULTS_FOLDER, SESSIONS_FOLDER

# The nodes an after-edit check read, written again after every edit (space/session/validation/changed_artifact.py).
EDITED_GRAPH_FILE = "edited-graph.json"
# The folder of a session's .context each validation report's checked graph is saved in (validation_report.py).
CHECKED_GRAPHS_FOLDER = "checked-graphs"
# The folder of a session's validation reports; the graph each report read is saved beside it as a .json.
VALIDATION_REPORTS_FOLDER = "validation-reports"
# The board's answers about each fidelity that are slow to work out (space/kanban/progress_cache.py).
PROGRESS_CACHE_FILE = "progress-cache.json"
# The rules injected into each chat's turns (space/session/chat_injections.py).
CHAT_INJECTIONS_FOLDER = "chat-injections"
# The hook daemon's logs of a session (space/session/session_folder.py).
HOOK_LOGS_FOLDER = "logs"
# The errors a session's log could not write (space/session/session_log.py).
SESSION_ERROR_FILE = "session.err"
# The rules a hook last gave any chat of a session (space/session/chat_injections.py).
LAST_INJECTED_RULES_FILE = "last-chat-injected-rules.md"
# The rules a hook gave the agent since the last log line, beside the log: the hook server notes them and the cdd server
# writes the next line, so they wait in the session's work folder rather than in either process (session_log.py).
INJECTED_RULES_FILE = "injected-rules.txt"
# The name a record folder takes for the moment between leaving the sessions and being deleted
# (space/session/session_folder.py): what a removal could not delete stays set aside, and is no session's record.
BEING_REMOVED_PREFIX = "_removing-"
# A session's violation history: each validate's run and hits, written again by every validate and read back only by the
# next one on the same machine (space/session/validation/violation_history.py). Committed, main's reached 111 MB, which
# GitHub refused (card 2661a62a720f).
VIOLATION_HISTORY_FILE = "violation-history.jsonl"


class CddWrittenFiles:
    """*CddWrittenFiles* are the files CDD writes as it saves, validates, checks an edit and logs: saved graphs, what the whole checks found, the lock
    and staged text left beside any JSON file while it is written, the change log, what it keeps of each drawing, caches
    and logs. A machine works each
    out again or writes it again, such as where it last drew a drawing's cards, so none is kept in a commit and none is work closing a ticket loses."""

    # The names of the files CDD writes anywhere in the session folders.
    _FILES = (*LEFT_BESIDE, GRAPH_FILE_NAME, FINDINGS_FILE_NAME, EDITED_GRAPH_FILE, CHANGE_LOG_FILE_NAME, RENDER_STAMPS_FILE_NAME, PROGRESS_CACHE_FILE, SESSION_ERROR_FILE,
              LAST_INJECTED_RULES_FILE, INJECTED_RULES_FILE, VIOLATION_HISTORY_FILE)
    # The names of the folders in the session folders CDD writes every file of.
    _FOLDERS = (CHECKED_GRAPHS_FOLDER, DRAWN_PLACES_FOLDER, LAST_DRAWN_FOLDER, CHAT_INJECTIONS_FOLDER, HOOK_LOGS_FOLDER, E2E_RESULTS_FOLDER, f"{BEING_REMOVED_PREFIX}*")
    # The folders in the session folders, each with the names of the files in it CDD writes.
    _IN_FOLDERS = ((VALIDATION_REPORTS_FOLDER, "*.json"),)
    # The names of the files CDD writes into any .context: the project's saved graph and what its writes leave beside it.
    _IN_CONTEXT = (GRAPH_FILE_NAME, *(f"{GRAPH_FILE_NAME}{pattern}" for pattern in LEFT_BESIDE))

    @property
    def in_sessions(self) -> list[str]:
        """The .gitignore patterns, from the folder of the session folders, of every file CDD writes there."""
        files = [f"**/{name}" for name in self._FILES]
        folders = [f"**/{folder}/" for folder in self._FOLDERS]
        in_folders = [f"**/{folder}/{name}" for folder, name in self._IN_FOLDERS]
        return [*files, *folders, *in_folders]

    @property
    def in_project(self) -> list[str]:
        """The .gitignore patterns, from the project's top, of every file CDD writes into any .context and into the
        session folders."""
        in_context = [f"**/{CONTEXT_FOLDER}/{name}" for name in self._IN_CONTEXT]
        return [*in_context, *(f"{SESSIONS_FOLDER}/{pattern}" for pattern in self.in_sessions)]

    def holds(self, path: str) -> bool:
        """Whether path, from the project's top with / between its folders, is a file CDD writes."""
        *folders, name = PurePosixPath(path.replace("\\", "/")).parts or ("",)
        if folders and folders[-1] == CONTEXT_FOLDER and self._matches(name, self._IN_CONTEXT):
            return True
        if not folders or folders[0] != SESSIONS_FOLDER:
            return False
        return self._in_session_folders(folders[1:], name)

    def _in_session_folders(self, folders: list[str], name: str) -> bool:
        if self._matches(name, self._FILES) or any(self._matches(folder, self._FOLDERS) for folder in folders):
            return True
        return bool(folders) and any(folders[-1] == folder and fnmatchcase(name, pattern) for folder, pattern in self._IN_FOLDERS)

    def _matches(self, name: str, patterns: tuple[str, ...]) -> bool:
        return any(fnmatchcase(name, pattern) for pattern in patterns)


# The files CDD writes, one list for every module that asks.
CDD_WRITTEN = CddWrittenFiles()
