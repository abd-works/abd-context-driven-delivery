"""HookedDomainDriven: a pattern one project keeps in its own guidelines folder, with a hook on each tool the agent
uses, so a spec sees the hook process run a project's own pattern."""

from __future__ import annotations

from harness.agent_tools.agent_tools import agent_toolset
from harness.hooks.hooks import hook

from cdd_guidance.patterns.pattern import Pattern


@agent_toolset
class HookedDomainDriven(Pattern):
    """The project's own domain-driven pattern, which says so after each tool the agent uses."""

    @hook("postToolUse")
    def mark_edit(self, payload) -> dict:
        """Say that the project's own pattern ran."""
        return {"additional_context": "the project's own pattern ran"}
