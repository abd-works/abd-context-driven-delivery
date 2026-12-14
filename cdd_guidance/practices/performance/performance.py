"""Performance: the overlay that holds scenarios, stories and operations to speed and memory targets, supplementing
Stories and Clean Engineering at each stage."""
from __future__ import annotations

import functools

from cdd_guidance.practices.performance.graph_overlay import PerformanceOverlay
from harness.agent_tools.agent_tools import agent_toolset
from harness.guidance.practice_supplement import PracticeSupplement


@agent_toolset
class Performance(PracticeSupplement):
    """# Instructions"""

    SHORT_NAME = "Perf"
    # The colour the queue band draws a step's Performance mark in, apart from every practice's own.
    COLOUR = "#FF8C42"

    @functools.cached_property
    def graph_overlay(self) -> PerformanceOverlay:
        """Its facts and graph rules on the practices it supplements, read from its own folder."""
        return PerformanceOverlay(self)
