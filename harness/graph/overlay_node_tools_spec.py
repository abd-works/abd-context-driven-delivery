"""The node tools of an overlay's schema, made from the schema alone and served as every annotated toolset's are: one
toolset for each node type that is not generated, named by the type in kebab case, with a ``new_<child>`` for each type
its ``owns:`` ends name, ``show``, and ``new`` on a type nothing owns."""

import shutil
from pathlib import Path

from expects import be_true, contain, equal, expect, have_keys, raise_error
from mamba import after, before, description, it

from harness.graph.overlay_node_tools import OverlayNodeTools
from harness.graph.pattern_node import ItemNotHeld, NodeAlreadyHeld, OwnerNotHeld
from harness.mcp.mcp_server import ProjectToolsets
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_REFERENCE = "harness.graph.overlay_node_tools:OverlayNodeTools"


def _tool(toolsets: ProjectToolsets, published: str, project: Path, **arguments):
    return toolsets.enrolled(published).invoke(arguments, project=project)


with description("the CDD overlay's node tools") as self:
    with before.all:
        self.toolsets = ProjectToolsets.of_refs((_REFERENCE,))

    with it("should serve one toolset for each node type of the CDD overlay that is not generated"):
        slugs = {toolset.slug for toolset in OverlayNodeTools().child_toolsets()}
        expect(slugs).to(contain("cdd-overlay", "cdd-practice-overlay", "cdd-overlay-node-type"))
        expect("cdd-overlay-generated-edits" in slugs).to(equal(False))

    with it("should publish a new_ tool for each type the node type's owns: ends name"):
        expect(self.toolsets.tools).to(have_keys("cdd-overlay.new_cdd_practice_overlay", "cdd-practice-overlay.new_cdd_overlay_node_type"))

    with it("should publish a new tool on a type nothing owns"):
        expect(self.toolsets.tools).to(have_keys("cdd-overlay.new"))

    with it("should take the child's fields as the new_ tool's arguments"):
        schema = self.toolsets.enrolled("cdd-practice-overlay.new_cdd_overlay_node_type").input_schema
        expect(schema["properties"]).to(have_keys("node", "name", "fields", "constraints"))

    with it("should take a path placeholder no field fills as an argument"):
        schema = self.toolsets.enrolled("cdd-practice-overlay.new_cdd_overlay_rule").input_schema
        expect(schema["properties"]).to(have_keys("file"))

    with description("called on a project"):
        with before.each:
            self.project = Path(SPEC_FOLDERS.made(prefix="overlay-tools-"))

        with after.each:
            shutil.rmtree(self.project, ignore_errors=True)

        with it("should make the overlay's folder"):
            _tool(self.toolsets, "cdd-overlay.new", self.project, name="demo_tool")
            expect((self.project / "cdd_guidance/patterns/demo_tool").is_dir()).to(be_true)

        with it("should write a practice overlay's schema with its header lines as comments"):
            _tool(self.toolsets, "cdd-overlay.new", self.project, name="demo_tool")
            _tool(self.toolsets, "cdd-overlay.new_cdd_practice_overlay", self.project, node="demo_tool", practice="clean_engineering", schema="model/schema.yaml",
                  header=["demo_tool overlay on clean_engineering.", "", "  owns: written under this node"])
            written = (self.project / "cdd_guidance/patterns/demo_tool/practices/clean_engineering/model/schema.yaml").read_text(encoding="utf-8")
            expect(written).to(equal("# demo_tool overlay on clean_engineering.\n#\n#   owns: written under this node\n"))

        with it("should write a node type's comments under its key"):
            _tool(self.toolsets, "cdd-overlay.new", self.project, name="demo_tool")
            _tool(self.toolsets, "cdd-overlay.new_cdd_practice_overlay", self.project, node="demo_tool", practice="clean_engineering", schema="model/schema.yaml")
            _tool(self.toolsets, "cdd-practice-overlay.new_cdd_overlay_node_type", self.project, node="demo_tool/clean_engineering", name="demoView", refinesType="class",
                  comments=["recognised by: a file named {object}-view.tsx"])
            written = (self.project / "cdd_guidance/patterns/demo_tool/practices/clean_engineering/model/schema.yaml").read_text(encoding="utf-8")
            expect(written).to(contain("demoView:\n  # recognised by: a file named {object}-view.tsx\n  - is: class"))

        with it("should add a node type at the end of its practice overlay's schema"):
            _tool(self.toolsets, "cdd-overlay.new", self.project, name="demo_tool")
            _tool(self.toolsets, "cdd-overlay.new_cdd_practice_overlay", self.project, node="demo_tool", practice="clean_engineering", schema="model/schema.yaml")
            _tool(self.toolsets, "cdd-practice-overlay.new_cdd_overlay_node_type", self.project, node="demo_tool/clean_engineering", name="demoView", refinesType="class", isGenerated=False, fields=["name: string"])
            written = (self.project / "cdd_guidance/patterns/demo_tool/practices/clean_engineering/model/schema.yaml").read_text(encoding="utf-8")
            expect(written).to(contain("demoView:\n  - is: class", "  - isGenerated: false", "  - name: string"))

        with it("should refuse a node type its practice overlay already holds"):
            _tool(self.toolsets, "cdd-overlay.new", self.project, name="demo_tool")
            _tool(self.toolsets, "cdd-overlay.new_cdd_practice_overlay", self.project, node="demo_tool", practice="clean_engineering", schema="model/schema.yaml")
            _tool(self.toolsets, "cdd-practice-overlay.new_cdd_overlay_node_type", self.project, node="demo_tool/clean_engineering", name="demoView")
            again = lambda: _tool(self.toolsets, "cdd-practice-overlay.new_cdd_overlay_node_type", self.project, node="demo_tool/clean_engineering", name="demoView")
            expect(again).to(raise_error(NodeAlreadyHeld))

        with it("should refuse a child of an owner that is not there"):
            missing = lambda: _tool(self.toolsets, "cdd-overlay.new_cdd_practice_overlay", self.project, node="no_tool", practice="clean_engineering", schema="model/schema.yaml")
            expect(missing).to(raise_error(OwnerNotHeld))

        with it("should write a rule class in the file its call names"):
            _tool(self.toolsets, "cdd-overlay.new", self.project, name="demo_tool")
            _tool(self.toolsets, "cdd-overlay.new_cdd_practice_overlay", self.project, node="demo_tool", practice="clean_engineering", schema="model/schema.yaml")
            _tool(self.toolsets, "cdd-practice-overlay.new_cdd_overlay_rule", self.project, node="demo_tool/clean_engineering", name="ViewsHeld", slug="views-held", judges=["demoView"], file="views_held")
            written = (self.project / "cdd_guidance/patterns/demo_tool/practices/clean_engineering/rules/views_held.py").read_text(encoding="utf-8")
            expect(written).to(contain('class ViewsHeld(PracticeGraphRule):', 'node_types = ("demoView",)'))

        with it("should show a node it finds by its path identity"):
            _tool(self.toolsets, "cdd-overlay.new", self.project, name="demo_tool")
            _tool(self.toolsets, "cdd-overlay.new_cdd_practice_overlay", self.project, node="demo_tool", practice="clean_engineering", schema="model/schema.yaml")
            shown = _tool(self.toolsets, "cdd-practice-overlay.show", self.project, node="demo_tool/clean_engineering")
            expect(shown["type"]).to(equal("cddPracticeOverlay"))

        with it("should write a rule file that imports what its classes stand on, once for every rule in it"):
            _tool(self.toolsets, "cdd-overlay.new", self.project, name="demo_tool")
            _tool(self.toolsets, "cdd-overlay.new_cdd_practice_overlay", self.project, node="demo_tool", practice="clean_engineering", schema="model/schema.yaml")
            for name, slug in (("ViewsHeld", "views-held"), ("ViewsThin", "views-thin")):
                _tool(self.toolsets, "cdd-practice-overlay.new_cdd_overlay_rule", self.project, node="demo_tool/clean_engineering", name=name, slug=slug, judges=["demoView"], file="views_held")
            written = (self.project / "cdd_guidance/patterns/demo_tool/practices/clean_engineering/rules/views_held.py").read_text(encoding="utf-8")
            held: dict = {}
            exec(compile(written, "views_held.py", "exec"), held)
            expect([held["ViewsHeld"].slug, held["ViewsThin"].slug, written.count("import PracticeGraphRule")]).to(equal(["views-held", "views-thin", 1]))

        # Card 0a1680370efc: the second rule of a file was set one blank line below the first, where Python sets classes
        # two apart.
        with it("should set each rule of a file two blank lines below the one above it"):
            _tool(self.toolsets, "cdd-overlay.new", self.project, name="demo_tool")
            _tool(self.toolsets, "cdd-overlay.new_cdd_practice_overlay", self.project, node="demo_tool", practice="clean_engineering", schema="model/schema.yaml")
            for name, slug in (("ViewsHeld", "views-held"), ("ViewsThin", "views-thin")):
                _tool(self.toolsets, "cdd-practice-overlay.new_cdd_overlay_rule", self.project, node="demo_tool/clean_engineering", name=name, slug=slug, judges=["demoView"], file="views_held")
            written = (self.project / "cdd_guidance/patterns/demo_tool/practices/clean_engineering/rules/views_held.py").read_text(encoding="utf-8")
            expect(written).to(contain('    node_types = ("demoView",)\n\n\nclass ViewsThin(PracticeGraphRule):'))

        # Card 0a1680370efc: a node type's template writes its rules under rules:, but no tool added one.
        with it("should add a rule's slug under the node type's rules:"):
            _tool(self.toolsets, "cdd-overlay.new", self.project, name="demo_tool")
            _tool(self.toolsets, "cdd-overlay.new_cdd_practice_overlay", self.project, node="demo_tool", practice="clean_engineering", schema="model/schema.yaml")
            _tool(self.toolsets, "cdd-practice-overlay.new_cdd_overlay_node_type", self.project, node="demo_tool/clean_engineering", name="demoView", refinesType="class",
                  constraints=["name is its file's name"])
            _tool(self.toolsets, "cdd-overlay-node-type.add_to_rules", self.project, node="demo_tool/clean_engineering/demoView", rules=["views-held"])
            written = (self.project / "cdd_guidance/patterns/demo_tool/practices/clean_engineering/model/schema.yaml").read_text(encoding="utf-8")
            expect(written).to(contain("  where:\n    - name is its file's name\n  rules:\n    - views-held\n"))

        with it("should write a Python helper module in the overlay's folder and a TypeScript one in its web folder"):
            _tool(self.toolsets, "cdd-overlay.new", self.project, name="demo_tool")
            _tool(self.toolsets, "cdd-overlay.new_cdd_overlay_python_helper_module", self.project, node="demo_tool", helper="view_typing")
            _tool(self.toolsets, "cdd-overlay.new_cdd_overlay_typescript_helper_module", self.project, node="demo_tool", helper="view-examples")
            folder = self.project / "cdd_guidance/patterns/demo_tool"
            expect([(folder / "view_typing.py").is_file(), (folder / "web/view-examples.ts").is_file()]).to(equal([True, True]))

    with description("an overlay renamed, called on a project"):
        with before.each:
            self.project = Path(SPEC_FOLDERS.made(prefix="overlay-rename-"))
            _tool(self.toolsets, "cdd-overlay.new", self.project, name="demo_tool")
            _tool(self.toolsets, "cdd-overlay.new_cdd_overlay_document", self.project, node="demo_tool")
            self.patterns = self.project / "cdd_guidance/patterns"

        with after.each:
            shutil.rmtree(self.project, ignore_errors=True)

        with it("should move its folder and the document named after it"):
            _tool(self.toolsets, "cdd-overlay.rename", self.project, node="demo_tool", name="demo_pattern")
            expect([(self.patterns / "demo_tool").exists(), (self.patterns / "demo_pattern/demo_pattern.md").is_file()]).to(equal([False, True]))

        with it("should answer the overlay at its new path identity"):
            shown = _tool(self.toolsets, "cdd-overlay.rename", self.project, node="demo_tool", name="demo_pattern")
            expect([shown["node"], shown["folder"]]).to(equal(["demo_pattern", "cdd_guidance/patterns/demo_pattern"]))

        with it("should carry another overlay's link to its document"):
            _tool(self.toolsets, "cdd-overlay.new", self.project, name="other_tool")
            _tool(self.toolsets, "cdd-overlay.new_cdd_overlay_document", self.project, node="other_tool")
            _tool(self.toolsets, "cdd-overlay-document.new_cdd_overlay_section", self.project, node="other_tool/cddOverlayDocument", heading="Overview",
                  text="Builds on [demo_tool.md](../demo_tool/demo_tool.md).")
            _tool(self.toolsets, "cdd-overlay.rename", self.project, node="demo_tool", name="demo_pattern")
            written = (self.patterns / "other_tool/other_tool.md").read_text(encoding="utf-8")
            expect(written).to(contain("Builds on [demo_pattern.md](../demo_pattern/demo_pattern.md)."))

        with it("should refuse a name another overlay holds, moving nothing"):
            _tool(self.toolsets, "cdd-overlay.new", self.project, name="other_tool")
            taken = lambda: _tool(self.toolsets, "cdd-overlay.rename", self.project, node="demo_tool", name="other_tool")
            expect(taken).to(raise_error(NodeAlreadyHeld))
            expect((self.patterns / "demo_tool/demo_tool.md").is_file()).to(be_true)

    with description("a node type's comments, called on a project"):
        with before.each:
            self.project = Path(SPEC_FOLDERS.made(prefix="overlay-comments-"))
            _tool(self.toolsets, "cdd-overlay.new", self.project, name="demo_tool")
            _tool(self.toolsets, "cdd-overlay.new_cdd_practice_overlay", self.project, node="demo_tool", practice="clean_engineering", schema="model/schema.yaml")
            self.schema = self.project / "cdd_guidance/patterns/demo_tool/practices/clean_engineering/model/schema.yaml"

        with after.each:
            shutil.rmtree(self.project, ignore_errors=True)

        with it("should add each line after the comments the node type holds"):
            _tool(self.toolsets, "cdd-practice-overlay.new_cdd_overlay_node_type", self.project, node="demo_tool/clean_engineering", name="demoView", refinesType="class",
                  comments=["recognised by: a view file"])
            _tool(self.toolsets, "cdd-overlay-node-type.add_to_comments", self.project, node="demo_tool/clean_engineering/demoView", comments=["such as session-view.tsx"])
            expect(self.schema.read_text(encoding="utf-8")).to(contain("demoView:\n  # recognised by: a view file\n  # such as session-view.tsx\n  - is: class"))

        with it("should add the first comment under the node type's key"):
            _tool(self.toolsets, "cdd-practice-overlay.new_cdd_overlay_node_type", self.project, node="demo_tool/clean_engineering", name="demoView", refinesType="class")
            _tool(self.toolsets, "cdd-practice-overlay.new_cdd_overlay_node_type", self.project, node="demo_tool/clean_engineering", name="demoClient", refinesType="class")
            _tool(self.toolsets, "cdd-overlay-node-type.add_to_comments", self.project, node="demo_tool/clean_engineering/demoClient", comments=["recognised by: a client file"])
            expect(self.schema.read_text(encoding="utf-8")).to(contain("demoView:\n  - is: class", "demoClient:\n  # recognised by: a client file\n  - is: class"))

        with it("should refuse a node type the practice overlay does not hold"):
            missing = lambda: _tool(self.toolsets, "cdd-overlay-node-type.add_to_comments", self.project, node="demo_tool/clean_engineering/noView", comments=["x"])
            expect(missing).to(raise_error(OwnerNotHeld))

    # Card 0a1680370efc: no served tool edited a practice overlay's header, nor removed a practice overlay, though
    # cdd_overlay's schema gives every type a remove and the header is a list field of its schema.
    with description("a practice overlay's header and its removal, called on a project"):
        with before.each:
            self.project = Path(SPEC_FOLDERS.made(prefix="overlay-header-"))
            _tool(self.toolsets, "cdd-overlay.new", self.project, name="demo_tool")
            _tool(self.toolsets, "cdd-overlay.new_cdd_practice_overlay", self.project, node="demo_tool", practice="clean_engineering", schema="model/schema.yaml",
                  header=["demo_tool overlay on clean_engineering.", "", " two spaces after the #"])
            _tool(self.toolsets, "cdd-practice-overlay.new_cdd_overlay_node_type", self.project, node="demo_tool/clean_engineering", name="demoView", refinesType="class",
                  comments=["recognised by: a view file"])
            self.schema = self.project / "cdd_guidance/patterns/demo_tool/practices/clean_engineering/model/schema.yaml"
            self.node = "demo_tool/clean_engineering"

        with after.each:
            shutil.rmtree(self.project, ignore_errors=True)

        with it("should publish the header's edit_in and add_to, and remove"):
            expect(self.toolsets.tools).to(have_keys("cdd-practice-overlay.edit_in_header", "cdd-practice-overlay.add_to_header", "cdd-practice-overlay.remove"))

        with it("should write the header line at a position again, the node types' comments left as they are"):
            _tool(self.toolsets, "cdd-practice-overlay.edit_in_header", self.project, node=self.node, position=3, item="one space after the #")
            expect(self.schema.read_text(encoding="utf-8")).to(contain(
                "# demo_tool overlay on clean_engineering.\n#\n# one space after the #\n\n\ndemoView:\n  # recognised by: a view file\n  - is: class"))

        with it("should add a header line after the header lines it holds"):
            _tool(self.toolsets, "cdd-practice-overlay.add_to_header", self.project, node=self.node, header=["Extend only."])
            expect(self.schema.read_text(encoding="utf-8")).to(contain("#  two spaces after the #\n# Extend only.\n\n\ndemoView:"))

        with it("should remove its folder and answer what was removed"):
            removed = _tool(self.toolsets, "cdd-practice-overlay.remove", self.project, node=self.node)
            expect([removed["removed"], (self.project / "cdd_guidance/patterns/demo_tool/practices/clean_engineering").exists()]).to(
                equal(["cdd_guidance/patterns/demo_tool/practices/clean_engineering", False]))

        with it("should refuse a practice overlay the project does not hold, removing nothing"):
            missing = lambda: _tool(self.toolsets, "cdd-practice-overlay.remove", self.project, node="demo_tool/ddd")
            expect(missing).to(raise_error(OwnerNotHeld))
            expect(self.schema.is_file()).to(be_true)

    with description("a node type's fields, links and constraints, called on a project"):
        with before.each:
            self.project = Path(SPEC_FOLDERS.made(prefix="overlay-items-"))
            _tool(self.toolsets, "cdd-overlay.new", self.project, name="demo_tool")
            _tool(self.toolsets, "cdd-overlay.new_cdd_practice_overlay", self.project, node="demo_tool", practice="clean_engineering", schema="model/schema.yaml")
            _tool(self.toolsets, "cdd-practice-overlay.new_cdd_overlay_node_type", self.project, node="demo_tool/clean_engineering", name="demoView", refinesType="class",
                  fields=["name: string", "builds?: [string]"], links=["belongsTo: demoTool [1]    # link: its tool", "buildsOn: demoView [0..*]    # link: such as old"],
                  constraints=["name is its file's name", "it builds on views only"])
            self.schema = self.project / "cdd_guidance/patterns/demo_tool/practices/clean_engineering/model/schema.yaml"
            self.node = "demo_tool/clean_engineering/demoView"

        with after.each:
            shutil.rmtree(self.project, ignore_errors=True)

        with it("should write the one link its key names again, the fields and links that start alike left as they are"):
            _tool(self.toolsets, "cdd-overlay-node-type.edit_in_links", self.project, node=self.node, key="buildsOn", item="buildsOn: demoView [0..*]    # link: such as new")
            expect(self.schema.read_text(encoding="utf-8")).to(contain(
                "  - name: string\n  - builds?: [string]\n  - belongsTo: demoTool [1]    # link: its tool\n  - buildsOn: demoView [0..*]    # link: such as new\n"))

        with it("should write the item at a position again"):
            _tool(self.toolsets, "cdd-overlay-node-type.edit_in_constraints", self.project, node=self.node, position=2, item="it builds on views and clients")
            expect(self.schema.read_text(encoding="utf-8")).to(contain("  where:\n    - name is its file's name\n    - it builds on views and clients\n"))

        with it("should write an item's continuation lines again with it"):
            written = self.schema.read_text(encoding="utf-8").replace("    - name is its file's name\n", "    - name is its file's name,\n      kept on two lines\n")
            self.schema.write_text(written, encoding="utf-8")
            _tool(self.toolsets, "cdd-overlay-node-type.edit_in_constraints", self.project, node=self.node, position=1, item="name is its file's name")
            expect(self.schema.read_text(encoding="utf-8")).to(contain("  where:\n    - name is its file's name\n    - it builds on views only\n"))

        with it("should refuse a key the field does not hold, writing nothing"):
            before_text = self.schema.read_text(encoding="utf-8")
            missing = lambda: _tool(self.toolsets, "cdd-overlay-node-type.edit_in_links", self.project, node=self.node, key="usedBy", item="usedBy: demoView [0..*]")
            expect(missing).to(raise_error(ItemNotHeld))
            expect(self.schema.read_text(encoding="utf-8")).to(equal(before_text))

        with it("should refuse the key of a field as a link's"):
            taken = lambda: _tool(self.toolsets, "cdd-overlay-node-type.edit_in_links", self.project, node=self.node, key="name", item="name: demoView [1]")
            expect(taken).to(raise_error(ItemNotHeld))

        with it("should add a link after the links it holds, not after its fields"):
            _tool(self.toolsets, "cdd-overlay-node-type.add_to_links", self.project, node=self.node, links=["usedBy: demoView [0..*]    # link: the views on it"])
            expect(self.schema.read_text(encoding="utf-8")).to(contain(
                "  - buildsOn: demoView [0..*]    # link: such as old\n  - usedBy: demoView [0..*]    # link: the views on it\n  where:"))

        with it("should add a field after the fields it holds, before its links"):
            _tool(self.toolsets, "cdd-overlay-node-type.add_to_fields", self.project, node=self.node, fields=["kind?: string"])
            expect(self.schema.read_text(encoding="utf-8")).to(contain("  - builds?: [string]\n  - kind?: string\n  - belongsTo: demoTool [1]"))

        with it("should write the first constraint under a where: it writes after the links"):
            _tool(self.toolsets, "cdd-practice-overlay.new_cdd_overlay_node_type", self.project, node="demo_tool/clean_engineering", name="demoClient", refinesType="class",
                  links=["belongsTo: demoTool [1]"])
            _tool(self.toolsets, "cdd-overlay-node-type.add_to_constraints", self.project, node="demo_tool/clean_engineering/demoClient", constraints=["it calls one tool"])
            expect(self.schema.read_text(encoding="utf-8")).to(contain("demoClient:\n  - is: class", "  - belongsTo: demoTool [1]\n  where:\n    - it calls one tool\n"))

    with description("an overlay's document, called on a project"):
        with before.each:
            self.project = Path(SPEC_FOLDERS.made(prefix="overlay-sections-"))
            _tool(self.toolsets, "cdd-overlay.new", self.project, name="demo_tool")
            _tool(self.toolsets, "cdd-overlay.new_cdd_overlay_document", self.project, node="demo_tool")
            self.document = self.project / "cdd_guidance/patterns/demo_tool/demo_tool.md"

        with after.each:
            shutil.rmtree(self.project, ignore_errors=True)

        with it("should name each section by its heading, so a document holds several"):
            _tool(self.toolsets, "cdd-overlay-document.new_cdd_overlay_section", self.project, node="demo_tool/cddOverlayDocument", heading="Overview", text="What it lays over.")
            _tool(self.toolsets, "cdd-overlay-document.new_cdd_overlay_section", self.project, node="demo_tool/cddOverlayDocument", heading="Guidance", text="How to build.")
            expect(self.document.read_text(encoding="utf-8")).to(equal("## Overview\n\nWhat it lays over.\n\n## Guidance\n\nHow to build.\n"))

        with it("should put a subsection at the end of its section, one heading level below"):
            _tool(self.toolsets, "cdd-overlay-document.new_cdd_overlay_section", self.project, node="demo_tool/cddOverlayDocument", heading="Overview", text="What it lays over.")
            _tool(self.toolsets, "cdd-overlay-document.new_cdd_overlay_section", self.project, node="demo_tool/cddOverlayDocument", heading="Guidance")
            _tool(self.toolsets, "cdd-overlay-section.new_cdd_overlay_section", self.project, node="demo_tool/cddOverlayDocument/Overview", heading="Participants", text="One entry each.")
            expect(self.document.read_text(encoding="utf-8")).to(equal("## Overview\n\nWhat it lays over.\n\n### Participants\n\nOne entry each.\n\n## Guidance\n"))

        with it("should refuse a second section of a heading its parent holds"):
            _tool(self.toolsets, "cdd-overlay-document.new_cdd_overlay_section", self.project, node="demo_tool/cddOverlayDocument", heading="Overview")
            again = lambda: _tool(self.toolsets, "cdd-overlay-document.new_cdd_overlay_section", self.project, node="demo_tool/cddOverlayDocument", heading="Overview")
            expect(again).to(raise_error(NodeAlreadyHeld))

        with it("should change a section's text, keeping its heading and its subsections"):
            _tool(self.toolsets, "cdd-overlay-document.new_cdd_overlay_section", self.project, node="demo_tool/cddOverlayDocument", heading="Overview", text="Old.")
            _tool(self.toolsets, "cdd-overlay-section.new_cdd_overlay_section", self.project, node="demo_tool/cddOverlayDocument/Overview", heading="Participants", text="One entry each.")
            _tool(self.toolsets, "cdd-overlay-section.edit_text", self.project, node="demo_tool/cddOverlayDocument/Overview", text="New,\nin two lines.")
            expect(self.document.read_text(encoding="utf-8")).to(equal("## Overview\n\nNew,\nin two lines.\n\n### Participants\n\nOne entry each.\n"))

        with it("should show a section with its text"):
            _tool(self.toolsets, "cdd-overlay-document.new_cdd_overlay_section", self.project, node="demo_tool/cddOverlayDocument", heading="Overview", text="What it lays over.")
            shown = _tool(self.toolsets, "cdd-overlay-section.show", self.project, node="demo_tool/cddOverlayDocument/Overview")
            expect([shown["type"], shown["text"]]).to(equal(["cddOverlaySection", "What it lays over."]))

    # Card 3dc24bb100e7: an overlay adds prose to one action at one fidelity of one practice, kept in its document's
    # Action guidance section as a ### block whose ```yaml fence names where it applies.
    with description("an overlay's action guidance, called on a project"):
        with before.each:
            self.project = Path(SPEC_FOLDERS.made(prefix="overlay-action-guidance-"))
            _tool(self.toolsets, "cdd-overlay.new", self.project, name="demo_tool")
            _tool(self.toolsets, "cdd-overlay.new_cdd_overlay_document", self.project, node="demo_tool")
            _tool(self.toolsets, "cdd-overlay-document.new_cdd_overlay_section", self.project, node="demo_tool/cddOverlayDocument", heading="Action guidance")
            _tool(self.toolsets, "cdd-overlay-section.new_cdd_overlay_action_guidance", self.project, node="demo_tool/cddOverlayDocument/Action guidance",
                  heading="Model the domain", practice="clean_engineering", fidelity="model", action="generate", text="Model resources first.")
            self.document = self.project / "cdd_guidance/patterns/demo_tool/demo_tool.md"
            self.block = "demo_tool/cddOverlayDocument/Action guidance/Model the domain"

        with after.each:
            shutil.rmtree(self.project, ignore_errors=True)

        with it("should write the block under its section, its fence naming the practice, fidelity and action"):
            expect(self.document.read_text(encoding="utf-8")).to(equal(
                "## Action guidance\n\n### Model the domain\n\n```yaml\npractice: clean_engineering\nfidelity: model\naction: generate\n```\n\nModel resources first.\n"))

        with it("should change the block's prose, keeping its fence"):
            _tool(self.toolsets, "cdd-overlay-action-guidance.edit_text", self.project, node=self.block, text="Model resources,\nthen operations.")
            expect(self.document.read_text(encoding="utf-8")).to(contain("action: generate\n```\n\nModel resources,\nthen operations.\n"))

        with it("should change the actions it applies to, keeping its prose"):
            _tool(self.toolsets, "cdd-overlay-action-guidance.edit_action", self.project, node=self.block, action="[generate, validate]")
            expect(self.document.read_text(encoding="utf-8")).to(contain("fidelity: model\naction: [generate, validate]\n```\n\nModel resources first.\n"))

        with it("should refuse a second block of a heading the section holds"):
            again = lambda: _tool(self.toolsets, "cdd-overlay-section.new_cdd_overlay_action_guidance", self.project, node="demo_tool/cddOverlayDocument/Action guidance",
                                  heading="Model the domain", practice="clean_engineering", fidelity="code", action="generate")
            expect(again).to(raise_error(NodeAlreadyHeld))
