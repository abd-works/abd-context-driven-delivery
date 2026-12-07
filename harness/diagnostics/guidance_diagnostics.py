"""Deployable guidance MCP diagnostics — not inherited by practice toolsets."""

from __future__ import annotations

from harness.agent_tools.agent_tools import agent_tool, agent_toolset
from harness.diagnostics.call_diagnostics import CallDiagnostics
from harness.diagnostics.guidance_probe import GuidanceProbe
from harness.installation.files import command, skill
from harness.mcp.mcp_annotations import long_call, mcp


@agent_toolset
class GuidanceDiagnostics(CallDiagnostics):  # id:cl-knkj6p
    """Probe installed guidance instructions and guidance-action MCP operations. Made for one call, so it probes the
    install of the project that call names."""

    @mcp
    @long_call
    @skill
    @command("guidance-diagnostics")
    @agent_tool
    def guidance_diagnostics(self, guidance: list[str] | None = None) -> str:
        """Probe installed guidance instruction prompts and guidance-action MCP tools; append results under ``guidance`` in ``diagnostics.json``.

        guidance: practice and fidelity slugs to filter (for example ``stories`` and ``clean-engineering-model``). Omit to use the default probe pair.

        Run via MCP ``guidance-diagnostics.guidance_diagnostics`` or slash ``/guidance-diagnostics``. Read ``diagnostics.json`` in the IDE folder the install wrote (such as ``.claude/`` or ``.cursor/``) → ``guidance`` for pass/fail per MCP name; ``improvement.repair`` and ``improvement.verify_fix`` are reported skipped, since they would act on real work. Session logging uses ``/session-diagnostics``."""
        probe = GuidanceProbe.from_filter(self._installer, guidance)
        return "\n\n".join((probe.instructions(), probe.actions()))
