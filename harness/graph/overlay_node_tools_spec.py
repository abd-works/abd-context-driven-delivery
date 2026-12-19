"""The node tools of an overlay's schema, made from the schema alone and served as every annotated toolset's are: one
toolset for each node type that is not generated, named by the type in kebab case, with a ``new_<child>`` for each type
its ``owns:`` ends name, ``show``, and ``new`` on a type nothing owns."""

import shutil
from pathlib import Path

from expects import be_true, contain, equal, expect, have_keys, raise_error
from mamba import after, before, description, it

from harness.graph.overlay_node_tools import OverlayNodeTools
from harness.graph.pattern_node import NodeAlreadyHeld, OwnerNotHeld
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

        with it("should write a practice overlay's schema from its template"):
            _tool(self.toolsets, "cdd-overlay.new", self.project, name="demo_tool")
            _tool(self.toolsets, "cdd-overlay.new_cdd_practice_overlay", self.project, node="demo_tool", practice="clean_engineering", schema="model/schema.yaml")
            written = (self.project / "cdd_guidance/patterns/demo_tool/practices/clean_engineering/model/schema.yaml").read_text(encoding="utf-8")
            expect(written).to(contain("# demo_tool overlay on clean_engineering"))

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
