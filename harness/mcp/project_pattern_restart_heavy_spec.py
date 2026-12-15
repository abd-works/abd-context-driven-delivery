"""A restart of the cdd server runs a project's own pattern on its code as it is now, as it does CDD's: a tool added to
the pattern's module after the project was first served answers once a chat restarts the server. Heavy: this starts a
real front door and cdd servers from a throwaway cdd home, and the restart starts a new server behind the door."""

import shutil
from pathlib import Path

from expects import contain, equal, expect
from mamba import after, before, context, description, it

from harness.mcp.spec_support import SpecChat, SpecServer, UserHome
from space.session.spec_support.spec_folders import SPEC_FOLDERS
from space.session.spec_support.copied_tree import copy_tree

# A project that keeps acme_domain_driven in its guidelines folder and lists it.
_ACME = Path(__file__).resolve().parents[1] / "graph" / "_examples" / "project_guidelines"
_LERN = "cdd_guidance.patterns.lern_domain_driven.lern_domain_driven:LernDomainDriven"
_ADDED_TOOL = '''

    @mcp
    @agent_tool
    def acme_version(self) -> str:
        """Which version of the pattern's module the server runs."""
        return "second"
'''
_TOOLSET_IMPORT = "from harness.agent_tools.agent_tools import agent_toolset"
_TOOL_IMPORTS = _TOOLSET_IMPORT + ", agent_tool\nfrom harness.mcp.mcp_annotations import mcp"


with description("a cdd server restarted after a project's own pattern changed"):
    with before.all:
        self.user_home = UserHome()
        self.user_home.enter()
        self.folder = Path(SPEC_FOLDERS.made(prefix="pattern-restart-"))
        self.project = self.folder / "acme"
        copy_tree(_ACME, self.project)
        self.server = SpecServer((_LERN,))
        self.server.start()
        self.chat = SpecChat(self.server, self.project)
        _, self.before = self.chat.call("acme-domain-driven.acme_version")
        module = self.project / "guidelines" / "acme_domain_driven" / "acme_domain_driven.py"
        module.write_text(module.read_text(encoding="utf-8").replace(_TOOLSET_IMPORT, _TOOL_IMPORTS) + _ADDED_TOOL, encoding="utf-8")
        self.restarted = self.chat.answer("cdd.restart")

    with after.all:
        self.server.stop()
        self.user_home.leave()
        shutil.rmtree(self.folder, ignore_errors=True)

    with context("with the tool added to the pattern's module"):
        with it("should not have answered it before the restart"):
            expect(self.before).to(contain("acme-domain-driven.acme_version"))

        with it("should say it restarted"):
            expect(self.restarted["is_restarted"]).to(equal(True))

        with it("should answer it from the module as it is now"):
            expect(self.chat.answer("acme-domain-driven.acme_version")).to(equal("second"))
