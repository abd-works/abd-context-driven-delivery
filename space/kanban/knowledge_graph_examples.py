"""The named examples of the knowledge graph scenarios of Open Any UI, one fixture per example.

**Seed** examples are state the repository owns: each ticket's session folder, whose `session.json` holds its primary
area of change (the epic of the one story map it works on) and turns off the practices it does not work on, the folder
the project's `.context/config.json` names for each practice, and the one story map in the Stories folder holding every
ticket's epic. The repository is the storage boundary, so `SessionsProject` writes them where the session and the board
read them.

**Interaction** examples are what the Graph app shows: the epics of its Stories tree, which a session's graph narrows to
the session's areas.

Scenarios: story_tests/interact-with-generated-content-using-guidance-panel/open-uis-and-keep-cdd-running/open-any-ui/.
"""

from __future__ import annotations

from dataclasses import dataclass

from harness.graph.explorer import ExplorerEntry
from harness.graph.graph import Graph
from harness.installation.context_config import ContextConfig
from space.kanban.session_board_examples import SessionSeed, SessionsProject

STORIES, DDD, UX, CLEAN_ENGINEERING, BDD = "stories", "ddd", "ux", "clean_engineering", "bdd"
EVERY_PRACTICE = (STORIES, DDD, UX, CLEAN_ENGINEERING, BDD)
STORY_MAP = "story-map.md"

# The folder the project's .context/config.json names for each practice: every session of the project writes there.
PRACTICE_FOLDERS = {
    STORIES: "harness/.context/stories",
    UX: "harness/.context/ux",
    CLEAN_ENGINEERING: "harness/.context",
    DDD: "billing/.context",
}

# The project's one story map, holding the epic each ticket works on.
ONE_STORY_MAP = (
    "# Move Work Forward From Chat Bar\n\n## Integrate Practice Content Editor Apps In Chat Bar\n\n"
    "- Open Story UI Side Panel From Chat Bar\n- Open Kanban Side Panel From Chat Bar\n\n"
    "# Report Billing\n\n## Monthly Billing\n\n- Report Billing By Month\n"
)


@dataclass(frozen=True)
class TicketScope:
    """Seed: a ticket's session as the tickets table has it: the practices it works on, every other one turned off for
    it, and its primary area of change, the epic of the story map it works on."""

    name: str
    title: str
    practices: tuple[str, ...]
    epic: str
    epic_path: str

    @property
    def primary_area_of_change(self) -> dict[str, list[str]]:
        return {STORIES: [self.epic_path]}

    @property
    def seed(self) -> SessionSeed:
        turned_off = {practice: {"enabled": False} for practice in EVERY_PRACTICE if practice not in self.practices}
        fields = {"filter": {"primary_area_of_change": self.primary_area_of_change}, "practices": turned_off}
        return SessionSeed(self.name, self.title, fields=fields)

    def seed_into(self, project: SessionsProject) -> None:
        """Seed: its session folder, the project's practice folders in its .context/config.json, and the one story map."""
        project.seed_session(self.seed)
        ContextConfig(project.root).update(practice_folders=PRACTICE_FOLDERS)
        project.seed_folders(*PRACTICE_FOLDERS.values())
        project.seed_file(f"{PRACTICE_FOLDERS[STORIES]}/{STORY_MAP}", ONE_STORY_MAP)


# The tickets table: checkout-flow works on Stories, UX and Clean Engineering, billing-report on Stories and DDD.
CHECKOUT_FLOW = TicketScope(
    "checkout-flow",
    "Checkout Flow",
    (STORIES, UX, CLEAN_ENGINEERING),
    "Move Work Forward From Chat Bar",
    "move-work-forward-from-chat-bar",
)
BILLING_REPORT = TicketScope(
    "billing-report",
    "Billing Report",
    (STORIES, DDD),
    "Report Billing",
    "report-billing",
)


def epics_shown(graph: Graph) -> list[str]:
    """Interaction: the label of each epic the Graph app's Stories tree shows, opening each entry it shows closed
    (``explorer_branch``) as the person opens it, in the order the tree shows them."""
    shown: list[str] = []
    entries = [tree for tree in graph.explorer_trees({"practices": [STORIES]})]
    while entries:
        entry = entries.pop(0)
        if entry.node.type == "Epic":
            shown.append(entry.label)
            continue
        children = entry.children if entry.children or not entry.children_left_out else _opened(graph, entry)
        entries[:0] = children
    return shown


def _opened(graph: Graph, entry: ExplorerEntry) -> list[ExplorerEntry]:
    opened = graph.explorer_branch(entry.node.node_id)
    return [] if opened is None else opened.children
