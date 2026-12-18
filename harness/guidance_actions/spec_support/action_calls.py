"""An agent's call of a guidance action, as the MCP host answers it, on a throwaway project with one session: the specs
and story tests of the overlays a command names share it, so each states only the call it makes and what the answer
holds."""

from __future__ import annotations

from pathlib import Path

from harness.agent_tools.agent_tools import AgentInstructions
from harness.agent_tools.tool_call import ToolCall
from space.session import Sessions
from space.session.session import Session
from space.session.spec_support.throwaway_project import ThrowawayProject

# The heading the CDD architecture's shared rules come under in an action's instructions.
ARCHITECTURE = "## Pattern overlay: cdd_architecture"
# The guidance the person's command names: one test fidelity and one code fidelity.
FIDELITIES = ["stories-acceptance-tests", "clean-engineering-code"]
# The session the throwaway project holds.
SESSION = "overlaid"


def project_with_session() -> tuple[Path, Session, str]:
    """A throwaway project with one session, overlaying nothing, and the session.json a command names it by."""
    project = ThrowawayProject().root
    (project / ".git").mkdir(exist_ok=True)
    session = Sessions(project).create(SESSION, project)
    return project, session, (project / ".sessions" / SESSION / "session.json").as_posix()


def answered(project: Path, action_type: type, recipe, arguments: dict) -> str:
    """The reply the MCP host gives an agent's call of recipe, an operation of action_type, on project naming arguments."""
    return AgentInstructions.for_callable(recipe, action_type()).answer(ToolCall(arguments, project))


def overlays_of(project: Path) -> list[str]:
    """The overlays the project's session is held to now, as its session.json keeps them."""
    return Sessions(project).open(SESSION).overlays
