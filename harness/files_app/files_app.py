"""The Files app, made once and registered here: the file viewer as an app of its own, with its own server on its own
port, which reads only the files its link names and never the board."""
from __future__ import annotations

from pathlib import Path

from harness.apps.app import LANGUAGE_ADAPTER_FOLDER, App, AppPackage, AppPage, AppServer, NodeScript
from harness.installation.app_ports import AppPorts

FILES_APP_FOLDER = Path(__file__).resolve().parent / "app"
# The page builds in the master app's code it imports (the File Explorer, the Content Viewer, what they share with the
# Knowledge Graph, and what serves them) and the chat app's comment box (@comment-box), so a change there builds the
# Files app again.
MASTER_APP_FOLDER = Path(__file__).resolve().parents[2] / "space" / "guidance_panel" / "app"
MASTER_APP_IMPORTS = tuple(MASTER_APP_FOLDER / folder for folder in ("file-explorer", "content-viewer", "shared", "server"))
COMMENT_BOX_FOLDER = Path(__file__).resolve().parents[1] / "chat" / "app" / "comment-box"

# The Files app's ports, as ``app/ports.json`` gives them: ``files``, the ports its server listens on. Its server reads
# the same file, so the port is written once.
FILES_APP_PORTS = AppPorts(FILES_APP_FOLDER / "ports.json")

FILES_SERVER = AppServer(NodeScript(FILES_APP_FOLDER, "serve.ts"), FILES_APP_PORTS.of("files"))
FILES_APP = App("Files", AppPackage(FILES_APP_FOLDER, (LANGUAGE_ADAPTER_FOLDER, *MASTER_APP_IMPORTS, COMMENT_BOX_FOLDER)), AppPage(FILES_SERVER)).register()
