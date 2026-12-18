"""The examples the Serve Dev Lane Apps On Their Own Ports story shares: the Graph app's server as one lane or the other
makes it, with nothing listening on this computer's ports.

Scenarios: story_tests/register-and-install-toolsets/serve-cdd-code-in-lanes/serve-dev-lane-apps-on-their-own-ports/
"""
from __future__ import annotations

from pathlib import Path

from harness.apps.app import AppServer, NodeScript, PortProbe
from harness.mcp.server_lanes import ServerLane

# Seed: the Graph app's folder and script, and the first port its ports file gives it, as panel/apps/guidance_panel holds them.
GRAPH_FOLDER = Path("panel") / "apps" / "guidance_panel"
GRAPH_SCRIPT = "start.ts"
GRAPH_PORTS = (5173,)


class NothingAnswers(PortProbe):
    """A stub of this computer's ports: nothing answers on any of them, so no app server is running."""

    def answers(self, port: int) -> bool:
        return False


def seed_graph_server(lane: ServerLane) -> AppServer:
    """The Graph app's server as the cdd server of lane makes it."""
    return AppServer(NodeScript(GRAPH_FOLDER, GRAPH_SCRIPT), GRAPH_PORTS, NothingAnswers(), lane)
