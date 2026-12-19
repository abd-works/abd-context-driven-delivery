"""The apps the session board's server serves, made once and registered here: the CDD Kanban, from the ports file its
server also reads, and the Story UI editor, which the board's server serves at /story-map from its app folder,
panel/apps/story_ui."""
from __future__ import annotations

from pathlib import Path

from cdd_guidance.practices.stories.stories import Stories
from harness.apps.app import App, AppPackage, AppPage, AppServer, NodeScript
from harness.installation.app_ports import AppPorts

APP_FOLDER = Path(__file__).resolve().parent / "app"
# The Story UI editor is an app of the panel (panel/apps/story_ui), its page and where its panes sit; it draws the Stories
# practice's nodes through that practice's web package, which imports no app.
STORY_UI_FOLDER = Path(__file__).resolve().parents[2] / "panel" / "apps" / "story_ui"

# The session board's ports, as ``app/packages/session-board/ports.json`` gives them: ``board``, the ports its server
# listens on, the first unless ``BOARD_PORT`` names another. The board's server reads this file too, so the port is
# written once; read once here, when this module is imported.
BOARD_APP_PORTS = AppPorts(APP_FOLDER / "packages" / "session-board" / "ports.json")

# The board's server, which serves the CDD Kanban and the Story UI editor alike, so a chat starts it once for both.
BOARD_SERVER = AppServer(NodeScript(APP_FOLDER, "packages/session-board/serve.ts"), BOARD_APP_PORTS.of("board"))
# What the board's server imports from the guidance panel by a relative path, which its tsconfig's paths do not name: the
# port it listens on and the relay of the page's held calls. What each app imports through its tsconfig's paths, the
# language adapters and the practices' web packages, its package reads by itself (*AppSources*).
GUIDANCE_PANEL_FOLDER = STORY_UI_FOLDER.parent / "guidance_panel"
BOARD_SERVER_IMPORTS = (GUIDANCE_PANEL_FOLDER / "serve-port.ts", GUIDANCE_PANEL_FOLDER / "server" / "held-calls.ts")
KANBAN_APP = App("Kanban", AppPackage(APP_FOLDER, BOARD_SERVER_IMPORTS), AppPage(BOARD_SERVER)).register()
STORY_UI_APP = App("Story UI", AppPackage(STORY_UI_FOLDER), AppPage(BOARD_SERVER, "/story-map")).register()
# The Story UI editor edits the Stories practice's files, so every Stories file the chat bar and the board show opens in it.
Stories.editor = STORY_UI_APP
