"""cdd_guidance_pattern: the pattern class a graph applies the overlay by, written only for what no convention gives."""

from __future__ import annotations

from cdd_guidance.patterns.pattern import Pattern

from harness.agent_tools import agent_toolset


@agent_toolset
class CddGuidancePattern(Pattern):
    """The CDD guidance pattern: the guidance for building guidance, a CDD tool whose domain class is a practice, a
    supplement or a pattern. It builds on the CDD tool pattern, so a graph applies cdd_tool first and this pattern's
    schema refines its node types."""
    builds_on: tuple[str, ...] = ("cdd_tool",)
