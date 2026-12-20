"""The board project a story test of the Knowledge Graph and its windows opens, shared by the stories of Explore Content
With Practice Explorer, Mark Failing Nodes In Every Window and Review Violations In A Violations Window.

A story test's steps reach the sessions, the tickets and the knowledge graph of a throwaway project, as the cdd server
reaches them for the project a call names, so each step calls the domain directly. The graph view examples
(`graph_view_examples`, `graph_view_rule_examples`) and the session board examples read the project, its tickets and the
data each call answers from the object they are handed, here the scenario's own `self`.
"""

from __future__ import annotations

from cdd_guidance.actions.validate.validate import Validate
from harness.chat.chat import Chat
from harness.chat.comments import Comment, Comments
from harness.installation.data_class import data_of
from space.kanban.session_board_examples import SURFACE_FIXTURE_PROJECT, SessionsProject
from space.kanban.session_board_tiers import OnProject
from space.kanban.ticket import Ticket
from space.session.sessions import Sessions


def open_board_project(scenario) -> None:
    """Open a throwaway copy of the board's fixture project for scenario, with git mocked, and hand it the project's
    sessions and tickets, a Validate of the open session, the chats and the data reader the examples read. The story
    test fixtures close the project when the scenario ends."""
    scenario.project = SessionsProject(SURFACE_FIXTURE_PROJECT, mocks_git=True)
    scenario.Ticket = OnProject(Ticket, scenario.project.root)
    scenario.sessions = Sessions.of_project(scenario.project.root)
    scenario.Validate = lambda: Validate(scenario.sessions.current())
    scenario.Chat = Chat
    scenario.Comments = Comments
    scenario.Comment = Comment
    scenario.data_of = data_of
