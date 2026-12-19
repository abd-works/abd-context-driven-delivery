"""CDD tool: plain CDD. A Python domain class whose agentic operations the installer publishes as MCP tools, skills,
commands, rules files and hooks, and from which it generates the TypeScript model, client, routes, adapter, edits, view
state and view that an app in panel/apps/ draws. See space/session for the worked example."""

from __future__ import annotations

from functools import cached_property

from harness.agent_tools.agent_tools import agent_toolset

from cdd_guidance.patterns.cdd_tool.graph_overlay import CddToolOverlay
from cdd_guidance.patterns.pattern import Pattern


@agent_toolset
class CddTool(Pattern):
    """A CDD tool: the domain stays in a Python class, the installer publishes its annotated operations and generates
    the TypeScript that reaches them, and an app draws the generated views."""

    default_format = "python"
    default_workspace_folder = "."

    @cached_property
    def graph_overlay(self) -> CddToolOverlay:
        """What this pattern gives the knowledge graph on top of the practices: the Python side of each CDD tool typed on
        the classes, operations and properties Clean Engineering reads. Made once and kept."""
        return CddToolOverlay(self)

    @property
    def markdown_values(self) -> dict[str, str]:
        """Whether each of its graph rules is checked or judged, for the marker the rule's text carries in its document
        (``{{decided.<rule>}}``): the rule's own ``requires_judge`` says which, so it is typed in no document."""
        from cdd_guidance.patterns.cdd_tool.practices.clean_engineering.rules import RULES as CODE_RULES
        from cdd_guidance.patterns.cdd_tool.practices.stories.rules import RULES as STORY_RULES
        from harness.graph.practice_rule import decided_values

        return decided_values((*CODE_RULES, *STORY_RULES))
