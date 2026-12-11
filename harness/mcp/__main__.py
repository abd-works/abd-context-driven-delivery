"""The cdd server process: ``python -m harness.mcp --port N --heartbeat FILE [--toolsets a:B,c:D]``, run from the
checkout it serves.

It runs behind its lane's front door (``front_door.py``): N is the lane's port, which the front door owns, and the
server listens on a private port of its own, which the heartbeat it writes to FILE names (*ServersBehind* starts it)."""
from __future__ import annotations

import argparse
import os
from pathlib import Path


def main() -> None:
    arguments = _arguments()
    from harness.installation.repository_toolsets import RepositoryToolsets
    from harness.mcp.cdd_home import CddHome
    from harness.mcp.front_door import Heartbeat
    from harness.mcp.mcp_address import McpAddress
    from harness.mcp.mcp_daemon import McpDaemon
    from harness.mcp.mcp_server import HttpEndpoints, McpHost
    from harness.mcp.server_lanes import ServerLanes

    source = Path.cwd().resolve()
    # The server imports every toolset of the checkout it runs from by its full name.
    toolsets = RepositoryToolsets(source)
    toolsets.ensure_import_path()
    daemon = McpDaemon(CddHome(), McpAddress(arguments.port))
    daemon.this_process.record_faults()
    listener = daemon.this_process.claim_port()
    daemon.this_process.beat(Heartbeat(Path(arguments.heartbeat)), listener, source)
    daemon.this_process.end_with_owner()
    refs = tuple(ref.strip() for ref in arguments.toolsets.split(",") if ref.strip())
    lanes = ServerLanes.from_serving(daemon.home, daemon.address)
    host = McpHost.from_refs(refs, repo=str(source), lanes=lanes, home=daemon.home) if refs else McpHost.from_repo(source, lanes, daemon.home)
    daemon.this_process.import_guidance(toolsets)
    HttpEndpoints(host).serve(daemon, listener)


def _arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run the one cdd MCP server over HTTP.")
    parser.add_argument("--port", type=int, default=None, help="The port of the lane's front door, which the server answers behind; CDD_SERVER_PORT, else 47800.")
    parser.add_argument("--heartbeat", required=True, help="The file the server writes its heartbeat to, naming the port it listens on.")
    parser.add_argument(
        "--toolsets",
        default=os.environ.get("MCP_TOOLSET_REFS", ""),
        help="Comma-separated module:Class toolset references; every annotated toolset in the checkout when empty.",
    )
    return parser.parse_args()


if __name__ == "__main__":
    main()
