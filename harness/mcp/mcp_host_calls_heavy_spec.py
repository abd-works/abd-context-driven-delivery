"""The reads the Graph app's page sends again, held to the marks of every toolset the cdd server enrols: loading every
toolset of the repository takes seconds, so these examples are heavy; the page's list and how its server's routes are
read are proved in mcp_host_calls_spec.py."""
from expects import equal, expect
from mamba import before, context, description, it

from harness.mcp.examples.panel_reads_examples import PanelReads
from harness.mcp.mcp_server import ProjectToolsets
from harness.mcp.examples.server_lanes_examples import CHECKOUT_REPO

# A read the page sends again is one a call can make twice with the same outcome, which the server marks @idempotent, so
# a restart that cuts one off answers it again (review of card 6d5bbd5793f6).
with description("the reads the Graph app's page sends again when they get no answer") as self:
    with context("held to the marks of every toolset the server enrols"):
        with before.all:
            self.reads = PanelReads.of_app()
            self.toolsets = ProjectToolsets.of_repo(CHECKOUT_REPO)

        with it("should each be a tool the server marks @idempotent"):
            expect([tool for tool in self.reads.tools if not self.toolsets.is_idempotent(tool)]).to(equal([]))

        with it("should hold every tool the server marks @idempotent that the page's server serves"):
            marked = [name for name in self.toolsets.tools if self.toolsets.is_idempotent(name) and self.reads.served(name)]
            expect(sorted(set(marked) - set(self.reads.tools))).to(equal([]))
