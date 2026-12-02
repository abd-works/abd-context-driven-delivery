"""What ``python scripts/install.py --restart-everything`` does to the app servers, done to a board of a spec's own.

The board's Playwright story specs run this on the throwaway board they start, on a port of their own, so the real
boards on 8778 and 9778 are never stopped. It registers the board as the one app of a registry of its own, never the
process's ``APPS``, whose Kanban names the person's board.

    python restart_everything_board.py restart <port> <install seconds>
        Stop the board's server as the install's step 2 does, wait while the install would run, then do what the
        install does with the servers it stopped once it is done. Prints what it did as JSON.
    python restart_everything_board.py stop <port>
        Stop the board's server, so a spec leaves no server behind.

The board started again listens on the port in ``BOARD_PORT``, which the spec sets, as its server reads it.
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

from harness.apps.app import App, AppPackage, AppPage, AppServer, Apps, NodeScript

APP_FOLDER = Path(__file__).resolve().parents[1]
BOARD_SCRIPT = "packages/session-board/serve.ts"


def _board_apps(port: int) -> Apps:
    apps = Apps()
    server = AppServer(NodeScript(APP_FOLDER, BOARD_SCRIPT), (port,))
    apps.register(App("Kanban", AppPackage(APP_FOLDER), AppPage(server)))
    return apps


def restart(port: int, install_seconds: float) -> dict:
    stopped = _board_apps(port).stop_servers()
    time.sleep(install_seconds)
    return {"stopped": stopped.labels, "started": stopped.start_again()}


def stop(port: int) -> dict:
    return {"stopped": _board_apps(port).stop_servers().labels}


if __name__ == "__main__":
    action, port, *rest = sys.argv[1:]
    done = restart(int(port), float(rest[0])) if action == "restart" else stop(int(port))
    print(json.dumps(done), flush=True)
