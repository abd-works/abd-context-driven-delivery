from pathlib import Path

from expects import equal, expect
from mamba import after, before, context, description, it

from space.session.idea_file import IdeaFile
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_TICKET = """# Maintain Tickets On Board

## Epic: Move Work Forward On Session Board

### Feature: Maintain Tickets

#### Story: [Edit Ticket Text](#move-work-forward-on-session-board/maintain-tickets/edit-ticket-text)

*Person*. A double click edits the card's text.

#### Story: Tag Ticket Session

*Person*. Tags show on the card.

### Feature: Organize Ticket Hierarchy

#### Story: [Add Child Ticket](#move-work-forward-on-session-board/organize-ticket-hierarchy/add-child-ticket)
"""


def _idea_file() -> IdeaFile:
    file = Path(SPEC_FOLDERS.made()) / "ticket.md"
    file.write_text(_TICKET, encoding="utf-8")
    return IdeaFile(file)


with description("an idea file") as self:
    with before.each:
        self.made = SPEC_FOLDERS.since()

    with after.each:
        self.made.remove()

    with context("that links the stories its work is about"):
        with before.each:
            self.idea = _idea_file()

        with it("should list the paths its Story headings link to, in order"):
            expect(self.idea.story_paths).to(equal([
                "move-work-forward-on-session-board/maintain-tickets/edit-ticket-text",
                "move-work-forward-on-session-board/organize-ticket-hierarchy/add-child-ticket",
            ]))

        with it("should link no story by a heading that names one in words alone"):
            expect([path for path in self.idea.story_paths if path.endswith("tag-ticket-session")]).to(equal([]))

    with context("whose linked story moves to another path"):
        with before.each:
            self.idea = _idea_file()
            old = "move-work-forward-on-session-board/maintain-tickets/edit-ticket-text"
            self.idea.follow_story_links(lambda path: "move-work-forward-on-session-board/maintain-tickets/change-ticket-text" if path == old else path)

        with it("should link the story at its new path"):
            expect(self.idea.story_paths[0]).to(equal("move-work-forward-on-session-board/maintain-tickets/change-ticket-text"))

        with it("should leave the heading's words and every other line as they were"):
            expect(self.idea.path.read_text(encoding="utf-8")).to(equal(_TICKET.replace("maintain-tickets/edit-ticket-text", "maintain-tickets/change-ticket-text")))

    with context("that is not there"):
        with it("should link no stories"):
            expect(IdeaFile(Path(SPEC_FOLDERS.made()) / "missing.md").story_paths).to(equal([]))

    with context("that a person tags"):
        with before.each:
            self.idea = IdeaFile(Path(SPEC_FOLDERS.made()) / "overlay-tests.md")
            self.idea.write("Overlay tests", "An idea.")

        with it("should have no tags before"):
            expect(self.idea.tags).to(equal([]))

        with it("should list each tag once, in the order they were added"):
            for word in ("bot:Patterns", "urgent", "bot:Patterns"):
                self.idea.add_tag(word)
            expect(self.idea.tags).to(equal(["bot:Patterns", "urgent"]))

        with it("should keep its heading and its text under the Tags line"):
            self.idea.add_tag("bot:Patterns")
            expect((self.idea.heading, self.idea.text)).to(equal(("Overlay tests", "Tags: bot:Patterns\n\nAn idea.")))

    with context("that a person gives a bot"):
        with before.each:
            self.idea = IdeaFile(Path(SPEC_FOLDERS.made()) / "overlay-tests.md")
            self.idea.write("Overlay tests", "Tags: bot:Patterns, urgent, bot:History\n\nAn idea.")

        with it("should have that bot alone, beside its other tags"):
            self.idea.set_bot("Overlays")
            expect(self.idea.tags).to(equal(["urgent", "bot:Overlays"]))

        with it("should keep its other tags once it has no bot"):
            self.idea.set_bot("")
            expect(self.idea.tags).to(equal(["urgent"]))

        with it("should lose its Tags line with its last tag"):
            self.idea.write("Overlay tests", "Tags: bot:Patterns\n\nAn idea.")
            self.idea.set_bot("")
            expect(self.idea.text).to(equal("An idea."))
