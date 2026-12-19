"""The panes of the guidance page: which CDD UIs a repository's page shows under the guidance panel."""
from __future__ import annotations

from pathlib import Path

from harness.agent_tools import agent_tool, agent_toolset
from harness.agent_tools.agent_tools import noSessionLog, tool_subject
from harness.installation.data_class import data_field, identity, language_adapter
from harness.installation.json_file import JsonFile
from harness.mcp.cdd_home import CddHome
from harness.mcp.mcp_annotations import idempotent, mcp
from harness.windows.windows import OPEN_WINDOWS
from space.repo.repo import Repo

# The file under ``~/.cdd`` that keeps each repository's layout, by the folder of its main clone.
PANE_LAYOUTS_FILE = "pane-layouts.json"
_PANES_ON = "panes_on"
_PARENT = "parent"
_WIDTHS = "widths"
# The one pane that takes several formats at once: while another is the parent, a format pressed is chosen alone.
FILE_EXPLORER = "file-explorer"
# Every pane of the page in its order from left to right: its kind, which names its UI's folder in the master app
# (panel/apps/guidance_panel), its title, and whether the master app has that UI yet.
_PANES = (
    ("kanban", "CDD Kanban", False),
    ("story-ui", "Story UI", True),
    ("knowledge-graph", "Knowledge Graph", True),
    (FILE_EXPLORER, "File Explorer", True),
    ("content-viewer", "Content Viewer", True),
    ("node-editor", "Node Editor", True),
    ("story-explorer", "Story Explorer", False),
)


class PaneNotFoundError(LookupError):
    """Raised when a call names a pane the page has none of; it names the panes there are."""

    def __init__(self, kind: str) -> None:
        super().__init__(f"no pane is called {kind!r}; the panes are {', '.join(known for known, _, _ in _PANES)}")
        self.kind = kind


class PaneNotInAppError(ValueError):
    """Raised when a person turns on a pane whose UI is not in the master app yet, which has nothing to show."""

    def __init__(self, pane: Pane) -> None:
        super().__init__(f"the {pane.title} pane cannot be turned on: its UI is not in the guidance page's app yet")
        self.kind = pane.kind


@language_adapter(language="typescript")
@agent_toolset
class PaneLayout:
    """The panes of one repository's guidance page, in their order from left to right. Which are on is kept for the
    repository under ``~/.cdd``, beside which session each chat has open and never in the checkout, so the page opens as
    the person left it whichever session's checkout it shows."""

    def __init__(self, repository: Path, file: JsonFile) -> None:
        self._repository = repository
        self._file = file
        self.panes_in_order = [Pane(self, kind, title, is_in_app) for kind, title, is_in_app in _PANES]

    @classmethod
    @tool_subject
    def load(cls, *, project: Path | str) -> PaneLayout:
        """The layout of the repository project is a checkout of; every worktree of it shows the one layout."""
        return cls(Repo.of_project(project).main_clone.root, JsonFile(CddHome().folder / PANE_LAYOUTS_FILE))

    @property
    @data_field
    def panes(self) -> list[Pane]:
        return list(self.panes_in_order)

    def pane(self, kind: str) -> Pane:
        """The pane of kind, such as knowledge-graph; refused, naming the panes there are, when there is none."""
        found = next((pane for pane in self.panes_in_order if pane.kind == kind), None)
        if found is None:
            raise PaneNotFoundError(kind)
        return found

    def is_on(self, pane: Pane) -> bool:
        """Whether pane is on: as the layout keeps it, and before anyone turned a pane on or off, every pane whose UI
        the master app has."""
        kinds = self._kept().get(_PANES_ON)
        return pane.is_in_app and (kinds is None or pane.kind in kinds)

    def keep(self, pane: Pane, is_on: bool) -> None:
        """Keep pane on or off beside the others as the file then holds them, so two presses at once both count."""
        with self._file.held():
            kinds = [each.kind for each in self.panes_in_order if (is_on if each is pane else self.is_on(each))]
            self._write(_PANES_ON, kinds)

    @property
    @data_field
    def parent(self) -> str:
        """The kind of the pane the others follow, empty when none: a pane turned off is no parent until it is on again."""
        kind = self._kept().get(_PARENT, "")
        return kind if kind and self.is_on(self.pane(kind)) else ""

    def lead_with(self, pane: Pane, is_parent: bool) -> None:
        """Make pane the parent in place of the one before, or leave no parent when it is it no longer; the windows of
        every checkout of the repository then follow a window of it (Windows.lead), so the layout and the windows hub
        are one choice."""
        with self._file.held():
            if is_parent or self.parent == pane.kind:
                self._write(_PARENT, pane.kind if is_parent else "")
        for project, windows in OPEN_WINDOWS.opened().items():
            if Repo.of_project(project).main_clone.root == self._repository:
                windows.lead()

    def _kept(self) -> dict:
        return self._file.read().get(str(self._repository)) or {}

    def _write(self, name: str, value: object) -> None:
        self._file.write({**self._file.read(), str(self._repository): {**self._kept(), name: value}})

    @idempotent
    @mcp
    @agent_tool
    @noSessionLog
    def show(self) -> PaneLayout:
        """The panes of the guidance page, each on or off as the person left it."""
        return self

    @property
    def chooses_one_format(self) -> bool:
        """Whether a format pressed, on the guidance panel or the chat bar, is chosen alone, in place of the others:
        while a pane other than the File Explorer is the parent, since only the File Explorer takes several formats at
        once (the person, 2026-12-07)."""
        return self.parent not in ("", FILE_EXPLORER)

    def width_of(self, pane: Pane) -> float:
        """Pane's share of the row: none while it is off; while it is on, the width the layout keeps for it, against the
        widths of the other panes on, so the shares of the panes on add up to 1. A pane with no width kept, as every pane
        has until panes are resized, takes an equal share of the panes on before the row is shared out."""
        on = [each for each in self.panes_in_order if self.is_on(each)]
        if pane not in on:
            return 0.0
        kept = self._kept().get(_WIDTHS) or {}
        weights = {each.kind: float(kept.get(each.kind, 1 / len(on))) for each in on}
        return weights[pane.kind] / sum(weights.values())


