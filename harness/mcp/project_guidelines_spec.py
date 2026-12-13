"""The guidelines the cdd server serves each project it answers: the patterns CDD ships that the project's
.context/config.json lists, and the patterns the project keeps in its own guidelines folder, which no other project
the same server answers is served."""

import shutil
from pathlib import Path

from expects import contain, equal, expect
from mamba import after, before, context, description, it

import harness.hooks  # noqa: F401 - registers the hook channel with the installer, as the server does
from harness.mcp.mcp_server import McpHost, ProjectToolsets
from space.session.spec_support.spec_folders import SPEC_FOLDERS
from space.session.spec_support.copied_tree import copy_tree

# A project that keeps acme_domain_driven in its guidelines folder and does not list lern_domain_driven.
_ACME = Path(__file__).resolve().parents[1] / "graph" / "_examples" / "project_guidelines"
_LERN = "cdd_guidance.patterns.lern_domain_driven.lern_domain_driven:LernDomainDriven"
_LERN_INSTRUCTIONS = "lern-domain-driven.instructions"
_ACME_INSTRUCTIONS = "acme-domain-driven.instructions"


with description("the guidelines the cdd server serves a project"):
    with before.all:
        self.folder = Path(SPEC_FOLDERS.made(prefix="served-guidelines-"))
        self.acme = self.folder / "acme"
        copy_tree(_ACME, self.acme)
        self.other = self.folder / "other"
        self.other.mkdir()
        self.host = McpHost(ProjectToolsets.of_refs((_LERN,)))

    with after.all:
        shutil.rmtree(self.folder, ignore_errors=True)

    with context("with a project that keeps its own pattern and leaves the LERN pattern out of its list"):
        with it("should list its own pattern's instructions"):
            expect([tool["name"] for tool in self.host.tools_listed_for(self.acme)]).to(contain(_ACME_INSTRUCTIONS))

        with it("should not list the LERN pattern's instructions"):
            expect(_LERN_INSTRUCTIONS in [tool["name"] for tool in self.host.tools_listed_for(self.acme)]).to(equal(False))

        with it("should answer with its own pattern's guidance"):
            expect(str(self.host.dispatch(_ACME_INSTRUCTIONS, {}, self.acme))).to(contain("root-saves-itself"))

    with context("with another project the same server answers"):
        with it("should list the LERN pattern's instructions"):
            expect([tool["name"] for tool in self.host.tools_listed_for(self.other)]).to(contain(_LERN_INSTRUCTIONS))

        with it("should not list the first project's pattern"):
            expect(_ACME_INSTRUCTIONS in [tool["name"] for tool in self.host.tools_listed_for(self.other)]).to(equal(False))

    with context("with a project whose own pattern does not import"):
        with before.all:
            self.broken = self.folder / "broken"
            copy_tree(_ACME, self.broken)
            self.module = self.broken / "guidelines" / "acme_domain_driven" / "acme_domain_driven.py"
            self.module.write_text("def unfinished(:\n", encoding="utf-8")
            (self.broken / ".context" / "config.json").write_text(
                '{"guidelines_folder": "guidelines", "guidelines": ["acme_domain_driven", "lern_domain_driven"]}', encoding="utf-8"
            )
            self.listed = [tool["name"] for tool in self.host.tools_listed_for(self.broken)]

        with it("should list the LERN pattern's instructions its list names"):
            expect(self.listed).to(contain(_LERN_INSTRUCTIONS))

        with it("should record the pattern that does not import, naming its module"):
            skipped = self.host._server_for(self.broken.resolve()).skipped.as_data
            expect([item["reason"] for item in skipped]).to(contain(f"{self.module.resolve()}: SyntaxError: invalid syntax (acme_domain_driven.py, line 1)"))

    with context("with a project whose config.json does not parse"):
        with before.all:
            self.malformed = self.folder / "malformed"
            (self.malformed / ".context").mkdir(parents=True)
            self.config = self.malformed / ".context" / "config.json"
            self.config.write_text('{ "guidelines": ["stories",', encoding="utf-8")
            self.listed = [tool["name"] for tool in self.host.tools_listed_for(self.malformed)]

        with it("should still list the built-in ping"):
            expect(self.listed).to(contain("cdd.ping"))

        with it("should leave out every pattern"):
            expect(_LERN_INSTRUCTIONS in self.listed).to(equal(False))

        with it("should record why, naming the config file"):
            skipped = self.host._server_for(self.malformed.resolve()).skipped.as_data
            expect([item["reason"] for item in skipped][0]).to(contain(str(self.config.resolve())))

    with context("with a project whose list changes while the server answers it"):
        with before.all:
            self.changing = self.folder / "changing"
            copy_tree(_ACME, self.changing)
            self.host.tools_listed_for(self.changing)
            (self.changing / ".context" / "config.json").write_text(
                '{"guidelines_folder": "guidelines", "guidelines": ["stories", "ddd", "lern_domain_driven"]}', encoding="utf-8"
            )
            self.listed = [tool["name"] for tool in self.host.tools_listed_for(self.changing)]

        with it("should list the pattern its list now names"):
            expect(self.listed).to(contain(_LERN_INSTRUCTIONS))

        with it("should no longer list the pattern its list left"):
            expect(_ACME_INSTRUCTIONS in self.listed).to(equal(False))

        with it("should answer a call of the pattern its list now names"):
            expect(str(self.host.dispatch(_LERN_INSTRUCTIONS, {}, self.changing))).to(contain("LERN"))
