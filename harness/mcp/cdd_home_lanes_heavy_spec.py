"""The mods each lane publishes while a dev lane runs beside the stable lane: each example serves two checkouts and
publishes their mods as real files, which takes longer than a unit example may."""
import shutil
import sys
from pathlib import Path
from types import SimpleNamespace

_REPO = Path(__file__).resolve().parents[2]
if str(_REPO) not in sys.path:
    sys.path.insert(0, str(_REPO))

from expects import equal, expect
from mamba import after, before, context, description, it

from harness.mcp.cdd_home import CddHome
from harness.mcp.cdd_home_checkout_examples import QUEUE_MOD, checkout_with_board_mod
from harness.mcp.mcp_address import McpAddress
from harness.mcp.mcp_server import McpChannelServer, McpHost
from harness.mcp.server_lanes import ServerLanes
from space.session.spec_support.spec_folders import SPEC_FOLDERS

STABLE_QUEUE = "export default { queue: true }\n"
FEATURE_QUEUE = "export default { feature: true }\n"
OLDER_FRONT_DOOR = "# the front door as an install copied it\n"
CHECKOUT_FRONT_DOOR = "# the front door as the checkout holds it now\n"


def restartable_toolsets(project: Path) -> SimpleNamespace:
    """A checkout's toolsets as a host holds them, loading no toolset."""
    return SimpleNamespace(project=project, tools={}, prompts={}, skipped=SimpleNamespace(as_data=[]))


class ServersSwapped:
    """The servers behind a lane's front door, as a restart asks them to swap a new one in: here the new server is only
    its ping, so a host restarts without starting a front door or a server."""

    def swap_in_for_this_server(self) -> SimpleNamespace:
        return SimpleNamespace(ping=lambda: {"tools": 0, "exceptions": []})

    def restart_answered(self) -> None:
        pass


with description("a cdd home's Claude Code plugins") as self:
    with before.each:
        self.root = Path(SPEC_FOLDERS.made(prefix="home-"))
        self.home = CddHome(self.root / ".cdd")

    with after.each:
        shutil.rmtree(self.root, ignore_errors=True)

    # The stable lane's marketplace is the one every chat's plugins come from, and the stable server runs main, so a
    # feature's mods stay in the dev lane's own marketplace: a stable chat never gets a button its server cannot serve.
    with context("with a dev lane beside it, serving a feature checkout whose prompt queue mod differs"):
        with before.each:
            self.home.marketplace.publish_cdd_plugin({"type": "http"})
            self.home.serve_from(checkout_with_board_mod(self.root / "stable"))
            self.feature = checkout_with_board_mod(self.root / "feature")
            (self.feature / QUEUE_MOD / "hooks" / "register.tsx").write_text(FEATURE_QUEUE, encoding="utf-8")
            self.lanes = ServerLanes(self.home, McpAddress(47900))
            self.dev = self.lanes.dev.home
            self.dev.marketplace.publish_cdd_plugin({"type": "http"})
            self.dev.serve_from(self.feature)
            self.queue_of = lambda home: (home.marketplace.folder / "prompt-queue" / "hooks" / "register.tsx").read_text(encoding="utf-8")
            # These checkouts hold mods and no toolsets, so a restart's import check, a separate Python each time, is
            # passed here; cdd_home_pin_heavy_spec runs it on real code.
            self.home.check_served = lambda: None
            self.dev.check_served = lambda: None

        with context("that a dev-lane install installs its plugins"):
            with before.each:
                self.loaded: dict[str, Path] = {}
                # Claude Code's plugins as the install finds them: each it installs is loaded, and none is withdrawn.
                plugins = SimpleNamespace(
                    install=lambda plugin: self.loaded.setdefault(plugin.name, plugin.marketplace.mod_folder(plugin)) and "watched",
                    withdraw_all_but=lambda _kept: [],
                )
                server = McpChannelServer(self.lanes.dev.served_checkout(self.feature), self.lanes, plugins)
                server.install_plugins()

            # The cdd plugin goes through the fixed folders like every mod, so the settings name only those.
            with it("should have Claude Code load the cdd plugin the stable lane publishes"):
                expect(self.loaded["cdd"]).to(equal(self.home.marketplace.cdd_plugin.folder))

            # The fixed folders are machine-wide and a mod calls the server the cdd plugin names, so a mod from another
            # lane gave every chat a button its server could not serve (issue 106, the chat bar's stage, practice and format presses).
            with it("should have Claude Code load every plugin from the lane the cdd plugin serves"):
                stable = (self.home.folder, self.home.source)
                lanes = {name: any(folder.is_relative_to(root) for root in stable) for name, folder in self.loaded.items()}
                expect(lanes).to(equal({"cdd": True, "cdd-board": True, "prompt-queue": True}))

            with it("should leave the stable lane's mods as the stable lane's code has them"):
                expect(self.queue_of(self.home)).to(equal(STABLE_QUEUE))

            with it("should keep the feature's mods in the dev lane's own marketplace"):
                expect(self.queue_of(self.dev)).to(equal(FEATURE_QUEUE))

        with context("that the dev lane's server restarts"):
            with before.each:
                self.lanes.dev.daemon.servers = ServersSwapped()
                McpHost(restartable_toolsets(self.feature), self.lanes, self.dev).restart()

            with it("should leave the stable lane's mods as the stable lane's code has them"):
                expect(self.queue_of(self.home)).to(equal(STABLE_QUEUE))

            with it("should publish the feature's mods in the dev lane's own marketplace"):
                expect(self.queue_of(self.dev)).to(equal(FEATURE_QUEUE))

        with context("that the stable server restarts"):
            with before.each:
                (self.home.marketplace.folder / "prompt-queue" / "hooks" / "register.tsx").write_text(FEATURE_QUEUE, encoding="utf-8")
                self.home.front_door_script.write_text(OLDER_FRONT_DOOR, encoding="utf-8")
                checkout_front_door = self.home.source / "harness" / "mcp" / self.home.front_door_script.name
                checkout_front_door.parent.mkdir(parents=True, exist_ok=True)
                checkout_front_door.write_text(CHECKOUT_FRONT_DOOR, encoding="utf-8")
                self.lanes.stable.daemon.servers = ServersSwapped()
                McpHost(restartable_toolsets(self.home.source), self.lanes, self.home).restart()

            with it("should publish the stable lane's own mods"):
                expect(self.queue_of(self.home)).to(equal(STABLE_QUEUE))

            # The front door is started again on the copy in the lane's home when it runs another one, so the restart
            # takes the checkout's copy first and a change to the front door needs no install (card a917aab10e66).
            with it("should take the checkout's front door code into the lane's home"):
                expect(self.home.front_door_script.read_text(encoding="utf-8")).to(equal(CHECKOUT_FRONT_DOOR))
