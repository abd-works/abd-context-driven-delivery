"""CDD tool: plain CDD. A Python domain class whose agentic operations the installer publishes as MCP tools, skills,
commands, rules files and hooks, and from which it generates the TypeScript model, client, routes, adapter, edits, view
state and view that an app in panel/apps/ draws. See space/session for the worked example."""

from __future__ import annotations

from harness.agent_tools.agent_tools import agent_toolset

from cdd_guidance.patterns.pattern import Pattern


@agent_toolset
class CddTool(Pattern):
    """A CDD tool: the domain stays in a Python class, the installer publishes its annotated operations and generates
    the TypeScript that reaches them, and an app draws the generated views."""

    default_format = "python"
    default_workspace_folder = "."
