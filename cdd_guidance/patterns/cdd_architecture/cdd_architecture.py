"""CDD architecture: what one CDD practice is made of and how its parts fit together, how it reads into the knowledge
graph that every view reads, and how anything outside Python reaches the CDD domain. The practices, patterns, and
actions are written in Python, so the pattern is too; code in another language reaches them through the language
adapter the installer deploys, with TypeScript first (see space/kanban/app for the worked example)."""

from __future__ import annotations

from functools import cached_property
from pathlib import Path

from harness.agent_tools.agent_tools import agent_toolset

from cdd_guidance.patterns.pattern import Pattern

from cdd_guidance.patterns.cdd_architecture.graph_overlay import CddArchitectureOverlay


@agent_toolset
class CddArchitecture(Pattern):  # id:cl-zk29xn
    """The CDD architecture: a practice's class, document, node schema, formats, and graph reading; one way to load,
    save, and render a model; and the MCP tools and language adapters through which views and other languages reach it."""

    default_format = "python"
    default_workspace_folder = "."

    def canvas_fixtures(self, workspace: str | Path):
        """What builds the story canvas's fixtures bundle for the CDD project at workspace: each story's scenarios,
        outline rows, and the example rows their steps link, read from its scenario files."""
        from cdd_guidance.patterns.cdd_architecture.practices.stories.model.claude_design.fixtures import CddCanvasFixtures

        return CddCanvasFixtures(workspace)

    @cached_property
    def graph_overlay(self) -> CddArchitectureOverlay:
        """What this pattern gives the knowledge graph on top of the practices: a Clean Engineering node for each part of
        a practice and each file that reaches the domain from outside Python, the edges between a practice's parts, and
        the rules on them. Made once and kept."""
        return CddArchitectureOverlay(self)