@identity("kind")
@language_adapter(language="typescript")
@agent_toolset
class Pane:
    """One CDD UI as a pane of the guidance page, under the guidance panel: the master app keeps its UI in the folder its
    kind names, and draws it while the pane is on."""

    def __init__(self, layout: PaneLayout, kind: str, title: str, is_in_app: bool) -> None:
        self._layout = layout
        self._kind = kind
        self._title = title
        self._is_in_app = is_in_app

    @classmethod
    @tool_subject
    def load(cls, pane: str, *, project: Path | str) -> Pane:
        """The pane whose kind is pane, such as knowledge-graph, on the guidance page of project's repository."""
        return PaneLayout.load(project=project).pane(pane)

    @property
    @data_field
    def kind(self) -> str:
        return self._kind

    @property
    @data_field
    def title(self) -> str:
        return self._title

    @property
    @data_field
    def is_in_app(self) -> bool:
        """Whether the master app has this pane's UI yet; until it does, the pane stays off."""
        return self._is_in_app

    @property
    @data_field
    def is_on(self) -> bool:
        return self._layout.is_on(self)

    @property
    @data_field
    def width(self) -> float:
        """Its share of the row, from 0 to 1; the shares of the panes on add up to 1, and a pane off has none."""
        return self._layout.width_of(self)

    @property
    @data_field
    def is_parent(self) -> bool:
        """Whether the other panes follow this one; the guidance panel takes several formats only while the File Explorer
        is the parent, or no pane is."""
        return self._layout.parent == self._kind

    @mcp
    @agent_tool
    @noSessionLog
    def make_parent(self, is_parent: bool) -> Pane:
        """Make this pane the parent the other panes follow, in place of the one that was, or the parent no longer when
        is_parent is false, in every checkout of the repository."""
        self._layout.lead_with(self, is_parent)
        return self

    @mcp
    @agent_tool
    @noSessionLog
    def turn_on(self, is_on: bool) -> Pane:
        """Show this pane under the guidance panel, or hide it when is_on is false, in every checkout of the repository.
        A pane whose UI is not in the master app yet is refused."""
        if is_on and not self._is_in_app:
            raise PaneNotInAppError(self)
        self._layout.keep(self, is_on)
        return self


# Each project's windows hub gives the parent, when no person pressed for it there, to a window of the pane this layout
# makes the parent, so the parent the person chose stays the parent after a cdd server restart (card 6ca69e300aec).
OPEN_WINDOWS.lead_by(lambda project: PaneLayout.load(project=project).parent)
