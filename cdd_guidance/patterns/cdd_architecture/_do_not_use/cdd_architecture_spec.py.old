"""The CDD architecture pattern: guidance, rules, and templates."""

import os
import re
from pathlib import Path

from expects import be_a, be_true, contain, equal, expect
from mamba import before, context, description, it

from cdd_guidance.patterns.cdd_architecture.cdd_architecture import CddArchitecture
from cdd_guidance.patterns.lern_domain_driven.lern_domain_driven import LernDomainDriven
from harness.guidance.rule import RulesCollection

_MODULE_DIR = Path(__file__).resolve().parent
_MARKDOWN = (_MODULE_DIR / "cdd_architecture.md").read_text(encoding="utf-8")
_RULE_SLUGS = re.findall(r"^- \*\*`([a-z0-9-]+)`\*\*", _MARKDOWN, re.M)
_TEMPLATES = (
    "src/cdd/cdd-routes.ts",
    "src/{context}/{object}/{object}-client.tsx",
    "practice/domain-md.md",
    "practice/domain-toolset.py",
    "practice/domain-examples.md",
)
_REPOSITORY = _MODULE_DIR.parents[2]
# The folders whose code an application keeps by hand; generated adapters, built pages, templates and examples are not.
_APPLICATION_ROOTS = ("space", "cdd_guidance", "harness", "tools")
_NOT_APPLICATION_CODE = {"node_modules", "dist", ".git", "language-adapters", "templates", "_examples", "fixtures", ".context", "__pycache__"}


def _application_clients_extending_generated() -> list[str]:
    """Each application's client file, `*-client.ts` or `*-client.tsx`, that extends a generated `{Object}ClientGenerated`."""
    extending = []
    for root in _APPLICATION_ROOTS:
        for folder, folders, files in os.walk(_REPOSITORY / root):
            folders[:] = [each for each in folders if each not in _NOT_APPLICATION_CODE]
            for name in files:
                path = Path(folder) / name
                if re.search(r"-client\.tsx?$", name) and re.search(r"extends \w*ClientGenerated\b", path.read_text(encoding="utf-8")):
                    extending.append(path.relative_to(_REPOSITORY).as_posix())
    return sorted(extending)


with description("a CDD architecture pattern"):
    with context("that has been constructed"):
        with before.all:
            self.pattern = CddArchitecture()

        with it("should work in python"):
            expect(self.pattern.format).to(equal("python"))

        with it("should be named cdd_architecture"):
            expect(self.pattern.pattern).to(equal("cdd_architecture"))

        with it("should leave the other patterns in typescript"):
            expect(LernDomainDriven().format).to(equal("typescript"))

    with context("whose guidance has been read"):
        with it("should list the components of a practice"):
            for component in ("| Practice class |", "| Practice document |", "| Node schema |", "| Practice formats |", "| Graph reading |"):
                expect(_MARKDOWN).to(contain(component))

        with it("should list the edges between the components"):
            for edge in ("`describedBy`", "`formats`", "`reading`", "`declares`"):
                expect(_MARKDOWN).to(contain(edge))

        with it("should list the reads of a model's text that stay, with their reasons"):
            expect(_MARKDOWN).to(contain("### Reads of a model's text that stay"))

        with it("should keep the scaffold-vs-patch guidance of a new practice"):
            expect(_MARKDOWN).to(contain("`scaffold-vs-patch`"))

        with it("should have a drawing of the components beside it"):
            expect((_MODULE_DIR / "cdd_architecture.drawio").is_file()).to(be_true)

        with it("should keep the domain in Python"):
            expect(_MARKDOWN).to(contain("The domain, its rules, and its state stay in Python"))

        with it("should make every MCP call on the server"):
            expect(_MARKDOWN).to(contain("**Every MCP call is made on the server.**"))

        with it("should give each object its own classes, with no god connector"):
            expect(_MARKDOWN).to(contain("Each domain object has its own classes"))

        with it("should name every layer from the domain to the connection"):
            for layer in ("| Domain |", "| Tool |", "| Contract |", "| Annotation |", "| Language adapter |", "| Connection |"):
                expect(_MARKDOWN).to(contain(layer))

        with it("should deploy the adapter as an installer channel"):
            expect(_MARKDOWN).to(contain("### The language adapter is a deployment target"))

        with it("should keep lowdb for what CDD does not own"):
            expect(_MARKDOWN).to(contain("**lowdb is for state CDD does not own.**"))

    # A pattern is followed while code is written, so its instructions name the node tools of each practice its graph
    # overlay works on (its practices/ folders), as each implementation fidelity's do.
    with context("whose instructions an agent reads"):
        with it("should name the node tools of each practice it works on"):
            expect(CddArchitecture().instructions).to(contain("#### Node tools", "`ooad-class.new_member`", "`epic.new_story`"))

        with it("should say to use them first and to report a tool that fails or is missing"):
            expect(CddArchitecture().instructions).to(contain("through these MCP tools first", "`mcp-fail-loud`"))

        with it("should name DDD's domain class tools in the Claude Code mod pattern, which works on DDD"):
            from cdd_guidance.patterns.cdd_claude_mod.cdd_claude_mod import CddClaudeMod

            expect(CddClaudeMod().instructions).to(contain("`domain-class.new_member`"))

    with context("whose rules collection injects on matching paths"):
        with before.all:
            self.rules = CddArchitecture().rules

        with it("should load shared rules as a RulesCollection"):
            expect(self.rules).to(be_a(RulesCollection))

        with it("should load every rule the markdown states"):
            expect(len(list(self.rules))).to(equal(len(_RULE_SLUGS)))

    with context("whose templates are scaffolded"):
        with it("should have every template the guidance names"):
            for template in _TEMPLATES:
                expect((_MODULE_DIR / "templates" / template).is_file()).to(be_true)

        with it("should teach a page's client to hold the generated client and compose it, in every template and example, never to extend it"):
            taught = [_MODULE_DIR / "templates" / "README.md", _MODULE_DIR / "templates" / "src/{context}/{object}/{object}-client.tsx",
                      _MODULE_DIR / "_examples" / "examples.md", _MODULE_DIR.parent / "lern_domain_driven" / "lern_domain_driven.md"]
            extending = [str(path.name) for path in taught if re.search(r"extends \S*ClientGenerated", path.read_text(encoding="utf-8"))]
            expect(extending).to(equal([]))

        with it("should find no application client that extends its generated client, but the Board's three waiting on its own refactor"):
            # Card 997752a83274 holds the Board's clients until its one domain pass (the person, 2026-12-16).
            waiting = ["space/kanban/app/src/kanban/backlog-item/backlog-item-client.tsx", "space/kanban/app/src/kanban/board/board-client.tsx",
                       "space/kanban/app/src/kanban/ticket/fidelity-progress-client.ts"]
            expect(_application_clients_extending_generated()).to(equal(waiting))
