"""A story map's markdown with one node moved by moving the lines it is written on (MovedLines)."""

from expects import be_none, equal, expect
from mamba import before, context, description, it

from cdd_guidance.practices.stories.model.moved_lines import MovedLines

MAP = """# Bookshop

# (E) Shop For Books <!-- id:ep-shop01 -->

## (E) Browse Catalogue <!-- id:ep-brow01 -->

### (S) Shopper --> Search Books <!-- id:st-sear01 -->

Observed: a search lists the books whose titles hold the words.

### (S) Shopper --> View Book <!-- id:st-view01 -->

## (E) Keep Wishlist <!-- id:ep-wish01 -->

### (S) Shopper --> Share Wishlist <!-- id:st-shar01 -->

# (E) Buy Books <!-- id:ep-buyb01 -->

### (S) Shopper --> Add Book To Cart <!-- id:st-addb01 -->

```text
# (E) Not A Heading
```
"""


with description("a story map's markdown with one node moved by the lines it is written on"):

    with context("with a story moved before its sibling"):

        with before.all:
            self.moved = MovedLines(MAP).moved("st-view01", "st-sear01")

        with it("should write the story's heading and lines before its sibling's"):
            expect(self.moved).to(equal(MAP.replace(
                "### (S) Shopper --> Search Books <!-- id:st-sear01 -->\n\nObserved: a search lists the books whose titles hold the words.\n\n### (S) Shopper --> View Book <!-- id:st-view01 -->\n\n",
                "### (S) Shopper --> View Book <!-- id:st-view01 -->\n\n### (S) Shopper --> Search Books <!-- id:st-sear01 -->\n\nObserved: a search lists the books whose titles hold the words.\n\n",
            )))

    with context("with a story moved under an epic a level higher"):

        with before.all:
            self.moved = MovedLines(MAP).moved("st-shar01", "st-addb01")

        with it("should raise its heading to the level of the story it goes before"):
            expect(self.moved.count("### (S) Shopper --> Share Wishlist <!-- id:st-shar01 -->")).to(equal(1))

        with it("should write it just before that story"):
            lines = self.moved.split("\n")
            at = lines.index("### (S) Shopper --> Add Book To Cart <!-- id:st-addb01 -->")
            expect(lines[at - 2:at]).to(equal(["### (S) Shopper --> Share Wishlist <!-- id:st-shar01 -->", ""]))

    with context("with an epic moved before another, taking everything under it"):

        with before.all:
            self.moved = MovedLines(MAP).moved("ep-buyb01", "ep-shop01")

        with it("should write the epic and its stories before the other epic"):
            expect(self.moved.split("\n")[2:6]).to(equal(["# (E) Buy Books <!-- id:ep-buyb01 -->", "", "### (S) Shopper --> Add Book To Cart <!-- id:st-addb01 -->", ""]))

        with it("should keep a fenced line that looks like a heading inside the epic it was written under"):
            expect(self.moved.index("# (E) Not A Heading")).to(equal(self.moved.index("```text") + len("```text\n")))

    with context("with a sub-epic moved before a story under it"):

        with it("should answer none, since nothing can be put before itself"):
            expect(MovedLines(MAP).moved("ep-brow01", "st-view01")).to(be_none)

    with context("with a node written with no identity"):

        with it("should answer none"):
            expect(MovedLines(MAP).moved("st-none01", "st-sear01")).to(be_none)
