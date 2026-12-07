"""Agent BDD generator - write agent specs against the agent() harness, a BDD practice working at BDD's fidelities."""

from __future__ import annotations

from cdd_guidance.practices.bdd.bdd import Bdd
from harness.agent_tools.agent_tools import agent_instructions, agent_toolset, instructions


@agent_toolset
class AgentBdd(Bdd):  # id:cl-92rfl1
    """# Instructions"""

    # How the catalog shows this practice, under its own name rather than BDD's.
    catalog_card = {
        "name": "Agent BDD",
        "label": "agent-bdd",
        "blurb": "Specify what an agent does through specs that drive a real agent and judge its work.",
    }

    def __init__(self, format: str = "python", fidelity: str | None = "") -> None:
        super().__init__(format=format, fidelity=fidelity)

    @agent_instructions
    def generate_output(self) -> str:
        """Write the agent specs the way BDD writes its specs, at the fidelity the session works in."""
        instructions(self.bdd_guidance)
        return ""

    @property
    @agent_instructions
    def bdd_guidance(self) -> str:
        """BDD's own Overview and Guidance, from the document of the practice Agent BDD builds on."""
        return "\n\n".join(part for part in (self.built_on_section("overview"), self.built_on_section("guidance")) if part)
