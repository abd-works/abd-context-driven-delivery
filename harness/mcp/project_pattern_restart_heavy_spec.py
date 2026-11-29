"""A restart of the cdd server runs a project's own pattern on its code as it is now, as it does CDD's: a tool added to
the pattern's module after the project was first served is listed once the server restarts. Heavy: a restart imports
the whole checkout again."""

import shutil
import tempfile
from pathlib import Path

from expects import contain, equal, expect
from mamba import after, before, context, description, it

import harness.hooks  # noqa: F401 - registers the hook channel with the installer, as the server does
from harness.mcp.mcp_server import McpHost, ProjectToolsets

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


def _listed(host: McpHost, project: Path) -> list[str]:
    return [tool["name"] for tool in host.tools_listed_for(project)]


with description("a cdd server restarted after a project's own pattern changed"):
    with before.all:
        self.folder = Path(tempfile.mkdtemp(prefix="cdd-pattern-restart-"))
        self.project = self.folder / "acme"
        shutil.copytree(_ACME, self.project)
        self.host = McpHost(ProjectToolsets.of_refs((_LERN,)))
        self.before = _listed(self.host, self.project)
        module = self.project / "guidelines" / "acme_domain_driven" / "acme_domain_driven.py"
        module.write_text(module.read_text(encoding="utf-8").replace(_TOOLSET_IMPORT, _TOOL_IMPORTS) + _ADDED_TOOL, encoding="utf-8")
        self.restarted = self.host.restart()
        self.after = _listed(self.host, self.project)

    with after.all:
        shutil.rmtree(self.folder, ignore_errors=True)

    with context("with the tool added to the pattern's module"):
        with it("should not have listed it before the restart"):
            expect("acme-domain-driven.acme_version" in self.before).to(equal(False))

        with it("should say it restarted"):
            expect(self.restarted["is_restarted"]).to(equal(True))

        with it("should list it after the restart"):
            expect(self.after).to(contain("acme-domain-driven.acme_version"))

        with it("should answer it from the module as it is now"):
            expect(self.host.dispatch("acme-domain-driven.acme_version", {}, self.project)).to(equal("second"))
