"""Specs for the patterns content is generated with, recorded where it is written and read back where it is judged."""
from pathlib import Path

from expects import contain, equal, expect
from mamba import description, it

from harness.graph.pattern_overlays import PatternOverlays
from harness.guidance_actions.generated_patterns import GeneratedPatterns
import cdd_guidance.patterns  # noqa: F401 - registers the patterns with the graph's overlays
from space.session.spec_support.spec_folders import SPEC_FOLDERS


with description("the patterns content is generated with") as self:
    with it("should name the patterns recorded for content where it was generated"):
        root = Path(SPEC_FOLDERS.made())
        app = root / "app"
        (app / "src").mkdir(parents=True)
        GeneratedPatterns(PatternOverlays(["lern_domain_driven", "cdd_architecture"])).record_content([app])
        expect(GeneratedPatterns(PatternOverlays()).recorded_for([app / "src" / "board.tsx"], root)).to(equal(["lern_domain_driven", "cdd_architecture"]))

    with it("should tell the agent how to record them in any other folder, with each pattern's roles"):
        root = Path(SPEC_FOLDERS.made())
        told = GeneratedPatterns(PatternOverlays(["cdd_architecture"])).record_content([root])
        expect(told).to(contain("- cdd_architecture: Domain, Tool, Contract"))

    with it("should tell nothing when no pattern is applied"):
        expect(GeneratedPatterns(PatternOverlays()).record_content([Path(SPEC_FOLDERS.made())])).to(equal(""))

    with it("should name none for content no folder records"):
        root = Path(SPEC_FOLDERS.made())
        expect(GeneratedPatterns(PatternOverlays()).recorded_for([root / "board.tsx"], root)).to(equal([]))
