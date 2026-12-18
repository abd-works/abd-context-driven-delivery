"""The board project the Practice Explorer story tests open, shared by the stories of Explore Content With Practice Explorer.

A story test's steps reach the sessions and the knowledge graph of a throwaway project, as the cdd server reaches them
for the project a call names, so each step calls the domain directly. The graph view examples (`graph_view_examples`)
read the project, its tickets and the data each call answers from the object they are handed, here the scenario's own
`self`.
"""

from __future__ import annotations

from harness.installation.data_class import data_of
from space.kanban.session_board_examples import SURFACE_FIXTURE_PROJECT, SessionsProject
from space.kanban.session_board_tiers import OnProject
from space.kanban.ticket import Ticket


def open_board_project(scenario) -> None:
    """Open a throwaway copy of the board's fixture project for scenario, with git mocked, and hand it the project's
    tickets and the data reader the graph view examples read. The story test fixtures close the project when the
    scenario ends."""
    scenario.project = SessionsProject(SURFACE_FIXTURE_PROJECT, mocks_git=True)
    scenario.Ticket = OnProject(Ticket, scenario.project.root)
    scenario.data_of = data_of
