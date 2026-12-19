"""Spike (card 7b3f260fdab3): an overlay rebuilt from its extraction through the CDD overlay's node tools only."""

import shutil
import tempfile
from pathlib import Path

from expects import contain, equal, expect
from mamba import after, before, description, it

from cdd_guidance.patterns.cdd_overlay.spike.rebuild import OverlayRebuild

_EXTRACTION = {
    "name": "demo_tool",
    "files": [],
    "sections": [{"level": 2, "heading": "Overview", "text": "Demo."}],
    "rules": [{"slug": "views-show-one-client", "text": "A view shows one client.", "group": "Views"}],
    "practices": {"clean_engineering": {"header": ["# demo"], "types": {"demoView": {
        "fields": [
            {"name": "is", "value": "operation", "optional": False, "meaning": "the type"},
            {"name": "name", "value": "string", "optional": False, "meaning": ""},
            {"name": "shows", "value": "demoClient [1]", "optional": False, "meaning": "link: the client"},
        ],
        "rules": ["views-show-one-client"], "constraints": ["it shows one client"], "comments": ["recognised by: a view"]}}}},
    "rule_classes": [{"class": "ViewsShowOneClient", "file": "practices/clean_engineering/rules/view_rules.py", "slug": "views-show-one-client", "node_types": ["DemoView"]}],
}

with description("an overlay rebuilt from its extraction"):
    with before.all:
        self.root = Path(tempfile.mkdtemp(prefix="cdd-overlay-rebuild-"))
        self.rebuild = OverlayRebuild(self.root, _EXTRACTION)
        self.rebuild.run()

    with after.all:
        shutil.rmtree(self.root, ignore_errors=True)

    with it("should write each node type into its practice overlay's schema"):
        schema = (self.root / "demo_tool" / "practices" / "clean_engineering" / "model" / "schema.yaml").read_text(encoding="utf-8")
        expect(schema).to(contain("demoView:\n  - is: operation", "  - shows: demoClient [1]    # link: the client"))

    with it("should record what no node tool can write, naming the node and why"):
        expect(self.rebuild.unwritten).to(contain(
            "clean_engineering/demoView comments: cddOverlayNodeType declares no comments",
            "section Overview text: cddOverlaySection declares no text",
            "rule views-show-one-client in the document: no node type owns a Shared rules bullet",
        ))

    with it("should make every call through a node tool"):
        expect({call.split(" ")[0] for call in self.rebuild.calls}).to(equal({
            "cdd-overlay.new_cdd_overlay_document", "cdd-overlay.new_cdd_practice_overlay",
            "cdd-practice-overlay.new_cdd_overlay_node_type", "cdd-practice-overlay.new_cdd_overlay_rule"}))
