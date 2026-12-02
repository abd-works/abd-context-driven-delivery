"""The results Context Setup's tools answer, each sent to the agent as JSON through the cdd server."""
import json

from expects import equal, expect
from mamba import description, it

from harness.installation.data_class import data_of
from cdd_guidance.context_setup.context_index import EmbedResult, RankedChunk, SearchResult
from cdd_guidance.context_setup.context_setup import ConversionResult, StructureNote
from cdd_guidance.context_setup.live_app_capture import CaptureResult, FailedPage, PageCapture, ScoutResult, ScreenResult, SmokeTestResult

# Seed: one captured page and one page the browser could not load, as a scout of a running app answers them.
PAGE = PageCapture(slug="01-home", url="http://localhost:3000/", screenshot_path="pages/01-home/screenshot.png", aria_path="pages/01-home/aria.yaml")
FAILED = FailedPage(url="http://localhost:3000/status", reason="404")


def _sent(result: object) -> dict:
    """result as the cdd server sends it: its data, written as JSON and read back."""
    return json.loads(json.dumps(data_of(result)))


# Reported 2026-12-02 from pml-web: smoke_test and scout_app wrote their files, then failed to answer with "Object of
# type SmokeTestResult is not JSON serializable", so the agent got nothing back.
with description("a result a Context Setup tool answers"):
    with it("should send a smoke test's verdict for each screen as JSON"):
        result = SmokeTestResult(passed=True, screen_results=[ScreenResult(slug="01-home", url="http://localhost:3000/", reachable=True, status_code=200)], inventory_path="stub-inventory.md")
        expect(_sent(result)["screen_results"][0]["status_code"]).to(equal(200))

    with it("should send a scout's captured and failed pages as JSON"):
        result = ScoutResult(overview_path="extraction-overview.md", pages_dir="pages", page_captures=[PAGE], failed_pages=[FAILED])
        expect([_sent(result)["page_captures"][0]["slug"], _sent(result)["failed_pages"][0]["reason"]]).to(equal(["01-home", "404"]))

    with it("should send a complete capture's added pages as JSON"):
        result = CaptureResult(overview_path="extraction-overview.md", added_captures=[PAGE], total_page_count=4)
        expect(_sent(result)["total_page_count"]).to(equal(4))

    with it("should send a conversion's markdown files and structure notes as JSON"):
        result = ConversionResult(markdown_files=["markdown/brief.md"], structure_notes=[StructureNote(file="markdown/brief.md", heading_depth=2, heading_count=3, word_count=120)])
        expect(_sent(result)["structure_notes"][0]["word_count"]).to(equal(120))

    with it("should send an embed's summary as JSON"):
        result = EmbedResult(index_path="index", segment_count=2, views_covered=["api"])
        expect(_sent(result)["segment_count"]).to(equal(2))

    with it("should send a search's ranked chunks as JSON"):
        result = SearchResult(chunks=[RankedChunk(path="api-capture.md", section="GET /health", view="api", score=0.9)])
        expect(_sent(result)["chunks"][0]["score"]).to(equal(0.9))
