"""A given under a Background heading of a scenarios file, written in marks no step is read by, on the file's lines alone."""

from expects import be_none, equal, expect
from mamba import context, description, it

from cdd_guidance.practices.stories.model.markdown.section_lines import SectionLines


def _given_not_read(*lines: str, background: str = "") -> "tuple | None":
    """The number and the line of the given not read under the headings lines write below a story's."""
    return SectionLines("\n".join(["## Story: Buy", "", *lines]), 1).given_not_read(background)


with description("a given under a Background heading") as self:
    with context("in marks no step is read by"):
        with it("should be told with its line, in each way people write one"):
            for written in ("- *Given* a Shop", "**Given** a Shop", "Given a Shop", "1. Given a Shop"):
                expect(_given_not_read("### Background", "", written)).to(equal((5, written)))

        with it("should be told with how to write it"):
            expect(_given_not_read("### Background", "", "- **Given** a Shop").said).to(equal(
                "line 5, `- **Given** a Shop`, stands under a Background heading and is not read as a given, since its marks are not those of a step: "
                "write it as `*Given* a Shop`, and each given like it, then ask again"
            ))

        with it("should be told of the background asked for, by the name its heading gives it"):
            expect(_given_not_read("### Story Background: stocked shop", "", "**Given** a Shop", background="stocked-shop")).to(equal((5, "**Given** a Shop")))
            expect(_given_not_read("### Story Background: stocked shop", "", "**Given** a Shop", background="background")).to(be_none)

    with context("that a step is read by"):
        with it("should not be told, nor should a line of a block under it"):
            expect(_given_not_read("### Background", "", "*Given* a Shop", "- And a till", "", "```", "Given away", "```")).to(be_none)
