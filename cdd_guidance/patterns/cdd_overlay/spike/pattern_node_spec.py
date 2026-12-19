"""Spike (card 7b3f260fdab3): an overlay written node by node through the node tools of the CDD overlay's schema,
each new node written from its template."""

import shutil
import tempfile
from pathlib import Path

from expects import contain, equal, expect, raise_error
from mamba import after, before, context, description, it

from cdd_guidance.patterns.cdd_overlay.spike.pattern_node import PatternNode, RefusedBySchema

with description("an overlay written through its node tools"):
    with before.each:
        self.root = Path(tempfile.mkdtemp(prefix="cdd-overlay-spike-"))
        self.nodes = PatternNode.for_cdd_overlay(self.root)
        self.overlay = self.nodes.create_root("cddOverlay", "demo_tool")

    with after.each:
        shutil.rmtree(self.root, ignore_errors=True)

    with it("should make the overlay's folder"):
        expect((self.root / "demo_tool").is_dir()).to(equal(True))

    with context("that is given its document"):
        with before.each:
            self.nodes.call("cdd-overlay.new_cdd_overlay_document", self.overlay)

        with it("should write the document from its template with its four sections"):
            text = (self.root / "demo_tool" / "demo_tool.md").read_text(encoding="utf-8")
            expect([line for line in text.splitlines() if line.startswith("#")]).to(equal(["## Overview", "### Participants", "## Guidance", "## Shared rules"]))

    with context("that is given a practice overlay"):
        with before.each:
            self.practice = self.nodes.call("cdd-overlay.new_cdd_practice_overlay", self.overlay, practice="clean_engineering")
            self.schema = self.root / "demo_tool" / "practices" / "clean_engineering" / "model" / "schema.yaml"

        with it("should write the practice overlay's schema from its template"):
            expect(self.schema.is_file()).to(equal(True))

        with context("and a node type"):
            with before.each:
                self.nodes.call(
                    "cdd-practice-overlay.new_cdd_overlay_node_type", self.practice,
                    name="demoView", refinesType="operation", fields=["name: string"],
                    links=["shows: demoClient [1]    # the client it shows"], constraints=["it shows one client"],
                )

            with it("should write the entry with what it refines, its fields, links and where: lines"):
                expect(self.schema.read_text(encoding="utf-8")).to(contain(
                    "demoView:\n  - is: operation", "  - refines: operation [1]", "  - name: string\n  - shows: demoClient [1]    # the client it shows\n  where:\n    - it shows one client\n"))

            with it("should leave out a block it has nothing for"):
                expect(self.schema.read_text(encoding="utf-8")).not_to(contain("  rules:"))

        with it("should refuse a field the schema does not declare, before writing"):
            call = lambda: self.nodes.call("cdd-practice-overlay.new_cdd_overlay_node_type", self.practice, name="demoView", comments=["recognised by: a view"])
            expect(call).to(raise_error(RefusedBySchema))

        with context("and a rule"):
            with before.each:
                self.nodes.call("cdd-practice-overlay.new_cdd_overlay_rule", self.practice, name="ViewsShowOneClient", slug="views-show-one-client", judges=["DemoView"])

            with it("should write the rule's class from its template in its practice overlay's rules"):
                rules = (self.root / "demo_tool" / "practices" / "clean_engineering" / "rules").glob("*.py")
                expect("".join(path.read_text(encoding="utf-8") for path in rules)).to(contain('class ViewsShowOneClient(PracticeGraphRule):', 'slug = "views-show-one-client"', 'node_types = ("DemoView",)'))
