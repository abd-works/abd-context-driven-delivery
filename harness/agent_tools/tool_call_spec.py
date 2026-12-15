"""Specs for the project a tool call works on, which follows the folder its chat works in now."""
import sys
import threading
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from expects import contain, equal, expect, raise_error
from mamba import after, before, context, description, it

from harness.agent_tools.tool_call import CALLS_BEING_ANSWERED, SessionOpening, SessionsNotLoaded, ToolCall
from space.session.spec_support.spec_folders import SPEC_FOLDERS


with description("a tool call a chat sent"):
    with before.each:
        self.made = SPEC_FOLDERS.since()
        self.connected_from = Path(SPEC_FOLDERS.made(prefix="spare-"))
        self.worktree = Path(SPEC_FOLDERS.made(prefix="worktree-"))

    with after.each:
        made = getattr(self, "made", None)
        if made is not None:
            made.remove()

    with context("that names the folder its chat works in now"):
        with before.each:
            self.call = ToolCall.sent({"chat_folder": str(self.worktree), "path": "cart.py"}, self.connected_from)

        with it("should work on the chat's folder, not the one it connected from"):
            expect(self.call.project).to(equal(self.worktree.resolve()))

        with it("should leave the tool only its own arguments"):
            expect(self.call.arguments).to(equal({"path": "cart.py"}))

    with context("that names no folder"):
        with it("should work on the project its header names"):
            expect(ToolCall.sent({"path": "cart.py"}, self.connected_from).project).to(equal(self.connected_from.resolve()))


with description("a tool call one lane's server hands the other's"):
    with before.each:
        self.made = SPEC_FOLDERS.since()
        from harness.agent_tools.chat_pointer import ChatPointer
        from harness.agent_tools.tool_call import ToolRequest

        self.project = Path(SPEC_FOLDERS.made(prefix="project-"))
        chat = ChatPointer("0b1e2c3d-4e5f-4a6b-8c7d-9e0f1a2b3c4d")
        self.host = object()
        self.sent = ToolCall({"path": "cart.py"}, self.project, ToolRequest(chat, "graph.refresh")).as_sent()
        self.received = ToolCall.from_sent(self.sent, self.host)

    with after.each:
        made = getattr(self, "made", None)
        if made is not None:
            made.remove()

    with it("should arrive naming the same tool"):
        expect(self.received.request.tool).to(equal("graph.refresh"))

    with it("should arrive with the same arguments, on the same project"):
        expect((self.received.arguments, self.received.project)).to(equal(({"path": "cart.py"}, self.project.resolve())))

    with it("should arrive from the same chat"):
        expect(self.received.chat_id).to(equal("0b1e2c3d-4e5f-4a6b-8c7d-9e0f1a2b3c4d"))

    with it("should be answered for that chat by the host that received it"):
        expect((self.received.request.mcp_host, self.received.request.answers_a_chat)).to(equal((self.host, True)))

    with it("should arrive as a chat's call, not a view's"):
        expect(self.received.request.from_a_view).to(equal(False))

    # Card 354188e4ae03: a view is sent the whole model an edit answers, a chat only the node edited, so a view's call
    # handed to the other lane has to arrive as a view's.
    with context("that a view sent"):
        with before.each:
            from harness.agent_tools.tool_call import ToolRequest

            sent = ToolCall({}, self.project, ToolRequest(tool="story.rename", from_a_view=True)).as_sent()
            self.received_from_view = ToolCall.from_sent(sent, self.host)

        with it("should arrive as a view's call"):
            expect(self.received_from_view.request.from_a_view).to(equal(True))


with description("a session asked for by its file in a process where no sessions are registered"):
    with it("should refuse, naming the session file"):
        opening = lambda: SessionOpening().named_in(".sessions/sign-up/session.json", ToolCall({}, Path(".")))
        expect(opening).to(raise_error(SessionsNotLoaded, contain(".sessions/sign-up/session.json")))


# #211: a run in the background gives way to the calls running beside it, so it asks which threads answer a call.
with description("a call being answered on a thread"):
    with it("should name that thread among the threads answering a call"):
        with CALLS_BEING_ANSWERED.answering(ToolCall()):
            expect(list(CALLS_BEING_ANSWERED.threads_answering)).to(contain(threading.get_ident()))

    with context("inside another call on the same thread"):
        with it("should keep the thread named until the outer call ends"):
            with CALLS_BEING_ANSWERED.answering(ToolCall()):
                with CALLS_BEING_ANSWERED.answering(ToolCall()):
                    pass
                expect(list(CALLS_BEING_ANSWERED.threads_answering)).to(contain(threading.get_ident()))

    with context("that has ended"):
        with it("should no longer name the thread"):
            with CALLS_BEING_ANSWERED.answering(ToolCall()):
                pass
            expect(list(CALLS_BEING_ANSWERED.threads_answering)).not_to(contain(threading.get_ident()))


# A move names the story moved and the story it goes before, both on one story map: each loader made the map from the
# graph, 85-90 ms each on this repository's story map (card 2f5349326f11).
with description("a tool call loading the objects it names"):
    with it("should make what two of its loaders ask for by one key once"):
        call = ToolCall()
        with call.loading_objects():
            first = call.made_once_while_loading("story-map.md", object)
            second = call.made_once_while_loading("story-map.md", object)
        expect(first is second).to(equal(True))

    with it("should make what they ask for by other keys apart"):
        call = ToolCall()
        with call.loading_objects():
            first = call.made_once_while_loading("story-map.md", object)
            second = call.made_once_while_loading("thin-slice.md", object)
        expect(first is second).to(equal(False))

    with context("that has loaded them"):
        with it("should make again what is asked for after, since the call may have changed what it made"):
            call = ToolCall()
            with call.loading_objects():
                first = call.made_once_while_loading("story-map.md", object)
            expect(call.made_once_while_loading("story-map.md", object) is first).to(equal(False))
