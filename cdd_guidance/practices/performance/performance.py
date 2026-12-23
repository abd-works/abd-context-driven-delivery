"""Performance: the overlay that holds scenarios, stories and operations to speed and memory targets, supplementing
Stories and Clean Engineering at each stage."""
from __future__ import annotations

import functools

from cdd_guidance.practices.performance.breaks_told import BreaksTold
from cdd_guidance.practices.performance.graph_overlay import PerformanceOverlay
from cdd_guidance.practices.performance.targets_read_apart import TargetsReadApart
from cdd_guidance.practices.performance.watched_work import CallsWork
from harness.agent_tools.agent_tools import agent_toolset
from harness.guidance.practice_supplement import PracticeSupplement
from harness.mcp.server_watch import SERVER_WATCH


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


# CDD's own server holds its work to the targets CDD writes for it, and has their breaks told.
SERVER_WATCH.names_work_with(CallsWork().of)
# Read in a process of their own: the graphs they are read through would leave the server larger for as long as it runs.
SERVER_WATCH.reads_targets_with(TargetsReadApart().read)
BREAKS_TOLD = BreaksTold()
SERVER_WATCH.tell_with(BREAKS_TOLD.tell)
SERVER_WATCH.tells_from(BREAKS_TOLD.told_from)
