"""Spike (card 7b3f260fdab3): the node tools an overlay schema's node types get, made from the schema alone."""

from pathlib import Path

from expects import contain, equal, expect, have_len
from mamba import before, context, description, it

from cdd_guidance.patterns.cdd_overlay.spike.schema_node_tools import SchemaNodeTools
from harness.guidance.schema import Schema

_SCHEMA = Path(__file__).resolve().parents[1] / "practices" / "clean_engineering" / "model" / "schema.yaml"

with description("the node tools of an overlay's schema"):
    with context("made from the CDD overlay's own schema"):
        with before.all:
            self.tools = SchemaNodeTools(Schema.load(_SCHEMA)).of()
            self.names = [tool.name for tool in self.tools]

        with it("should give a practice overlay to an overlay, from its owns: end"):
            expect(self.names).to(contain("cdd-overlay.new_cdd_practice_overlay"))

        with it("should give a node type to a practice overlay"):
            expect(self.names).to(contain("cdd-practice-overlay.new_cdd_overlay_node_type"))

        with it("should give every node type that is not generated show, rename, move_to and remove"):
            expect([name for name in self.names if name.startswith("cdd-overlay-rule.")]).to(contain("cdd-overlay-rule.show", "cdd-overlay-rule.rename", "cdd-overlay-rule.move_to", "cdd-overlay-rule.remove"))

        with it("should give a generated node type no tools"):
            expect([name for name in self.names if name.startswith("cdd-overlay-generated-edits.")]).to(have_len(0))

        with it("should give a list field an add"):
            expect(self.names).to(contain("cdd-overlay-node-type.add_to_constraints"))

        with it("should give a link a set"):
            expect(self.names).to(contain("cdd-overlay.set_builds_on"))

        with it("should give a value field an edit"):
            expect(self.names).to(contain("cdd-overlay-node-type.edit_found"))

        with it("should give the type that no other type owns no way to make it"):
            expect([name for name in self.names if name.endswith(".new_cdd_overlay")]).to(equal([]))
