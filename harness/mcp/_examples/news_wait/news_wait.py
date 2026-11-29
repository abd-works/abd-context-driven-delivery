"""A toolset whose one operation holds its call open until news comes or its wait runs out, as a page's long-poll does,
for the specs of a restart that must not wait for it."""
from __future__ import annotations

import time

from harness.agent_tools.agent_tools import agent_tool, agent_toolset
from harness.mcp.mcp_annotations import mcp, waits_for_news

# How long the call waits for news that never comes: far longer than a restart may take.
WAIT_SECONDS = 20


@agent_toolset
class NewsWait:
    """Holds a call open waiting for news, as the chat bar's guidance read does."""

    @waits_for_news
    @mcp
    @agent_tool
    def news_after(self, version: int) -> int:
        """Return the version once news raises it past version, else after WAIT_SECONDS with it unchanged."""
        time.sleep(WAIT_SECONDS)
        return version
