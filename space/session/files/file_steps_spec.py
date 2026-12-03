"""Specs for a story test's steps as the Files app shows them: each thing a step invokes or observes is titled as the
class it belongs to names it. Python decides it, and the page draws what it is sent (release-1-2-fixes report, section
7, item 13; scenario Follow Story Steps To Code). The line it opens on is the edge's (step_lines_spec.py)."""

from types import SimpleNamespace

from expects import equal, expect
from mamba import context, description, it

from space.session.files.file_steps import StepCallout

with description("a callout of a step") as self:
    with context("to an operation of a class"):
        with it("should be titled by the class and the operation"):
            expect(StepCallout("call", 10, SimpleNamespace(owner="Ticket", node=SimpleNamespace(name="delete"))).title).to(equal("Ticket.delete"))

    with context("to a function of its module, which no class holds"):
        with it("should be titled by the function alone"):
            expect(StepCallout("call", 6, SimpleNamespace(owner="", node=SimpleNamespace(name="ticket_on_board"))).title).to(equal("ticket_on_board"))
