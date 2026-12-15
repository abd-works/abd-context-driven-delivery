"""Mamba spec: Claude Code is had to load each plugin a cdd home's marketplace publishes from the home's fixed folder for
it. A plugin is a convenience on top of the install, so one the home has not published is a miss the install says,
never an error that stops the install: an install run with CDD_HOME naming a throwaway home, as a spec run leaves it,
found no published cdd plugin there and stopped on the junction it could not make (WinError 3)."""

from pathlib import Path

import json
import os
import shutil

from expects import be_false, be_true, contain, equal, expect
from mamba import before, context, description, it

from harness.mcp.cdd_home import CddHome
from harness.mcp.claude_plugins import CHAT_PLUGINS, ClaudePlugins, PluginInstall
from space.session.spec_support.spec_folders import SPEC_FOLDERS


with description("the plugins a cdd home has Claude Code load") as self:
    with before.each:
        self.home = CddHome(Path(SPEC_FOLDERS.made()))
        self.claude_folder = Path(SPEC_FOLDERS.made())
        self.plugins = ClaudePlugins(self.home, self.claude_folder)

    with context("whose cdd plugin the home has not published"):
        with before.each:
            self.installed = self.plugins.install(self.home.marketplace.cdd_plugin)

        with it("should say the plugin is not published, rather than stop the install"):
            expect(self.installed).to(equal(PluginInstall(PluginInstall.NOT_PUBLISHED)))

        with it("should make no fixed folder leading nowhere"):
            expect((self.home.folder / CHAT_PLUGINS / "cdd").exists()).to(be_false)

        with it("should leave Claude Code's settings alone"):
            expect((self.claude_folder / "settings.json").exists()).to(be_false)

    with context("whose cdd plugin the home has published"):
        with before.each:
            self.home.marketplace.cdd_plugin.write_manifest({"name": "cdd", "version": "1.0.0"})
            self.installed = self.plugins.install(self.home.marketplace.cdd_plugin)

        with it("should have Claude Code watch the fixed folder from now on"):
            expect(self.installed).to(equal(PluginInstall(PluginInstall.NEWLY_WATCHED)))

        with it("should lead the fixed folder to the published plugin"):
            expect((self.home.folder / CHAT_PLUGINS / "cdd" / ".claude-plugin" / "plugin.json").is_file()).to(be_true)


def _watched(claude_folder: Path) -> list[str]:
    settings = json.loads((claude_folder / "settings.json").read_text(encoding="utf-8"))
    return [entry for entry in settings["env"][ClaudePlugins.WATCHED_FOLDERS].split(os.pathsep) if entry]


with description("the plugins a cdd home has Claude Code load, once the code it serves stops publishing a mod") as self:
    with before.each:
        self.home = CddHome(Path(SPEC_FOLDERS.made()))
        self.claude_folder = Path(SPEC_FOLDERS.made())
        self.plugins = ClaudePlugins(self.home, self.claude_folder)
        self.home.marketplace.cdd_plugin.write_manifest({"name": "cdd", "version": "1.0.0"})
        queue = self.home.marketplace.plugin("prompt-queue")
        queue.write_manifest({"name": "prompt-queue", "version": "0.1.0"})
        self.plugins.install(self.home.marketplace.cdd_plugin)
        self.plugins.install(queue)
        # Another home's folder, such as a throwaway one a spec run named, which this home leaves alone.
        self.foreign = str(Path(SPEC_FOLDERS.made()) / CHAT_PLUGINS / "board-of-another-home")
        settings = json.loads((self.claude_folder / "settings.json").read_text(encoding="utf-8"))
        settings["env"][ClaudePlugins.WATCHED_FOLDERS] += os.pathsep + self.foreign
        (self.claude_folder / "settings.json").write_text(json.dumps(settings), encoding="utf-8")
        shutil.rmtree(queue.folder)
        self.lines = self.plugins.withdraw_all_but([self.home.marketplace.cdd_plugin])

    with it("should say the mod is withdrawn"):
        expect(self.lines).to(equal(["prompt-queue: withdrawn, the code served no longer publishes it"]))

    with it("should take the mod's fixed folder away"):
        expect(os.path.lexists(self.home.folder / CHAT_PLUGINS / "prompt-queue")).to(be_false)

    with it("should have Claude Code stop watching it"):
        expect(_watched(self.claude_folder)).not_to(contain(str(self.home.folder / CHAT_PLUGINS / "prompt-queue")))

    with it("should keep watching the plugins the home still publishes"):
        expect(_watched(self.claude_folder)).to(contain(str(self.home.folder / CHAT_PLUGINS / "cdd")))

    with it("should leave another home's folders as they are"):
        expect(_watched(self.claude_folder)).to(contain(self.foreign))
