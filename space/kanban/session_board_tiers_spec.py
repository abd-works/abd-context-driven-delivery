"""The board's domain tier on a throwaway project: what a scenario's chats read is its own, never the person's. A chat
looks for its transcript in Claude Code's projects folder, which on the person's machine holds every chat they have had,
so a scenario that read it would depend on their history and scan hundreds of folders for each chat it checks in."""

import os
from pathlib import Path

from expects import be_false, be_true, equal, expect
from mamba import after, before, context, description, it

from harness.process.claude_chat_process import claude_config_folder
from space.kanban.session_board_tiers import DomainTier

with description("the board's domain tier") as self:
    with before.each:
        self.before = os.environ.get("CLAUDE_CONFIG_DIR")
        self.world = DomainTier().open()
        self.folder = claude_config_folder()

    with after.each:
        DomainTier().close(self.world)

    with context("while a scenario runs"):
        with it("should keep Claude Code's settings folder in a throwaway folder of its own"):
            expect(Path(os.environ["CDD_CHATS_FOLDER"]) in self.folder.parents).to(be_true)

        with it("should never read the person's Claude Code settings folder"):
            expect(self.folder == Path.home() / ".claude").to(be_false)

    with context("once the scenario is closed"):
        with it("should give back the settings folder named before it"):
            DomainTier().close(self.world)
            after_close = os.environ.get("CLAUDE_CONFIG_DIR")
            self.world = DomainTier().open()
            expect(after_close).to(equal(self.before))
