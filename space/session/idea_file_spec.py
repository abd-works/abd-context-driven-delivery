import tempfile
from pathlib import Path

from expects import equal, expect
from mamba import before, context, description, it

from space.session.idea_file import IdeaFile

_TICKET = """# Maintain Tickets On Board

## Epic: Move Work Forward On Session Board

### Feature: Maintain Tickets

#### Story: Edit Ticket Text <!-- id:st-edit01 -->

*Person*. A double click edits the card's text.

#### Story: Tag Ticket Session

*Person*. Tags show on the card.

### Feature: Organize Ticket Hierarchy

#### Story: Add Child Ticket <!-- id:st-child1 -->
"""


def _idea_file() -> IdeaFile:
    file = Path(tempfile.mkdtemp()) / "ticket.md"
    file.write_text(_TICKET, encoding="utf-8")
    return IdeaFile(file)


with description("an idea file") as self:
    with context("that links the stories its work is about"):
        with before.each:
            self.idea = _idea_file()

        with it("should list the identities its Story headings carry, in order"):
            expect(self.idea.story_identities).to(equal(["st-edit01", "st-child1"]))

    with context("that names a story by a heading that carries no identity"):
        with before.each:
            self.idea = _idea_file()
            self.idea.link_stories({"Tag Ticket Session": "st-tag001", "Edit Ticket Text": "st-other1"})

        with it("should carry the identity of the story that heading names"):
            expect(self.idea.story_identities).to(equal(["st-edit01", "st-tag001", "st-child1"]))

        with it("should write the identity at the end of that heading"):
            expect(self.idea.path.read_text(encoding="utf-8")).to(equal(_TICKET.replace("#### Story: Tag Ticket Session\n", "#### Story: Tag Ticket Session <!-- id:st-tag001 -->\n")))

    with context("given identities for none of its unlinked headings"):
        with before.each:
            self.idea = _idea_file()
            self.idea.link_stories({"Open Board": "st-open01"})

        with it("should leave the file as it was"):
            expect(self.idea.path.read_text(encoding="utf-8")).to(equal(_TICKET))

    with context("that is not there"):
        with it("should link no stories"):
            expect(IdeaFile(Path(tempfile.mkdtemp()) / "missing.md").story_identities).to(equal([]))
