from __future__ import annotations

from expects import be_a, contain, equal, expect

from space.kanban.board_project_examples import open_board_project
from space.kanban.session_board_examples import (
    CHECKOUT_FLOW_IN_SRC_CHECKOUT,
    EDITED_LINE_14,
    ORDER_FILE,
    ORDER_TEXT,
    PLACE_LINES,
    seed_checkout_flow,
)
from space.kanban.story_test import refusal_of
from space.session.files.file_manager import FileChangedSinceReadError, VersionControlPathRefused
from story_test import and_, but_, given, pending, scenario, story, then, when

CHECKOUT_FLOW = CHECKOUT_FLOW_IN_SRC_CHECKOUT
# Interaction: what someone else writes into order.py on disk while the viewer shows it.
CHANGED_ON_DISK_TEXT = ORDER_TEXT + "# changed on disk by someone else" + chr(10)
# Scenarios the session's file specs prove and the old Python story tiers never ran.
PROVED_BY_SESSION_FILES_SPEC = "proved by space/session/files/session_files_spec.py, which the scenario names; its steps are not written here yet"

# Epic: Read Files In Source View
# Orders: 0.14.0.4

# Story: Save Edited File
# Actor: Person
with story("Save Edited File"):
    with scenario("Save the edited text to the file on disk"):
        with given("the [Files app](../../../space/guidance_panel/.context/files-app-model.md#filespage-sharedfilesfiles-pagets) shows *order.py* of checkout-flow, read with its version"):
            open_board_project(self)
            seed_checkout_flow(self)
            self.read = self.data_of(self.Ticket.load(CHECKOUT_FLOW.name).session.read_file(path=ORDER_FILE))
        with and_("the Person has edited line 14 to read *raise EmptyCartError(cart.id, \"a cart needs one item to be placed\")*"):
            self.edited = ORDER_TEXT.replace(PLACE_LINES[2], EDITED_LINE_14)
        with when("the Person saves the file with the version it was read with"):
            self.saved = self.data_of(self.Ticket.load(CHECKOUT_FLOW.name).session.write_file(path=ORDER_FILE, text=self.edited, version=self.read["version"]))
        with then("*order.py* on disk reads that line 14"):
            expect((self.project.root / ORDER_FILE).read_text(encoding="utf-8").splitlines()[13]).to(equal(EDITED_LINE_14))
        with and_("the source view is read-only again, showing the saved text"):
            expect(self.saved["text"]).to(equal(self.edited))
    with scenario("Save a file into the session's own folder, naming the session by its name"):
        pending(PROVED_BY_SESSION_FILES_SPEC)
        with given("checkout-flow works in its ticket's worktree, its session folder *.sessions/checkout-flow* in the main checkout"):
            raise NotImplementedError
        with when("an agent saves *debug/debug-20261116T225500.md* in checkout-flow's folder with session.write_file, naming the session *checkout-flow*"):
            raise NotImplementedError
        with then("the report is on disk in *.sessions/checkout-flow/debug*"):
            raise NotImplementedError
        with but_("a file named outside the session's folder and its roots is still refused"):
            raise NotImplementedError
    with scenario("Refuse to save over the session's own session.json"):
        pending(PROVED_BY_SESSION_FILES_SPEC)
        with given("checkout-flow's session folder *.sessions/checkout-flow* holds its *session.json*"):
            raise NotImplementedError
        with when("an agent saves *.sessions/checkout-flow/session.json* with session.write_file"):
            raise NotImplementedError
        with then("the save is refused, naming *session.json* as the session's record and saying to change it with the session's tools"):
            raise NotImplementedError
        with and_("*session.json* is as it was"):
            raise NotImplementedError
        with and_("the same save is refused when the path is absolute, opens with *./*, goes through a folder and back (*debug/../session.json*), is written with backslashes, or is in another case where the file system reads that as the same file"):
            raise NotImplementedError
        with but_("session.read_file still reads *session.json*"):
            raise NotImplementedError
        with and_("a file named *session.json* in another folder, such as *.sessions/checkout-flow/debug/session.json*, is saved"):
            raise NotImplementedError
    with scenario("Refuse to save over a file changed on disk since it was read"):
        with given("the viewer shows *order.py* of checkout-flow, read with its version"):
            open_board_project(self)
            seed_checkout_flow(self)
            self.read = self.data_of(self.Ticket.load(CHECKOUT_FLOW.name).session.read_file(path=ORDER_FILE))
        with and_("someone else has since changed *order.py* on disk"):
            (self.project.root / ORDER_FILE).write_text(CHANGED_ON_DISK_TEXT, encoding="utf-8")
        with when("the Person saves the file with the version it was read with"):
            session = self.Ticket.load(CHECKOUT_FLOW.name).session
            self.refusal = refusal_of(lambda: session.write_file(path=ORDER_FILE, text=ORDER_TEXT, version=self.read["version"]))
        with then("the save is refused, saying *order.py* changed on disk since it was read"):
            expect(self.refusal).to(be_a(FileChangedSinceReadError))
            expect(str(self.refusal)).to(contain(ORDER_FILE, "changed on disk since it was read"))
        with and_("*order.py* on disk keeps the change someone else made"):
            expect((self.project.root / ORDER_FILE).read_text(encoding="utf-8")).to(equal(CHANGED_ON_DISK_TEXT))
        with but_("a save of a file not there yet, with no version, is saved"):
            self.Ticket.load(CHECKOUT_FLOW.name).session.write_file(path="src/checkout/receipt.py", text=ORDER_TEXT)
            expect((self.project.root / "src" / "checkout" / "receipt.py").read_text(encoding="utf-8")).to(equal(ORDER_TEXT))
    with scenario("Refuse to read or save a file inside the repository's .git folder"):
        with given("checkout-flow's repository holds *.git/config*"):
            open_board_project(self)
            seed_checkout_flow(self)
            (self.project.root / ".git").mkdir(exist_ok=True)
            (self.project.root / ".git" / "config").write_text("[core]" + chr(10), encoding="utf-8")
        with when("the Person reads *.git/config*, or saves *.git/hooks/pre-commit*"):
            session = self.Ticket.load(CHECKOUT_FLOW.name).session
            self.refusals = [refusal_of(lambda: session.read_file(path=".git/config")), refusal_of(lambda: session.write_file(path=".git/hooks/pre-commit", text="exit 1"))]
        with then("each is refused, naming the path as inside a *.git* folder, which holds git's own record"):
            expect([(type(refusal), str(refusal).split(" is inside")[0]) for refusal in self.refusals]).to(equal([(VersionControlPathRefused, ".git/config"), (VersionControlPathRefused, ".git/hooks/pre-commit")]))
        with and_("nothing is written under *.git*"):
            expect((self.project.root / ".git" / "hooks" / "pre-commit").exists()).to(equal(False))
        with but_("a file whose name only starts with *.git*, such as *.gitignore*, is read and saved as any other"):
            session = self.Ticket.load(CHECKOUT_FLOW.name).session
            session.write_file(path=".gitignore", text="dist" + chr(10))
            expect(self.data_of(session.read_file(path=".gitignore"))["text"]).to(equal("dist" + chr(10)))
