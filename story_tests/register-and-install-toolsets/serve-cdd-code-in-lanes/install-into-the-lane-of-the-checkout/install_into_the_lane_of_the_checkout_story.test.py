from __future__ import annotations

from pathlib import Path

from expects import equal, expect

from harness.installation.ide_layout import IdeLayout
from harness.installation.install_record import InstallRecord
from harness.installation.install_target import InstallTarget
from harness.installation.json_file import JsonFile
from harness.mcp.mcp_address import DEV_LANE_FOLDER
from harness.mcp.mcp_server import McpInstallation
from harness.mcp.server_lanes import ServerLanes
from harness.mcp.examples.server_lanes_examples import (
    ADAPTER_FILE,
    ADAPTER_TEXT,
    GENERATED_PRACTICE_FILE,
    GENERATED_PRACTICE_TEXT,
    DEV_PORT,
    IDE_FOLDER,
    seed_folder_outside_any_checkout,
    seed_lanes,
    seed_main_checkout,
    seed_ticket_worktree,
    seed_written_language_adapters,
)
from story_test import and_, given, scenario, story, then, when
from space.session.spec_support.spec_folders import SPEC_FOLDERS

# Epic: Register And Install Toolsets
# Sub-epic: Serve CDD Code In Lanes
# Map: ../../../../.context/story-map.md#e-serve-cdd-code-in-lanes
# Decision: ../../../../harness/mcp/.context/cdr/0003-two-lanes-main-stable-features-dev.md
# Requested 2026-11-16: every session is in the dev lane by default, except main; repinning goes to the
# feature's branch directly; only one feature runs at a time, and chats coordinate the switch.

# Story: Install Into The Lane Of The Checkout
# Actor: Person
with story("Install Into The Lane Of The Checkout"):
    with scenario("Install from the main checkout into the stable lane"):
        with given("the main checkout seed_main_checkout"):
            self.lanes = seed_lanes(Path(SPEC_FOLDERS.made()))
            self.main = seed_main_checkout(self.lanes.stable.home.folder.parent)
        with when("the Person installs CDD from it"):
            # McpInstallation -> ServerLanes.for_project(checkout).served_checkout(checkout)
            self.served = self.lanes.for_project(self.main).served_checkout(self.main)
        with then("the checkout is served from the stable lane's home"):
            expect(self.served.home.folder).to(equal(self.lanes.stable.home.folder))
    with scenario("Install from a ticket's worktree into the dev lane"):
        with given("checkout-flow's worktree seed_ticket_worktree"):
            self.lanes = seed_lanes(Path(SPEC_FOLDERS.made()))
            root = self.lanes.stable.home.folder.parent
            self.worktree = seed_ticket_worktree(root, seed_main_checkout(root))
        with when("the Person installs CDD from it"):
            # McpInstallation -> ServerLanes.for_project(worktree).served_checkout(worktree)
            self.lane = self.lanes.for_project(self.worktree)
            self.served = self.lane.served_checkout(self.worktree)
        with then("the worktree is served from the dev lane's home, inside the stable lane's"):
            expect(self.served.home.folder).to(equal(self.lanes.stable.home.folder / DEV_LANE_FOLDER))
        with and_("the dev lane answers on DEV_PORT, the port after the stable lane's"):
            expect(self.lane.port).to(equal(DEV_PORT))
    with scenario("Copy the worktree's language adapters into the dev lane's runtime"):
        with given("checkout-flow's worktree seed_ticket_worktree, its install having written its language adapters"):
            self.lanes = seed_lanes(Path(SPEC_FOLDERS.made()))
            root = self.lanes.stable.home.folder.parent
            self.worktree = seed_ticket_worktree(root, seed_main_checkout(root))
            self.adapters = seed_written_language_adapters(self.worktree)
            # The dev lane's runtime record as a pin of the worktree's commit leaves it: serving that commit's build.
            dev = self.lanes.dev.home
            dev.folder.mkdir(parents=True, exist_ok=True)
            JsonFile(dev.runtime_record).write({"source": str(dev.folder / "runtime-0123456789ab"), "mode": dev.PINNED, "commit": "0123456789ab"})
        with when("the Person pins it, and its lane takes the adapters its install wrote"):
            # install.py -> McpInstallation.served.take_language_adapters(installer adapters, IDE folder)
            self.served = self.lanes.for_project(self.worktree).served_checkout(self.worktree)
            self.served.take_language_adapters(self.adapters, IDE_FOLDER)
        with then("the dev lane's runtime holds them, where the apps it serves import them"):
            copied = self.lanes.dev.home.source / IDE_FOLDER / "language-adapters" / ADAPTER_FILE
            expect(copied.read_text(encoding="utf-8")).to(equal(ADAPTER_TEXT))
        with and_("the dev lane's runtime holds each practice's generated web package the install wrote, which the apps import too"):
            expect((self.lanes.dev.home.source / GENERATED_PRACTICE_FILE).read_text(encoding="utf-8")).to(equal(GENERATED_PRACTICE_TEXT))
        with and_("the stable lane's runtime holds none"):
            expect(list(self.lanes.stable.home.folder.glob(f"runtime*/{IDE_FOLDER}"))).to(equal([]))
    # Answered 2026-11-23 (bolt-07): an install into another project uses the stable lane unless asked for the dev lane.
    with scenario("Install into another project from a ticket's worktree onto the stable lane"):
        with given("checkout-flow's worktree seed_ticket_worktree, and the folder notes seed_folder_outside_any_checkout"):
            self.lanes = seed_lanes(Path(SPEC_FOLDERS.made()))
            root = self.lanes.stable.home.folder.parent
            self.worktree = seed_ticket_worktree(root, seed_main_checkout(root))
            self.notes = seed_folder_outside_any_checkout(root)
        with when("the Person installs CDD from the worktree into notes/.claude"):
            # McpInstallation -> CddEntry.points_at_dev_lane: notes is not the served checkout, and no lane was asked for
            target = InstallTarget(IdeLayout("Claude"), self.notes / IDE_FOLDER)
            self.entry = McpInstallation(target, InstallRecord(target), self.lanes.for_project(self.worktree).served_checkout(self.worktree)).cdd_entry
        with then("the chats of notes reach the stable lane"):
            expect(self.entry.points_at_dev_lane).to(equal(False))
    with scenario("Install into another project on the dev lane when asked"):
        with given("checkout-flow's worktree seed_ticket_worktree, and the folder notes seed_folder_outside_any_checkout"):
            self.lanes = seed_lanes(Path(SPEC_FOLDERS.made()))
            root = self.lanes.stable.home.folder.parent
            self.worktree = seed_ticket_worktree(root, seed_main_checkout(root))
            self.notes = seed_folder_outside_any_checkout(root)
        with when("the Person installs CDD from the worktree into notes/.claude, asking for the dev lane"):
            target = InstallTarget(IdeLayout("Claude"), self.notes / IDE_FOLDER, dev_lane=True)
            self.entry = McpInstallation(target, InstallRecord(target), self.lanes.for_project(self.worktree).served_checkout(self.worktree)).cdd_entry
        with then("the chats of notes reach the dev lane"):
            expect(self.entry.points_at_dev_lane).to(equal(True))
