"""E2E spec: the CDD Kanban installed with real npm, end to end. A copy of the board app's code, without its packages
or its built page, is installed in a folder of its own, so the person's own app is never touched. npm fetches every
package from the registry and vite builds the page, which takes minutes, so this runs on the e2e suite only; every
other scenario of the editor apps stubs npm at the boundary *App* calls (``ThrowawayNpm``)."""

import shutil
from pathlib import Path

from expects import be_true, equal, expect
from mamba import after, before, description, it

from harness.apps.app import App, AppPackage, AppPage, AppServer, AppStatus, NodeScript, Npm
from space.kanban.board_app import APP_FOLDER
from space.kanban.editor_apps_examples import free_port
from space.session.spec_support.spec_folders import SPEC_FOLDERS
from space.session.spec_support.copied_tree import copy_tree

# npm install fetches every package of the board app; on a slow machine it and the build each take minutes.
_INSTALL_SECONDS = 900
_LEFT_OUT = shutil.ignore_patterns("node_modules", "dist", "test-results", "playwright-report", ".vite")
# The app builds against code its checkout keeps outside it, three folders up: the TypeScript adapters the installer
# wrote (`@cdd`) and the comment box it shares with the Files app (`@comment-box`). So the copy keeps the place it has in
# a checkout, with each of those beside it.
_CHECKOUT = Path(__file__).resolve().parents[2]
_BESIDE = (Path(".claude") / "language-adapters" / "typescript", Path("harness") / "chat" / "app" / "comment-box")


with description("the CDD Kanban installed with real npm") as self:
    with before.all:
        self.top = Path(SPEC_FOLDERS.made(prefix="kanban-e2e-"))
        self.folder = self.top / APP_FOLDER.relative_to(_CHECKOUT)
        copy_tree(APP_FOLDER, self.folder, ignore=_LEFT_OUT)
        for beside in _BESIDE:
            copy_tree(_CHECKOUT / beside, self.top / beside, ignore=_LEFT_OUT)
        server = AppServer(NodeScript(self.folder, "packages/session-board/serve.ts"), (free_port(),))
        self.app = App("Kanban", AppPackage(self.folder, npm=Npm(_INSTALL_SECONDS)), AppPage(server))
        self.was = self.app.status
        self.app.install()

    with after.all:
        shutil.rmtree(self.top, ignore_errors=True)

    with it("should start not installed"):
        expect(self.was).to(equal(AppStatus.NOT_INSTALLED))

    with it("should have its packages once installed"):
        expect((self.folder / "node_modules" / "react").is_dir()).to(be_true)

    with it("should have its built page once installed"):
        expect((self.folder / "dist" / "index.html").is_file()).to(be_true)

    with it("should read as installed"):
        expect(self.app.package.is_installed).to(be_true)
