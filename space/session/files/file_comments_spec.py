"""The file comments of a ticket that has no session yet, such as a backlog idea the board shows: there is nothing to
show, so they are shown as none, and a comment added to them is refused by the session's name."""

from expects import equal, expect, raise_error
from mamba import after, before, context, description, it

import space.session  # noqa: F401 - registers how a call opens the session it names
from harness.agent_tools.tool_call import ToolCall
from space.session.files.file_comments import FileComments
from space.session.session import SessionNotFoundError
from space.session.spec_support.throwaway_project import ExampleHome, ThrowawayProject

# A ticket's session.json the board names before any session was made for it.
NO_SESSION = ".sessions/idea-only/session.json"

with description("the file comments of a ticket with no session yet"):
    with before.each:
        self.home = ExampleHome()
        self.project = ThrowawayProject()
        self.comments = FileComments.load(NO_SESSION, call=ToolCall(project=self.project.root))

    with after.each:
        self.project.close()
        self.home.close()

    with context("that are shown"):
        with it("should show no comment on lines of a file"):
            expect(self.comments.show().comments).to(equal([]))

        with it("should show no comment on a subject"):
            expect(self.comments.show().subject_comments).to(equal([]))

        with it("should name the session.json the ticket names"):
            expect(self.comments.show().session_file).to(equal(NO_SESSION))

    with context("that a comment is added to"):
        with it("should refuse it, naming the session it has no session for"):
            expect(lambda: self.comments.add_about("ticket", "idea-only", "split this")).to(raise_error(SessionNotFoundError))
