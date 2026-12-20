"""The hand-written code of a CDD tool, scaffolded over the code the installer generates: a sub-type of a generated
client or adapter, or a view over a generated view, written from the pattern's template beside the domain module."""

import shutil
import tempfile
from pathlib import Path

from expects import contain, equal, expect, have_key, raise_error
from mamba import after, before, context, description, it

from harness.agent_tools.agent_tools import ToolsetReference

from cdd_guidance.patterns.cdd_tool.hand_written_code import (
    CddGeneratedAdapter,
    CddGeneratedClient,
    CddGeneratedView,
    GeneratedClassNotInstalled,
    HandWrittenFileHeld,
)

_COMMENTS_TS = """export class Comments {}
export class CommentsClientGenerated extends Comments {}
export class CommentsAdapter extends Comments {}
"""
_COMMENTS_VIEWS = "export function CommentsViewGenerated(): ReactNode { return null }\n"


def _installed(project: Path) -> None:
    adapters = project / ".claude" / "language-adapters" / "typescript" / "harness" / "chat"
    adapters.mkdir(parents=True)
    (adapters / "comments.ts").write_text(_COMMENTS_TS, encoding="utf-8")
    (adapters / "comments-views.tsx").write_text(_COMMENTS_VIEWS, encoding="utf-8")


with description("a class the installer generates for a CDD tool"):
    with before.each:
        self.project = Path(tempfile.mkdtemp(prefix="hand-written-code-"))
        _installed(self.project)

    with after.each:
        shutil.rmtree(self.project, ignore_errors=True)

    with context("that is a generated client the project installed"):
        with before.each:
            self.client = CddGeneratedClient.load("harness/chat/comments/CommentsClientGenerated", project=self.project)

        with it("should be published as the toolset cdd-generated-client"):
            expect(ToolsetReference.of(CddGeneratedClient).made().slug).to(equal("cdd-generated-client"))

        with it("should offer new_cdd_hand_written_client on that toolset"):
            expect(ToolsetReference.of(CddGeneratedClient).made().tools).to(have_key("new_cdd_hand_written_client"))

        with context("and a hand-written client is scaffolded that sub-types it"):
            with before.each:
                self.answer = self.client.new_cdd_hand_written_client("ChatComments")
                self.text = (self.project / "harness" / "chat" / "app" / "chat-comments.ts").read_text(encoding="utf-8")

            with it("should write it beside the domain module, in its app folder, named after the class"):
                expect(self.answer["file"]).to(equal("harness/chat/app/chat-comments.ts"))

            with it("should declare the class as a sub-type of the generated client, imported from the install"):
                expect(self.text).to(contain("import { CommentsClientGenerated } from '@cdd/harness/chat/comments'"))
                expect(self.text).to(contain("export class ChatComments extends CommentsClientGenerated {"))

            with it("should carry the pattern's rules in its text, so the agent filling it need not remember them"):
                expect(self.text).to(contain("domain-lives-in-python"))
                expect(self.text).to(contain("state-lives-behind-the-tool"))

            with it("should refuse to scaffold it again over the file it wrote"):
                expect(lambda: self.client.new_cdd_hand_written_client("ChatComments")).to(raise_error(HandWrittenFileHeld))

        with context("and a hand-written client is scaffolded that wraps it"):
            with it("should hold the generated client it passes calls to, and extend nothing"):
                self.client.new_cdd_hand_written_client("ChatComments", how="wraps")
                text = (self.project / "harness" / "chat" / "app" / "chat-comments.ts").read_text(encoding="utf-8")
                expect(text).to(contain("export class ChatComments {"))
                expect(text).to(contain("constructor(readonly generated: CommentsClientGenerated) {}"))

        with it("should refuse a way of building on it that is neither extends nor wraps"):
            expect(lambda: self.client.new_cdd_hand_written_client("ChatComments", how="copies")).to(raise_error(ValueError))

    with context("that the project's install does not hold"):
        with it("should refuse it before any file is written"):
            missing = lambda: CddGeneratedClient.load("harness/chat/comments/NoSuchClientGenerated", project=self.project)
            expect(missing).to(raise_error(GeneratedClassNotInstalled))

    with context("that is a generated adapter"):
        with it("should scaffold a hand-written adapter that sub-types it, for the app servers"):
            adapter = CddGeneratedAdapter.load("harness/chat/comments/CommentsAdapter", project=self.project)
            answer = adapter.new_cdd_hand_written_adapter("ChatCommentsAdapter")
            text = (self.project / answer["file"]).read_text(encoding="utf-8")
            expect(text).to(contain("export class ChatCommentsAdapter extends CommentsAdapter {"))

    with context("that is a generated view, and a hand-written view is scaffolded over it"):
        with before.each:
            view = CddGeneratedView.load("harness/chat/comments/CommentsViewGenerated", project=self.project)
            self.answer = view.new_cdd_hand_written_view("ChatCommentsView")
            self.text = (self.project / self.answer["file"]).read_text(encoding="utf-8")

        with it("should write it as a .tsx file in the domain module's app folder, named after the view"):
            expect(self.answer["file"]).to(equal("harness/chat/app/chat-comments-view.tsx"))

        with it("should import the generated view and its props from the install"):
            expect(self.text).to(contain("import { CommentsViewGenerated, type CommentsViewProps } from '@cdd/harness/chat/comments-views'"))

        with it("should draw the generated view with the client it is handed"):
            expect(self.text).to(contain("return <CommentsViewGenerated client={client} />"))
