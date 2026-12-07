"""A story map's markdown with one node moved by moving the lines it is written on (MovedLines)."""

from expects import be_none, equal, expect
from mamba import before, context, description, it

from cdd_guidance.practices.stories.model.moved_lines import MovedLines

NL = chr(10)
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

    with context("asked where a line is once a story is moved before its sibling"):

        with before.all:
            self.lines = MovedLines(MAP)
            self.moved = self.lines.moved("st-view01", "st-sear01").split(NL)
            self.before = MAP.split(NL)

        with it("should answer the line the moved story's heading is at now"):
            expect(self.moved[self.lines.line_after(self.before.index("### (S) Shopper --> View Book <!-- id:st-view01 -->") + 1) - 1]).to(equal("### (S) Shopper --> View Book <!-- id:st-view01 -->"))

        with it("should answer the line the sibling it passed is at now"):
            expect(self.moved[self.lines.line_after(self.before.index("### (S) Shopper --> Search Books <!-- id:st-sear01 -->") + 1) - 1]).to(equal("### (S) Shopper --> Search Books <!-- id:st-sear01 -->"))

        with it("should answer a line after both where it was"):
            expect(self.moved[self.lines.line_after(self.before.index("# (E) Buy Books <!-- id:ep-buyb01 -->") + 1) - 1]).to(equal("# (E) Buy Books <!-- id:ep-buyb01 -->"))

    with context("asked where a line is once an epic is moved before another"):

        with before.all:
            self.lines = MovedLines(MAP)
            self.moved = self.lines.moved("ep-buyb01", "ep-shop01").split(NL)
            self.before = MAP.split(NL)

        with it("should answer the line each heading is at now"):
            headings = [line for line in self.before if line.startswith("#") and "<!-- id:" in line]
            expect([self.moved[self.lines.line_after(self.before.index(line) + 1) - 1] for line in headings]).to(equal(headings))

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

    # Card e6a161f30471: an epic or sub-epic dragged into another epic, one holding no sub-epics included, goes last
    # under it.
    with context("with an epic moved under an epic holding no sub-epics"):

        with it("should write it and every node under it after that epic's lines, one level deeper"):
            expect(MovedLines(MAP).moved_under("ep-shop01", "ep-buyb01")).to(equal(
                "# Bookshop\n\n# (E) Buy Books <!-- id:ep-buyb01 -->\n\n### (S) Shopper --> Add Book To Cart <!-- id:st-addb01 -->\n\n"
                "```text\n# (E) Not A Heading\n```\n\n"
                "## (E) Shop For Books <!-- id:ep-shop01 -->\n\n### (E) Browse Catalogue <!-- id:ep-brow01 -->\n\n"
                "#### (S) Shopper --> Search Books <!-- id:st-sear01 -->\n\nObserved: a search lists the books whose titles hold the words.\n\n"
                "#### (S) Shopper --> View Book <!-- id:st-view01 -->\n\n### (E) Keep Wishlist <!-- id:ep-wish01 -->\n\n"
                "#### (S) Shopper --> Share Wishlist <!-- id:st-shar01 -->\n"
            ))

    with context("with the file's last epic moved under the epic before it"):

        with it("should write it after that epic's last node, the file ending as it did"):
            expect(MovedLines(MAP).moved_under("ep-buyb01", "ep-shop01")).to(equal(MAP.replace(
                "# (E) Buy Books <!-- id:ep-buyb01 -->\n\n### (S) Shopper --> Add Book To Cart",
                "## (E) Buy Books <!-- id:ep-buyb01 -->\n\n#### (S) Shopper --> Add Book To Cart",
            )))

    with context("with a sub-epic moved under a sub-epic of another epic"):

        with it("should write it after that sub-epic's lines, before the lines below them"):
            expect(MovedLines(MAP).moved_under("ep-wish01", "ep-brow01")).to(equal(MAP.replace(
                "## (E) Keep Wishlist <!-- id:ep-wish01 -->\n\n### (S) Shopper --> Share Wishlist",
                "### (E) Keep Wishlist <!-- id:ep-wish01 -->\n\n#### (S) Shopper --> Share Wishlist",
            )))

    with context("with an epic moved under a sub-epic of its own"):

        with it("should answer none"):
            expect(MovedLines(MAP).moved_under("ep-shop01", "ep-wish01")).to(be_none)

    with context("with a sub-epic moved before a story under it"):

        with it("should answer none, since nothing can be put before itself"):
            expect(MovedLines(MAP).moved("ep-brow01", "st-view01")).to(be_none)

    with context("with a node written with no identity"):

        with it("should answer none"):
            expect(MovedLines(MAP).moved("st-none01", "st-sear01")).to(be_none)

    # Card 359712e8a55f: the Story UI's Delete writes only the removed node's lines.
    with context("with a story removed"):

        with before.all:
            self.removed = MovedLines(MAP).removed("st-sear01")

        with it("should take out the story's heading and the lines under it, every other line as it was"):
            expect(self.removed).to(equal(MAP.replace("### (S) Shopper --> Search Books <!-- id:st-sear01 -->\n\nObserved: a search lists the books whose titles hold the words.\n\n", "")))

    with context("with a sub-epic removed"):

        with before.all:
            self.removed = MovedLines(MAP).removed("ep-brow01")

        with it("should take out its heading and every node under it, down to the next heading as high as its own"):
            expect(self.removed).to(equal(MAP.replace("## (E) Browse Catalogue <!-- id:ep-brow01 -->\n\n### (S) Shopper --> Search Books <!-- id:st-sear01 -->\n\nObserved: a search lists the books whose titles hold the words.\n\n### (S) Shopper --> View Book <!-- id:st-view01 -->\n\n", "")))

    with context("with the file's last node removed"):

        with before.all:
            self.removed = MovedLines("# (E) Shop For Books <!-- id:ep-shop01 -->\n\n### (S) Shopper --> Search Books <!-- id:st-sear01 -->\n\n### (S) Shopper --> View Book <!-- id:st-view01 -->\n").removed("st-view01")

        with it("should leave no blank line at the end of the file"):
            expect(self.removed).to(equal("# (E) Shop For Books <!-- id:ep-shop01 -->\n\n### (S) Shopper --> Search Books <!-- id:st-sear01 -->\n"))

    with context("with a node removed that the file does not write"):

        with it("should answer none"):
            expect(MovedLines(MAP).removed("st-nosuch")).to(be_none)

    # Card 359712e8a55f: a node the Story UI adds writes only its own lines, where the map as rendered writes it.
    with context("with a story added after its sub-epic's last story"):

        with before.all:
            rendered = MAP.replace("Observed: a search lists the books whose titles hold the words.\n\n", "").replace("### (S) Shopper --> View Book <!-- id:st-view01 -->\n\n", "### (S) Shopper --> View Book <!-- id:st-view01 -->\n\n#### (S) --> Close Book <!-- id:st-clos01 -->\n\n")
            self.lines = MovedLines(MAP)
            self.added = self.lines.added(rendered, "st-clos01")

        with it("should put in only the story's heading, before the next heading, every other line as it was"):
            expect(self.added).to(equal(MAP.replace("## (E) Keep Wishlist", "#### (S) --> Close Book <!-- id:st-clos01 -->\n\n## (E) Keep Wishlist")))

        with it("should answer a line after the story where it is now"):
            expect(self.lines.line_after(MAP.split(NL).index("## (E) Keep Wishlist <!-- id:ep-wish01 -->") + 1)).to(equal(self.added.split(NL).index("## (E) Keep Wishlist <!-- id:ep-wish01 -->") + 1))

    with context("with an epic added at the end of the file"):

        with before.all:
            self.added = MovedLines(MAP).added(MAP + "\n# (E) Retire Boards <!-- id:ep-reti01 -->\n", "ep-reti01")

        with it("should put its heading after the file's last line, a blank line above it"):
            expect(self.added).to(equal(MAP + "\n# (E) Retire Boards <!-- id:ep-reti01 -->\n"))

    with context("with a node added after a heading the file does not carry the identity of"):

        with it("should answer none"):
            expect(MovedLines(MAP).added("# (E) Shop For Books\n\n## (E) Close Shop <!-- id:ep-clos01 -->\n", "ep-clos01")).to(be_none)
