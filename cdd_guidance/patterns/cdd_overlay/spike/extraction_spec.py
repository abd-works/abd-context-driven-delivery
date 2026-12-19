"""Spike (card 7b3f260fdab3): what an overlay's folder holds, read as the CDD overlay's node types name it."""

from pathlib import Path

from expects import contain, equal, expect, have_len
from mamba import before, context, description, it

from cdd_guidance.patterns.cdd_overlay.spike.extraction import OverlayExtraction

_CDD_TOOL = Path(__file__).resolve().parents[2] / "cdd_tool"

with description("an overlay's extraction"):
    with context("of the real cdd_tool"):
        with before.all:
            self.extraction = OverlayExtraction.of(_CDD_TOOL)

        with it("should list its document among its files"):
            expect(self.extraction["files"]).to(contain("cdd_tool.md"))

        with it("should keep the document's headings in order, Overview first"):
            expect(self.extraction["sections"][0]).to(equal({"level": 2, "heading": "Overview", "text": self.extraction["sections"][0]["text"]}))

        with it("should hold every node type of its three practice overlays"):
            counted = sum(len(practice["types"]) for practice in self.extraction["practices"].values())
            expect(counted).to(equal(43))

        with it("should keep a node type's where: lines"):
            view = self.extraction["practices"]["clean_engineering"]["types"]["cddHandWrittenView"]
            expect(view["constraints"]).to(contain("it has a wraps or a uses, exactly one of the two"))

        with it("should keep a node type's fields with what each means"):
            view = self.extraction["practices"]["clean_engineering"]["types"]["cddHandWrittenView"]
            expect(view["fields"]).to(contain({"name": "wraps", "value": "cddGeneratedView [0..1]", "optional": False, "meaning": "it draws the far end and passes it its own fields and operations"}))

        with it("should keep each shared rule of the document with the heading it is under"):
            rules = self.extraction["rules"]
            expect(rules).to(have_len(11))
            expect(rules[0]["slug"]).to(equal("domain-lives-in-python"))
            expect(rules[0]["group"]).to(equal("The domain class"))

        with it("should keep the rule classes' slugs and the node types each judges"):
            classes = {rule["slug"]: rule for rule in self.extraction["rule_classes"]}
            expect(classes["tool-stays-thin"]["node_types"]).to(equal(["CddAgenticOperation"]))
