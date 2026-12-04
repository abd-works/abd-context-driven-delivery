"""Mamba spec: Claude Code is had to load each plugin a cdd home's marketplace publishes from the home's fixed folder for
it. A plugin is a convenience on top of the install, so one the home has not published is a miss the install says,
never an error that stops the install: an install run with CDD_HOME naming a throwaway home, as a spec run leaves it,
found no published cdd plugin there and stopped on the junction it could not make (WinError 3)."""

import tempfile
from pathlib import Path

from expects import be_false, be_true, equal, expect
from mamba import before, context, description, it

from harness.mcp.cdd_home import CddHome
from harness.mcp.claude_plugins import CHAT_PLUGINS, ClaudePlugins, PluginInstall


with description("the plugins a cdd home has Claude Code load") as self:
    with before.each:
        self.home = CddHome(Path(tempfile.mkdtemp()))
        self.claude_folder = Path(tempfile.mkdtemp())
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
