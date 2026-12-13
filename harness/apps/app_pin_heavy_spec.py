"""A pin readies its build before the lane serves it: each app whose package the build holds is installed there by real
npm, so the first chat to open an app on the new code finds it installed. The checkout is a throwaway repository
holding this checkout's harness and one small app whose only package is a folder beside it, so npm reads no registry;
the lane's home is a throwaway folder, and the server is a double that records a restart, so no real lane or server
is touched."""
import json
import shutil
import sys
from pathlib import Path
from types import SimpleNamespace

_REPO = Path(__file__).resolve().parents[2]
if str(_REPO) not in sys.path:
    sys.path.insert(0, str(_REPO))

from expects import be_false, be_true, contain, expect
from mamba import after, before, description, it

from harness.apps.app import App, AppPackage, AppPage, AppServer, Apps, NodeScript
from harness.installation.cdd_code_examples import cdd_checkout, commit_all
from harness.mcp.cdd_home import CddHome
from harness.mcp.mcp_daemon import ServedCheckout
from harness.mcp.runtime_build import BUILD_READYING
from space.session.spec_support.spec_folders import SPEC_FOLDERS

APP_FOLDER = Path("apps") / "tiny"


def tiny_app_in(checkout: Path) -> Path:
    """An app whose one package is a folder beside it, so npm install links it without reading a registry."""
    folder = checkout / APP_FOLDER
    (folder / "local-part").mkdir(parents=True)
    (folder / "local-part" / "package.json").write_text(json.dumps({"name": "local-part", "version": "1.0.0"}), encoding="utf-8")
    (folder / "package.json").write_text(json.dumps({"name": "tiny-app", "version": "1.0.0", "dependencies": {"local-part": "file:./local-part"}}), encoding="utf-8")
    commit_all(checkout, "a tiny app")
    return folder


def served_checkout(home: CddHome, checkout: Path) -> ServedCheckout:
    """The checkout served through a server double that records its restarts."""
    daemon = SimpleNamespace(home=home, restart=lambda: "restarted", status=lambda running: running)
    return ServedCheckout(daemon, checkout)


with description("a lane pinned to a commit that holds an app") as self:
    with before.all:
        self.root = Path(SPEC_FOLDERS.made(prefix="pin-apps-"))
        self.checkout = cdd_checkout(self.root / "checkout")
        folder = tiny_app_in(self.checkout)
        self.home = CddHome(self.root / ".cdd")
        apps = Apps()
        apps.register(App("Tiny", AppPackage(folder), AppPage(AppServer(NodeScript(folder, "serve.js"), (1,)))))
        self.said: list[str] = []
        replaced = BUILD_READYING.ready_with(lambda build: self.said.extend(apps.install_into(build.checkout, build.folder)))
        try:
            served_checkout(self.home, self.checkout).pin()
        finally:
            BUILD_READYING.ready_with(replaced)
        self.served_app = self.home.source / APP_FOLDER
        self.checkout_app = folder

    with after.all:
        shutil.rmtree(self.root, ignore_errors=True)

    with it("should find the app's packages installed in the build the lane serves"):
        expect((self.served_app / "node_modules" / "local-part" / "package.json").is_file()).to(be_true)

    with it("should leave the checkout's own copy of the app as it was"):
        expect((self.checkout_app / "node_modules").exists()).to(be_false)

    with it("should say which app it installed, and where"):
        expect(self.said).to(contain(f"Tiny installed in {self.served_app}"))

    with it("should read the app current in the build, so the first chat to open it runs no npm"):
        expect(AppPackage(self.served_app).is_current).to(be_true)
