"""An outline story map drawn, changed on the drawing, and rendered back into the markdown file it was drawn from: each
epic and story still on the drawing takes the lines only the file held (``ReplacedOutline``), found by the identity both
carry, so a story renamed on the drawing keeps its description."""

from expects import contain, expect, not_
from mamba import before, context, description, it

from cdd_guidance.practices.stories.model.drawio.nodes import DrawIOStoryMap
from cdd_guidance.practices.stories.model.markdown.nodes import MarkdownStoryMap
from harness.guidance.practice_formats import Written

_EPIC = "ep-s3llbk"
_STORY = "st-p4y0rd"


def _outline(story: str, described: bool = True) -> str:
    """An outline map of one epic and one story carrying the identities above; with the lines under each only when
    described, as the file holds them and a drawing does not."""
    lines = [f"# (E) Sell Books <!-- id:{_EPIC} -->", ""]
    lines += ["Selling books to customers.", ""] if described else []
    lines += [f"## (S) Customer --> {story} <!-- id:{_STORY} -->", ""]
    lines += ["Paid by card at the till.", ""] if described else []
    return "\n".join(lines)


def _drawn_back(drawn_from: str, file: str) -> str:
    """drawn_from drawn in draw.io, read back, and rendered into markdown over file."""
    drawing = DrawIOStoryMap().render(MarkdownStoryMap().parse(drawn_from))
    return MarkdownStoryMap().render(DrawIOStoryMap().parse(drawing), Written(file))


with description("an outline story map rendered from a drawing back onto its markdown file") as self:
    with context("whose story a person renamed on the drawing, keeping the identity it carries"):
        with before.all:
            self.map = _drawn_back(_outline("Settle Order", described=False), _outline("Pay For Order"))

        with it("should write the story under the name the drawing gives it"):
            expect(self.map).to(contain(f"## (S) Customer --> Settle Order <!-- id:{_STORY} -->"))

        with it("should keep the description only the file wrote under the story"):
            expect(self.map).to(contain(f"Settle Order <!-- id:{_STORY} -->\n\nPaid by card at the till."))

        with it("should not write the story's old name"):
            expect(self.map).not_to(contain("Pay For Order"))

    with context("whose story keeps its name on the drawing"):
        with it("should keep the description only the file wrote under it, as before"):
            redrawn = _drawn_back(_outline("Pay For Order", described=False), _outline("Pay For Order"))
            expect(redrawn).to(contain(f"Pay For Order <!-- id:{_STORY} -->\n\nPaid by card at the till."))
