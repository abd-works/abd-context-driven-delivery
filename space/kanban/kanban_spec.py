"""The session kanban board (model: space/kanban/.context/kanban-model.md)."""
import gc
import json
import os
import time
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import PropertyMock, patch
from urllib.parse import parse_qs, urlsplit

from expects import be, be_a, be_below, be_false, be_none, be_true, contain, equal, expect, raise_error
from mamba import after, before, context, description, it

from harness.agent_tools.chat_pointer import ChatPointer
from harness.agent_tools.tool_call import ToolCall, ToolRequest
from harness.installation.json_file import JsonFile
from harness.installation.repository_toolsets import RepositoryToolsets

RepositoryToolsets(Path(__file__).resolve().parents[2]).ensure_import_path()

import cdd_guidance.actions  # noqa: E402,F401 - registers the actions each stage's steps come from, as the cdd server does when it loads every toolset
from cdd_guidance.practices.bdd.bdd import Bdd  # noqa: E402
from cdd_guidance.practices.ddd.ddd import Ddd  # noqa: E402
from cdd_guidance.practices.stories.stories import Stories  # noqa: E402
from cdd_guidance.practices.ux.ux import Ux  # noqa: E402
from harness.catalog_generator.catalog_practice import CatalogPractice  # noqa: E402
from space.work_state import WorkState
from space.kanban.board_practices import BoardPractices  # noqa: E402
from space.session.session_log import ParsedLog  # noqa: E402
from space.session.sessions import Sessions  # noqa: E402
from space.session.session_saves import SessionSaves  # noqa: E402
from harness.guidance.guidance import FidelityGuidance  # noqa: E402
from harness.installation.data_class import data_of  # noqa: E402
from harness.process.answer_reads import ANSWER_READS  # noqa: E402
from space.kanban.backlog_item import BacklogItem, BacklogNestingError  # noqa: E402
from space.kanban.board import Board, Card, ColumnNotFoundError, Help, NotAStageError, RequiredFidelity  # noqa: E402
from space.kanban.story_test import refusal_of  # noqa: E402
from space.kanban.ticket import StageWork, Ticket  # noqa: E402
from space.kanban.ticket_tree import ClosedTicketTakesNoChildError, ParentMovesWithChildrenError  # noqa: E402
from space.kanban.ticket_checkout import TicketCheckout, UnknownLeavingStepError  # noqa: E402
from space.session.spec_support.throwaway_project import OPEN_PROJECTS, ThrowawayProject  # noqa: E402
from space.session.spec_support.spec_folders import SPEC_FOLDERS  # noqa: E402


class SessionsFolder:
    """A temporary `.sessions/` folder: work sessions with their logs, closed sessions, backlog items."""

    def __init__(self) -> None:
        project = ThrowawayProject()
        self.project = project.root
        self.root = self.project / ".sessions"
        self.root.mkdir()
        # No chat checks in from a spec's project: a board reads the chats folder named for it, which is not there,
        # rather than the person's own, whose every chat a board read would open. ``patch.stopall`` undoes it.
        patch.dict(os.environ, {"CDD_CHATS_FOLDER": str(project.folder / "no-chats")}).start()

    def session(self, name: str, *log_lines: str, closed: bool = False, **fields) -> Path:
        folder = self.root / ("_complete" if closed else "") / name
        folder.mkdir(parents=True)
        (folder / "session.json").write_text(json.dumps({"name": name, **fields}), encoding="utf-8")
        stamped = [f"2026-10-31T0{index % 10}:00:00Z {line}" for index, line in enumerate(log_lines)]
        (folder / "session.log").write_text("".join(f"{line}\n" for line in stamped), encoding="utf-8")
        return folder

    def folder(self, name: str) -> Path:
        folder = self.root / name
        folder.mkdir(parents=True, exist_ok=True)
        return folder

    def backlog_item(self, file_name: str, heading: str) -> Path:
        path = self.folder("_backlog") / file_name
        path.write_text(f"# {heading}\n\nAn idea.\n", encoding="utf-8")
        return path

    def current(self, name: str) -> None:
        WorkState(self.project).session = name


def names(items) -> list:
    return [item.name for item in items]


with description("a board") as self:
    with after.each:
        OPEN_PROJECTS.close_all()
        patch.stopall()

    with context("loaded for a tool call"):
        with it("should work on the one repository its sessions hold"):
            board = Board.load(SessionsFolder().project)
            expect(board.repo).to(be(board.sessions.repo))

        # The open session is each chat's own, so a board read for one chat names that chat's ticket active, not the
        # one another chat or the checkout folder has open.
        with it("should name active the ticket the call's chat has open"):
            folder = SessionsFolder()
            folder.session("pet-visits")
            WorkState(folder.project, "board-chat").session = "pet-visits"
            call = ToolCall(request=ToolRequest(ChatPointer("board-chat", Path(folder.project) / "t.jsonl", "1")))
            expect([Board.load(folder.project, call).active.name, Board.load(folder.project).active.name]).to(equal(["pet-visits", "main"]))

    # (S) Board App --> Display Board
    with context("with Stories, DDD, and UX chosen"):
        with before.each:
            self.board = Board(Sessions.of_project(SessionsFolder().project), BoardPractices(CatalogPractice.of_practices([Stories(), Ddd(), Ux()])))
            self.discovery = self.board.column("Discovery")

        with it("should have the columns Backlog, Discovery, Specification, Implementation, Hardening, and Complete, in that order"):
            expect(names(self.board.columns)).to(equal(["Backlog", "Discovery", "Specification", "Implementation", "Hardening", "Complete"]))

        with it("should have story_map, bounded_context, and ia as Discovery's work required"):
            expect([fidelity.name for fidelity in self.discovery.work_required]).to(equal(["story_map", "bounded_context", "ia"]))

        with it("should give every stage Generate, then Validate"):
            expect([self.board.column(name).steps for name in ("Discovery", "Specification", "Implementation", "Hardening")]).to(equal([["generate", "validate"]] * 4))

    with context("with BDD chosen"):
        with before.each:
            self.board = Board(Sessions.of_project(SessionsFolder().project), BoardPractices(CatalogPractice.of_practices([Bdd()])))

        with it("should have behavior as Discovery's work required"):
            expect([fidelity.name for fidelity in self.board.column("Discovery").work_required]).to(equal(["behavior"]))

        with it("should have realization as Specification's work required"):
            expect([fidelity.name for fidelity in self.board.column("Specification").work_required]).to(equal(["realization"]))

        with it("should refuse a column it does not have, naming it"):
            try:
                self.board.column("Icebox")
                refused = None
            except ColumnNotFoundError as error:
                refused = error.column
            expect(refused).to(equal("Icebox"))

    with context("that has been loaded with no practices given"):
        with before.each:
            self.project = SessionsFolder().project
            self.board = Board.load(self.project)

        with it("should choose every practice"):
            expect([type(practice).__name__ for practice in self.board.practices]).to(equal(["Stories", "Ddd", "Ux", "CleanEngineering", "Bdd"]))

        with it("should choose the practice classes their packages define, loaded once under one name"):
            expect([type(practice) for practice in self.board.practices[:3]]).to(equal([Stories, Ddd, Ux]))

        with it("should share its practices with every other board of the same checkout, which makes them once"):
            expect(Board.load(self.project).practices[0]).to(be(self.board.practices[0]))

        with it("should ask the one view of its practices the checkout holds, which every board read shares"):
            expect(Board.load(self.project).catalogued_practices).to(be(self.board.catalogued_practices))

        with it("should find a session's instance of a practice through that view, by its class"):
            from space.session import Sessions

            # Its own practices, which read no graph: the session's instance is the same one its graph holds.
            stories = next(practice for practice in Sessions(self.project).current().practices.every if practice.name == "stories").guidance
            expect(self.board.catalogued_practices.of(type(stories)).practice).to(be(self.board.practices[0]))

        with it("should hold practices of its own, not the ones a session works with"):
            from space.session import Sessions

            expect(next(practice for practice in Sessions(self.project).current().practices.every if practice.name == "stories").guidance).not_to(be(self.board.practices[0]))

    # (S) Person --> Open Board
    with context("of a project named by a folder inside its checkout"):
        with before.each:
            self.checkout = SessionsFolder().project
            (self.checkout / ".git").mkdir(exist_ok=True)
            inside = self.checkout / "src" / "visits"
            inside.mkdir(parents=True)
            self.inside = inside

        with it("should show the board of the whole checkout, where sessions keep their folders"):
            expect(Board.load(self.inside).repo.root).to(equal(self.checkout.resolve()))

    with context("of a project named by a folder in a ticket's worktree"):
        with before.each:
            self.checkout = SessionsFolder().project
            worktree_git = self.checkout / ".git" / "worktrees" / "pet-visits"
            worktree_git.mkdir(parents=True)
            (worktree_git / "commondir").write_text("../..\n", encoding="utf-8")
            self.worktree = Path(SPEC_FOLDERS.made(prefix="kanban-worktree-"))
            (self.worktree / ".git").write_text(f"gitdir: {worktree_git}\n", encoding="utf-8")
            (self.worktree / "docs").mkdir()

        with it("should show the board of the worktree it is loaded in"):
            expect(Board.load(self.worktree / "docs").repo.root).to(equal(self.worktree.resolve()))

    with context("with no session saved as open"):
        with it("should make main the active ticket"):
            expect(Board(Sessions.of_project(SessionsFolder().project), BoardPractices(CatalogPractice.of_practices([Stories()]))).active.name).to(equal("main"))

    # (S) Board App --> Display Ticket Card, Display Backlog Items As Tickets
    with context("with a sessions folder of work sessions, closed sessions, default, backlog items, and archived sessions"):
        with before.all:
            def every_kind() -> Board:
                sessions = SessionsFolder()
                sessions.session("pet-visits", title="Pet visits")
                sessions.session("sign-up", title="Sign up")
                sessions.session("browse-pets", closed=True, title="Browse pets")
                sessions.folder("main")
                sessions.backlog_item("returns-and-refunds.md", "Returns and refunds")
                sessions.folder("_archive/old-spike")
                sessions.current("pet-visits")
                return Board(Sessions.of_project(sessions.project), BoardPractices(CatalogPractice.of_practices([Stories(), Ddd(), Ux()])))

            # What the board sends is read once, on a folder of its own, for the examples that only look at it.
            board = every_kind()
            self.sent = data_of(board)
            self.cards_sent = [data_of(card) for card in board.cards]
            OPEN_PROJECTS.close_all()
            patch.stopall()
            self.every_kind = every_kind

        with before.each:
            self.board = self.every_kind()

        with it("should show every work session as a ticket"):
            expect(names(self.board.tickets)).to(equal(["main", "pet-visits", "sign-up", "browse-pets"]))

        with it("should show main first, in Discovery while it has no work"):
            expect(self.board.placement.ticket("main").column.name).to(equal("Discovery"))

        with it("should show each backlog item in the Backlog column"):
            expect([card.title for card in self.board.column("Backlog").cards]).to(equal(["Returns and refunds"]))

        with it("should leave archived sessions off the board"):
            expect(names(self.board.tickets)).not_to(contain("old-spike"))

        with it("should show closed sessions in Complete"):
            expect(names(self.board.column("Complete").cards)).to(equal(["browse-pets"]))

        # Complete grows with every ticket ever closed, and sent whole it was most of board.show's answer.
        with it("should send each ticket in Complete as a summary, without its progress or stage work"):
            complete = next(column for column in self.sent["columns"] if column["name"] == "Complete")
            expect([(ticket["is_summary"], ticket["progress"], ticket["stage_work"]) for ticket in complete["tickets"]]).to(
                equal([(True, [], [])]))

        with it("should send each ticket in a stage whole"):
            discovery = next(column for column in self.sent["columns"] if column["name"] == "Discovery")
            expect({ticket["is_summary"] for ticket in discovery["in_progress"] + discovery["done"]}).to(equal({False}))

        with it("should show a ticket in Complete with its progress when a person opens it"):
            shown = data_of(self.board.placement.ticket("browse-pets").show())
            expect((shown["is_summary"], len(shown["progress"]) > 0)).to(equal((False, True)))

        with it("should name the ticket of the current session as active"):
            expect(self.board.active.name).to(equal("pet-visits"))

        # Its column sends it whole; board.overview sends it whole to the chat bar, which draws the active session alone.
        with it("should send the active ticket by its name"):
            expect(self.sent["active"]).to(equal({"name": "pet-visits"}))

        with it("should offer the tickets in a stage to switch to, neither backlog items nor closed tickets"):
            expect(names(self.board.open_tickets)).to(equal(["main", "pet-visits", "sign-up"]))

        with it("should show tickets and backlog items alike as the board's cards"):
            expect([card.title for card in self.board.cards]).to(equal(["main", "Pet visits", "Sign up", "Browse pets", "Returns and refunds"]))

        with it("should count both a ticket and a backlog item as a card"):
            expect(all(isinstance(card, Card) for card in self.board.cards)).to(be_true)

        with it("should give each card one column"):
            expect([card.column.name for card in self.board.cards]).to(equal(["Discovery", "Discovery", "Discovery", "Complete", "Backlog"]))

        with it("should list every column with its tickets or items"):
            expect([column["name"] for column in self.sent["columns"]]).to(equal(["Backlog", "Discovery", "Specification", "Implementation", "Hardening", "Complete"]))

        with it("should send each column's kind"):
            expect([column["kind"] for column in self.sent["columns"]]).to(equal(["backlog", "stage", "stage", "stage", "stage", "complete"]))

        with it("should read its tickets once for every column"):
            expect(self.board.column("Discovery").cards[0]).to(be(self.board.tickets[0]))

        with context("that has opened a ticket since it read them"):
            with before.each:
                self.board.tickets
                self.board.placement.open_ticket("Gift cards", "feature")

            with it("should read the tickets again"):
                expect(names(self.board.tickets)).to(contain("gift-cards"))

        with it("should send each card's title and last activity, whether a ticket or a backlog item"):
            expect([(bool(card["title"]), "last_activity" in card) for card in self.cards_sent]).to(equal([(True, True)] * 5))

    # (S) Person --> Open Help
    with context("with help open on a fidelity the catalog has no page for"):
        with before.each:
            stories = Stories()
            board = Board(Sessions.of_project(SessionsFolder().project), BoardPractices(CatalogPractice.of_practices([stories])))
            unpublished = FidelityGuidance("unpublished", "discovery")
            required = RequiredFidelity(board.stage("Discovery"), unpublished, unpublished.session_output)
            self.help = Help(stories, board.catalogued_practices.of(Stories), required)

        with it("should link to its practice's page on the forge"):
            expect(self.help.href).to(equal("https://forge.abdworks.net/abd-context-driven-delivery/context-tools/stories.html"))

    # (S) Board App --> Display Board: a tile shows the fidelity's label and its skill, which Python names.
    with context("sent with UX chosen"):
        with before.each:
            self.sent = data_of(Board(Sessions.of_project(SessionsFolder().project), BoardPractices(CatalogPractice.of_practices([Ux()]))))["fidelities"]

        with it("should send each fidelity's label as the catalog names it"):
            expect([fidelity["label"] for fidelity in self.sent]).to(equal(["information-architecture", "mockup", "front-end-code"]))

        with it("should send the slash command of each fidelity's skill"):
            expect(self.sent[0]["skill"]).to(equal("/practices-ux-ux-ia"))

        with it("should send each fidelity's title and short title as its guidance gives them"):
            expect([(fidelity["title"], fidelity["short_title"]) for fidelity in self.sent]).to(equal(
                [("Information architecture", "Info architecture"), ("Mockup", "Mockup"), ("Front end code", "Front end code")]))

        with it("should send each fidelity by its slug"):
            expect(self.sent[0]["fidelity"]).to(equal({"slug": "ux-ia"}))

    # (S) Person --> Set WIP Limit
    with context("with something else the sessions share saved in the board's file"):
        with before.each:
            self.sessions = SessionsFolder()
            (self.sessions.root / "_board.json").write_text(json.dumps({"pinned": ["pet-visits"]}), encoding="utf-8")
            self.board = Board(Sessions.of_project(self.sessions.project), BoardPractices(CatalogPractice.of_practices([Stories()])))

        with context("that a person sets a stage's limit"):
            with before.each:
                self.board.column("Discovery").set_wip_limit(5)

            with it("should keep what else the board's file holds"):
                saved = json.loads((self.sessions.root / "_board.json").read_text(encoding="utf-8"))
                expect(saved).to(equal({"pinned": ["pet-visits"], "wip_limits": {"Discovery": 5}}))

with description("a backlog item") as self:
    with after.each:
        OPEN_PROJECTS.close_all()
        patch.stopall()

    # (S) Person --> Add Backlog Item, Start Backlog Item
    with context("that a person has added to the backlog folder"):
        with before.each:
            self.sessions = SessionsFolder()
            self.item_path = self.sessions.backlog_item("returns-and-refunds.md", "Returns and refunds")
            self.board = Board(Sessions.of_project(self.sessions.project), BoardPractices(CatalogPractice.of_practices([Stories(), Ddd(), Ux()])))

        with it("should be in the Backlog"):
            expect(self.board.backlog_items[0].column.name).to(equal("Backlog"))

        # (S) Person --> Reassign Ticket Parent: a backlog item dropped on a ticket's card starts as its child.
        with context("that a person drops on a ticket"):
            with before.each:
                self.sessions.session("checkout-flow")
                board = Board(Sessions.of_project(self.sessions.project), BoardPractices(CatalogPractice.of_practices([Stories(), Ddd(), Ux()])))
                self.child = board.backlog_items[0].start_under(board.placement.ticket("checkout-flow"))

            with it("should start it with that ticket as its parent"):
                expect(self.child.session.parent).to(equal("checkout-flow"))

            with it("should not offer its parent as a place to drop it"):
                board = Board(Sessions.of_project(self.sessions.project), BoardPractices(CatalogPractice.of_practices([Stories(), Ddd(), Ux()])))
                expect(board.placement.ticket(self.child.name).parent_choices).not_to(contain("checkout-flow"))

            # A parent moves only with its children, so it waits for them before it can go to Complete.
            with it("should not let its parent be dropped on Complete while it is open"):
                board = Board(Sessions.of_project(self.sessions.project), BoardPractices(CatalogPractice.of_practices([Stories(), Ddd(), Ux()])))
                expect(board.placement.ticket("checkout-flow").drop_targets).not_to(contain("Complete"))

        # A closed ticket takes no child: an open child under it was drawn twice, as its own card and inside the closed one.
        with context("that a person drops on a closed ticket"):
            with before.each:
                self.sessions.session("order-history", closed=True)
                self.board.placement.reread()
                self.closed = self.board.placement.ticket("order-history")
                self.refusal = refusal_of(lambda: self.board.backlog_items[0].start_under(self.closed))

            with it("should refuse the start, saying a closed ticket takes no child"):
                expect(str(self.refusal)).to(equal("order-history is closed, so it takes no child ticket; reopen it first"))

            with it("should stay in the Backlog, opening no ticket"):
                self.board.placement.reread()
                expect(([item.title for item in self.board.backlog_items], self.board.placement.ticket("returns-and-refunds"))).to(equal((["Returns and refunds"], None)))

            with it("should not offer the closed ticket to a ticket as a parent"):
                self.sessions.session("pet-visits")
                self.board.placement.reread()
                expect(self.board.placement.ticket("pet-visits").parent_choices).not_to(contain("order-history"))

            with it("should refuse a ticket made its child"):
                self.sessions.session("pet-visits")
                self.board.placement.reread()
                expect(refusal_of(lambda: self.board.placement.ticket("pet-visits").reassign_parent(self.closed))).to(be_a(ClosedTicketTakesNoChildError))

            with it("should refuse a child added to it"):
                expect(refusal_of(lambda: self.closed.add_child("Gift wrap"))).to(be_a(ClosedTicketTakesNoChildError))

        with context("that has been started"):
            with before.each:
                self.written = self.item_path.read_text(encoding="utf-8")
                self.ticket = self.board.backlog_items[0].start("feature")

            with it("should keep the item's file, text and all, in the new ticket's session folder"):
                kept = self.sessions.root / "returns-and-refunds" / "returns-and-refunds.md"
                expect(kept.read_text(encoding="utf-8")).to(equal(self.written))

            with it("should open a ticket in Discovery"):
                expect(self.board.placement.ticket("returns-and-refunds").column.name).to(equal("Discovery"))

            with it("should name the item's file in the new ticket's session log"):
                log = self.sessions.root / "returns-and-refunds" / "session.log"
                expect(log.read_text(encoding="utf-8")).to(contain(str(self.item_path)))

    # (S) Board App --> Display Backlog Items As Tickets
    with context("that is kept as a folder holding a file of its own name"):
        with before.each:
            self.sessions = SessionsFolder()
            folder = self.sessions.folder("_backlog/gift-cards")
            (folder / "gift-cards.md").write_text("# Gift cards\n\nSell them at the till.\n", encoding="utf-8")
            (folder / "session.log").write_text("2026-10-31T01:00:00Z generate /work stories story_map markdown stories no-chat\n", encoding="utf-8")
            (folder / "session.json").write_text(json.dumps({"name": "gift-cards", "title": "Gift cards"}), encoding="utf-8")
            self.board = Board(Sessions.of_project(self.sessions.project), BoardPractices(CatalogPractice.of_practices([Stories(), Ddd(), Ux()])))

        with it("should be in the Backlog under the heading of that file"):
            expect([item.title for item in self.board.backlog_items]).to(equal(["Gift cards"]))

        with it("should show the text of that file"):
            expect(self.board.backlog_items[0].text).to(equal("Sell them at the till."))

        with context("that has been started"):
            with before.each:
                self.ticket = self.board.backlog_items[0].start("feature")

            with it("should bring its ticket back with the history in its session log"):
                log = self.sessions.root / "gift-cards" / "session.log"
                expect(log.read_text(encoding="utf-8")).to(contain("generate /work stories story_map"))

            with it("should keep its file in the ticket's session folder"):
                expect((self.sessions.root / "gift-cards" / "gift-cards.md").read_text(encoding="utf-8")).to(contain("Sell them at the till."))

    # (S) Person --> Drag Ticket To A Stage
    with context("that a ticket became when a person dragged it into the Backlog from a later stage"):
        with before.each:
            self.sessions = SessionsFolder()
            folder = self.sessions.session("pet-visits", "move Specification", title="Pet visits")
            (folder / "pet-visits.md").write_text("# Pet visits\n\nBook a vet visit online.\n", encoding="utf-8")
            board = Board(Sessions.of_project(self.sessions.project), BoardPractices(CatalogPractice.of_practices([Stories(), Ddd(), Ux()])))
            board.placement.ticket("pet-visits").move_to("Backlog")
            self.board = Board(Sessions.of_project(self.sessions.project), BoardPractices(CatalogPractice.of_practices([Stories(), Ddd(), Ux()])))

        with it("should be in the Backlog"):
            expect([item.title for item in self.board.backlog_items]).to(equal(["Pet visits"]))

        with it("should keep the ticket's whole folder, its history included"):
            expect((self.sessions.root / "_backlog" / "pet-visits" / "session.log").read_text(encoding="utf-8")).to(contain("move Specification"))

        with it("should show the ticket's own idea file as its text"):
            expect(self.board.backlog_items[0].text).to(equal("Book a vet visit online."))

        with it("should be off the stages"):
            expect(names(self.board.tickets)).to(equal(["main"]))

    # (S) Person --> Reassign Ticket Parent: in the Backlog, a parent's folder keeps its children's idea files.
    with context("that a person drops on another backlog item"):
        with before.all:
            def nested() -> tuple[SessionsFolder, Board]:
                sessions = SessionsFolder()
                sessions.backlog_item("checkout.md", "Checkout")
                sessions.backlog_item("gift-cards.md", "Gift cards")
                board = Board(Sessions.of_project(sessions.project), BoardPractices(CatalogPractice.of_practices([Stories(), Ddd(), Ux()])))
                board.reads.backlog_item_called("Gift cards").nest_under(board.reads.backlog_item_called("Checkout"))
                return sessions, board

            # What the board sends is read once, on a folder of its own, for the example that only looks at it.
            self.backlog_sent = data_of(nested()[1])["columns"][0]
            OPEN_PROJECTS.close_all()
            patch.stopall()
            self.nested = nested

        with before.each:
            self.sessions, self.board = self.nested()
            self.backlog = self.sessions.root / "_backlog"

        with it("should make the other item a folder that keeps its own text in a file of its name"):
            expect((self.backlog / "checkout" / "checkout.md").read_text(encoding="utf-8")).to(contain("# Checkout"))

        with it("should keep the dropped item's file in that folder"):
            expect((self.backlog / "checkout" / "gift-cards.md").read_text(encoding="utf-8")).to(contain("# Gift cards"))

        with it("should show only the parent as a card of its own in the Backlog"):
            expect([card.title for card in self.board.column("Backlog").cards]).to(equal(["Checkout"]))

        with it("should stack the child inside its parent's card"):
            expect([child.title for child in self.board.reads.backlog_item_called("Checkout").children]).to(equal(["Gift cards"]))

        with it("should name the child's parent"):
            expect(self.board.reads.backlog_item_called("Gift cards").parent).to(equal("Checkout"))

        with it("should send the parent's children whole, with the Backlog"):
            expect([child["title"] for child in self.backlog_sent["items"][0]["children"]]).to(equal(["Gift cards"]))

        with context("that a person drops on another's bottom edge"):
            with before.each:
                self.sessions.backlog_item("returns.md", "Returns")
                self.board.placement.reread()
                self.board.reads.backlog_item_called("Checkout").move_after(self.board.reads.backlog_item_called("Returns"))

            with it("should put it just below the other in the Backlog"):
                expect([card.title for card in self.board.column("Backlog").cards]).to(equal(["Returns", "Checkout"]))

        with it("should refuse to make the parent a child of its own child"):
            expect(lambda: self.board.reads.backlog_item_called("Checkout").nest_under(self.board.reads.backlog_item_called("Gift cards"))).to(raise_error(BacklogNestingError))

        # The page drops an item only where Python says it can go, so the nesting rule is written once.
        with it("should offer an item of its own as a parent to another plain idea, and the parent to none"):
            self.sessions.backlog_item("returns.md", "Returns")
            self.board.placement.reread()
            choices = [self.board.reads.backlog_item_called(title).parent_choices for title in ("Returns", "Checkout")]
            expect(choices).to(equal([["Checkout"], []]))

        with context("that a person drags back out onto the Backlog"):
            with before.each:
                self.board.reads.backlog_item_called("Gift cards").leave_parent()

            with it("should move its file back into the Backlog folder"):
                expect((self.backlog / "gift-cards.md").is_file()).to(be_true)

            with it("should show it as a card of its own again"):
                expect([card.title for card in self.board.column("Backlog").cards]).to(equal(["Checkout", "Gift cards"]))

        with context("whose parent has been started"):
            with before.each:
                self.parent = self.board.reads.backlog_item_called("Checkout").start("feature")

            with it("should start the child as a child ticket of the parent's ticket"):
                expect(self.board.placement.ticket("gift-cards").session.parent).to(equal("checkout"))

            with it("should keep the child's file in its own ticket's session folder"):
                expect((self.sessions.root / "gift-cards" / "gift-cards.md").read_text(encoding="utf-8")).to(contain("# Gift cards"))

            with it("should leave no folder behind in the Backlog"):
                expect((self.backlog / "checkout").exists()).to(be_false)

        # Every backlog-item tool names an item by its title, so two items of one title would leave one out of reach.
        with it("should refuse a new idea whose title makes the name of a child's file"):
            refusal = refusal_of(lambda: BacklogItem.create("Gift cards", project=self.sessions.project))
            expect(str(refusal)).to(equal("the Backlog already keeps an idea in .sessions/_backlog/checkout/gift-cards.md; give 'Gift cards' another title"))

        # A parent starts whole or not at all, so a child that cannot start leaves every item where it was.
        with context("whose child's title makes the name of a ticket already there"):
            with before.each:
                self.sessions.session("gift-cards")
                self.board.placement.reread()
                self.refusal = refusal_of(lambda: self.board.reads.backlog_item_called("Checkout").start("feature"))

            with it("should refuse the start, naming the child's taken name"):
                expect(str(self.refusal)).to(equal("a ticket named gift-cards already exists; give 'Gift cards' another title"))

            with it("should open no ticket for the parent"):
                expect(self.board.placement.ticket("checkout")).to(be_none)

            with it("should keep the parent and its child in the Backlog"):
                self.board.placement.reread()
                expect([child.title for child in self.board.reads.backlog_item_called("Checkout").children]).to(equal(["Gift cards"]))

        with context("whose child another call started after the parent was read"):
            with before.each:
                parent = self.board.reads.backlog_item_called("Checkout")
                parent.children
                other = Board(Sessions.of_project(self.sessions.project), BoardPractices(CatalogPractice.of_practices([Stories(), Ddd(), Ux()])))
                other.reads.backlog_item_called("Gift cards").start("story")
                self.refusal = refusal_of(lambda: parent.start("feature"))

            with it("should refuse the start, naming the child no longer in the Backlog"):
                expect(str(self.refusal)).to(equal("no backlog item titled 'Gift cards' on the board"))

            with it("should open no ticket for the parent"):
                expect(self.board.placement.ticket("checkout")).to(be_none)

    with context("that a person drops on a ticket moved back into the Backlog"):
        with before.each:
            self.sessions = SessionsFolder()
            self.sessions.backlog_item("returns.md", "Returns")
            folder = self.sessions.folder("_backlog/gift-cards")
            (folder / "gift-cards.md").write_text("# Gift cards\n\nSell them at the till.\n", encoding="utf-8")
            (folder / "session.json").write_text(json.dumps({"name": "gift-cards", "title": "Gift cards"}), encoding="utf-8")
            self.board = Board(Sessions.of_project(self.sessions.project), BoardPractices(CatalogPractice.of_practices([Stories(), Ddd(), Ux()])))

        with it("should refuse it, since that folder keeps the ticket's work"):
            expect(lambda: self.board.reads.backlog_item_called("Returns").nest_under(self.board.reads.backlog_item_called("Gift cards"))).to(raise_error(BacklogNestingError))

    # A board read asks every idea where it may be dropped, and each asks every other: looking on disk for each pair
    # made 49 ideas look about 4,000 times.
    with context("among several ideas that each offer where they may be dropped"):
        with before.each:
            self.sessions = SessionsFolder()
            for title in ("Checkout", "Gift cards", "Returns", "Wish lists", "Loyalty points"):
                self.sessions.backlog_item(f"{title.lower().replace(' ', '-')}.md", title)
            self.board = Board(Sessions.of_project(self.sessions.project), BoardPractices(CatalogPractice.of_practices([Stories(), Ddd(), Ux()])))
            self.backlog = str(self.sessions.root / "_backlog")
            # Each idea's own file is read for its title; the looks counted are those into the folders beside it.
            self.looks = []
            stat, listdir = os.stat, os.listdir
            def looked(call):
                return lambda path, *rest, **named: self.looks.append(str(path)) or call(path, *rest, **named)
            items = self.board.backlog_items
            with patch("os.stat", looked(stat)), patch("os.listdir", looked(listdir)):
                for item in items:
                    item.parent_choices

        with it("should look into each idea's folder at most twice"):
            into_folders = [path for path in self.looks if path.startswith(self.backlog) and not path.endswith(".md")]
            expect(len(into_folders)).to(be_below(2 * 5 + 1))

# Lines of other work a long session's log holds before a ticket's own, and the share of the time reading the log once
# for each fidelity a stage requires that reading the ticket's progress from them may take: the log's lines are each read
# once, never once for each fidelity (#159). Measured against a read of the same lines on the same machine, not seconds,
# because a machine busy with other work slows both alike.
OTHER_WORK_LINES = 5000
PROGRESS_SHARE_OF_A_READ_FOR_EACH_FIDELITY = 0.5
GENERATE_STORY_MAP = "generate /work, /work/docs stories story_map markdown stories no-chat"
VALIDATE_STORY_MAP_WITH_VIOLATIONS = "validate Stories story_map graph-rule actor-named-in-step map.md:12 no-chat"
VALIDATE_STORY_MAP = "validate Stories story_map no-chat"


def every_action(practice: str, practice_class: str, fidelity: str) -> list:
    return [
        f"generate /work {practice} {fidelity} markdown {practice} no-chat",
        f"validate {practice_class} {fidelity} no-chat",
    ]


DISCOVERY_DONE = every_action("stories", "Stories", "story_map") + every_action("ddd", "Ddd", "bounded_context") + every_action("ux", "Ux", "ia")


def board_with(lines: list):
    sessions = SessionsFolder()
    sessions.session("pawplace", title="PawPlace")
    sessions.session("pet-visits", *lines, title="Pet visits", scope="feature", parent="pawplace")
    return sessions.root, Board(Sessions.of_project(sessions.project), BoardPractices(CatalogPractice.of_practices([Stories(), Ddd(), Ux()])))


def family_board(*relatives: tuple):
    """pawplace with its open child pet-visits, as ``board_with`` makes them, and each of relatives, a session's name
    with its fields, such as ``("pet-walks", {"parent": "pawplace"})``; ``closed`` puts it in Complete."""
    sessions = SessionsFolder()
    sessions.session("pawplace", title="PawPlace")
    sessions.session("pet-visits", GENERATE_STORY_MAP, title="Pet visits", scope="feature", parent="pawplace")
    for name, fields in relatives:
        sessions.session(name, title=name, scope="feature", **fields)
    return sessions.root, Board(Sessions.of_project(sessions.project), BoardPractices(CatalogPractice.of_practices([Stories(), Ddd(), Ux()])))


def family_files(root: Path, name: str) -> tuple[str, str]:
    """The text of name's session.json and of its session log, as they are on disk; a log not written yet reads as empty."""
    log = root / name / "session.log"
    return (root / name / "session.json").read_text(encoding="utf-8"), log.read_text(encoding="utf-8") if log.is_file() else ""


def column_of(board, name: str) -> str:
    """The column name is in, read afresh, as the next board read finds it."""
    board.placement.reread()
    return board.placement.ticket(name).column.name


def ticket_with(lines: list):
    return board_with(lines)[1].placement.ticket("pet-visits")


def seconds_taken(call):
    """How long call takes, and what it answers. The garbage collector waits meanwhile: a collection that falls in the
    call looks through every object the whole spec run holds, and took the call from about 20 to over 60 milliseconds."""
    gc.collect()
    gc.disable()
    try:
        started = time.perf_counter()
        answer = call()
        return time.perf_counter() - started, answer
    finally:
        gc.enable()


def read_afresh(log: Path) -> list:
    """A session log read afresh once, as a ticket's progress reads it: each line parsed, with its words."""
    return [line.words for line in ParsedLog(log).read().lines]


def story_map(ticket):
    return next(progress for progress in ticket.progress if progress.fidelity.slug == "stories-story-map")


with description("a ticket") as self:
    with after.each:
        OPEN_PROJECTS.close_all()
        patch.stopall()

    # (S) Person --> Open Ticket Session
    with context("that has just been started"):
        with before.each:
            project = SessionsFolder().project
            Ticket.create("PawPlace", "initiative", project=project)
            self.ticket = Ticket.create("Pet visits", "feature", "pawplace", project=project)

        with it("should be in Discovery, in progress"):
            expect((self.ticket.column.name, self.ticket.is_done)).to(equal(("Discovery", False)))

        with it("should keep its title, scope, and parent"):
            expect((self.ticket.title, self.ticket.session.scope, self.ticket.session.parent)).to(equal(("Pet visits", "feature", "pawplace")))

        with it("should name Generate on story_map as next"):
            expect((self.ticket.next_fidelity.fidelity.slug, self.ticket.next_fidelity.next_action)).to(equal(("stories-story-map", "generate")))

        with it("should tell the agent the ticket, its stage, its next guidance, and the steps each fidelity goes through"):
            expect(self.ticket.agent_context).to(equal(
                'CDD session board: you are working on ticket pet-visits ("Pet visits"), in Discovery. Its next guidance is stories-story-map. '
                "Each fidelity goes through generate, then validate, and is done once its latest validate passes."
            ))

        with it("should command an action on its next fidelity in its own session, naming the formats chosen for it there"):
            expect(self.ticket.next_fidelity.commands["generate"]).to(equal("/actions-generate stories-story-map session=.sessions/pet-visits/session.json format=markdown"))

        # Before anyone chose stages for its session, the chat bar and the Files app show the stage it stands in.
        with it("should show its stage selected in its session's guidance selection"):
            expect([stage.title for stage in self.ticket.session.guidance.stages if stage.is_selected]).to(equal([self.ticket.column.name]))

        # Card 0bcd3fe6578c: the board read for the stage began an answer of its own, so a list of a session's files,
        # which asks the selection about each file, read the whole board again for each, minutes in all.
        with it("should read its stage within the answer being given, so it is read once for that answer"):
            answer = ANSWER_READS.current
            self.ticket.session.guidance.covered_stages
            expect(ANSWER_READS.current).to(equal(answer))

        with it("should command an action that takes no formats naming none"):
            expect(self.ticket.next_fidelity.commands["validate"]).to(equal("/actions-validate stories-story-map session=.sessions/pet-visits/session.json"))

        with it("should command every action its stage offers"):
            expect(list(self.ticket.next_fidelity.commands)).to(equal(["partition", "generate", "validate", "iterate", "sketch", "render", "document"]))

        # (S) Chat bar --> status line, Open App From Health Panel: the status line names the folder the chat's session
        # works in, and the Graph app opens on it.
        with it("should give its session's path as its repository's whole folder while its session works in the whole repository"):
            expect(data_of(self.ticket)["session_path"]).to(equal(str(Path(self.ticket.session.checkout.root).resolve())))

        # (S) Chat bar, Board App --> Open Ticket Chat: the Claude app opens a new chat from the link, and the person sends it.
        with it("should offer no link to a new chat while it has no worktree"):
            expect(data_of(self.ticket)["new_chat_link"]).to(equal(""))

        with context("with its worktree opened"):
            with before.each:
                self.worktree = "C:\\dev\\pawplace-pet-visits"
                with patch.object(TicketCheckout, "worktree", new_callable=PropertyMock, return_value=self.worktree):
                    self.link = urlsplit(data_of(self.ticket)["new_chat_link"])

            with it("should link a new chat in the Claude app"):
                expect(f"{self.link.scheme}://{self.link.netloc}{self.link.path}").to(equal("claude://code/new"))

            with it("should open that chat on its worktree"):
                expect(parse_qs(self.link.query)["folder"]).to(equal([self.worktree]))

            with it("should ask that chat to switch to its session before anything else"):
                expect(parse_qs(self.link.query)["q"][0]).to(contain("First call sessions.switch with name pet-visits"))

            # Requested 2026-11-17: activating a ticket sets up its session's areas before any work starts (roots, when requested).
            with it("should ask that chat to set up the session's areas with session.set_up_areas when the switch says it has no primary area of change"):
                expect(parse_qs(self.link.query)["q"][0]).to(contain("areas with session.set_up_areas before generating anything"))

    # (S) Board App --> Display Ticket Card, Place Ticket In Column
    with context("with its first logged work on a Specification fidelity"):
        with it("should be in Specification"):
            ticket = ticket_with(["generate /work/ux ux mockup html ux no-chat"])
            expect(ticket.column.name).to(equal("Specification"))

    # (S) Board App --> Display Fidelity Progress; (S) Person --> Generate Fidelity Output, Validate Fidelity
    with context("with a fidelity generated"):
        with before.each:
            self.lines = [GENERATE_STORY_MAP]

        with it("should show Generate done and Validate remaining for that fidelity"):
            expect(story_map(ticket_with(self.lines)).next_action).to(equal("validate"))

        # A long-running session's log holds tens of thousands of lines (#159): the board reads every ticket's progress
        # on each poll, so it reads the log's lines once, not once for each fidelity a stage requires.
        with context("among thousands of lines of other work in its session's log"):
            with before.all:
                other_work = [f"tool prompt-queue.show chat-{number} C:\\chats\\chat-{number}.jsonl 1-{number}" for number in range(OTHER_WORK_LINES)]
                sessions, board = board_with([*other_work, GENERATE_STORY_MAP])
                ticket = board.placement.ticket("pet-visits")
                self.read_seconds, self.read_story_map = seconds_taken(lambda: story_map(ticket))
                self.log_read_seconds, _ = seconds_taken(lambda: read_afresh(sessions / "pet-visits" / "session.log"))
                self.fidelities = len(ticket.progress)

            with it("should still find Generate done for that fidelity"):
                expect(data_of(self.read_story_map.action_states)["generate"]).to(equal("done"))

            with it("should read its progress in a fraction of the time reading the log takes for each fidelity"):
                expect(self.read_seconds).to(be_below(self.log_read_seconds * self.fidelities * PROGRESS_SHARE_OF_A_READ_FOR_EACH_FIDELITY))

        with context("with log lines whose paths hold spaces and commas"):
            with it("should still find the practice and fidelity by name"):
                ticket = ticket_with(["generate C:\\My Work, D:\\other files stories story_map markdown stories no-chat"])
                expect(data_of(story_map(ticket).action_states)["generate"]).to(equal("done"))

        with context("that has a validate naming graph-rule violations"):
            with before.each:
                self.lines.append(VALIDATE_STORY_MAP_WITH_VIOLATIONS)

            with it("should still need Validate for that fidelity"):
                expect(story_map(ticket_with(self.lines)).next_action).to(equal("validate"))

            # The chat bar draws one dot a practice from this, so it ranks no states of its own.
            with it("should send each practice of the stages shown at its least finished fidelity, violations first"):
                sent = data_of(ticket_with(self.lines).in_overview())["practice_progress"]
                expect([(each["practice"]["key"], each["state"]) for each in sent]).to(equal([("stories", "violations"), ("ddd", "not_started"), ("ux", "not_started")]))

        with context("that has a validate with no violations"):
            with before.each:
                self.lines.append(VALIDATE_STORY_MAP)

            with it("should show Validate done for that fidelity"):
                expect(data_of(story_map(ticket_with(self.lines)).action_states)).to(equal({"generate": "done", "validate": "done"}))

            with it("should match the practice's class name in the validate line to its folder name"):
                expect([progress.fidelity.slug for progress in ticket_with(self.lines).progress if progress.state != "not_started"]).to(equal(["stories-story-map"]))

            with it("should show the fidelity done"):
                expect(story_map(ticket_with(self.lines)).is_done).to(be_true)

            with it("should send each practice of the stages shown with its fidelities there, by their slugs"):
                sent = data_of(ticket_with(self.lines).in_overview())["practice_progress"]
                expect([(each["state"], [progress["fidelity"]["slug"] for progress in each["fidelities"]]) for each in sent]).to(
                    equal([("done", ["stories-story-map"]), ("not_started", ["ddd-bounded-context"]), ("not_started", ["ux-ia"])]))

            # (S) Person --> Send Action To Stage Practices: a stage head's bar shows the stage's work taken together.
            with it("should show Validate in progress across Discovery while one of its fidelities is validated"):
                ticket = ticket_with(self.lines)
                expect(data_of(ticket.work.in_stage(ticket.column).action_states)["validate"]).to(equal("in_progress"))

            with it("should show Generate done across Discovery only once every fidelity is generated"):
                ticket = ticket_with(self.lines)
                expect(data_of(ticket.work.in_stage(ticket.column).action_states)["generate"]).to(equal("in_progress"))

            with it("should allow across Discovery only the actions every fidelity allows"):
                ticket = ticket_with(self.lines)
                expect(ticket.work.in_stage(ticket.column).allowed_actions).not_to(contain("validate"))

    # (S) Person --> Complete Stage Work; (S) Person --> Move Ticket
    with context("with every required fidelity in its stage done"):
        with before.each:
            self.root, self.board = board_with(DISCOVERY_DONE)
            self.ticket = self.board.placement.ticket("pet-visits")

        # pet-visits is a child of pawplace, so it waits stacked in pawplace's card, which takes its stage and its Done.
        with it("should be done, waiting in its stage's done part"):
            expect((self.ticket.column.name, self.ticket.is_done, names(self.board.column("Discovery").done))).to(equal(("Discovery", True, ["pawplace"])))

        with it("should have no next"):
            expect(self.ticket.next_fidelity).to(be_none)

        with context("that a person has moved on"):
            with before.each:
                self.ticket.move_next()

            with it("should be in the next stage"):
                expect(self.ticket.column.name).to(equal("Specification"))

            with it("should write the stage it entered to its session log"):
                log = (self.root / "pet-visits" / "session.log").read_text(encoding="utf-8")
                expect(log.splitlines()[-1]).to(contain("move Specification"))

            # The ticket's record is its session.json, so its stage never depends on which log lines a branch has.
            with it("should keep the stage it entered in its session.json"):
                saved = json.loads((self.root / "pet-visits" / "session.json").read_text(encoding="utf-8"))
                expect((saved["stage"], saved.get("stage_mark", ""))).to(equal(("Specification", "")))

            with context("with its session log no longer naming the move"):
                with before.each:
                    (self.root / "pet-visits" / "session.log").write_text("".join(f"{line}\n" for line in DISCOVERY_DONE), encoding="utf-8")

                with it("should still be in the stage its session.json names"):
                    expect(self.board.placement.ticket("pet-visits").column.name).to(equal("Specification"))

    # (S) Person --> Mark Ticket Done In Stage
    with context("with its stage not done"):
        with before.each:
            self.ticket = ticket_with([GENERATE_STORY_MAP])

        with it("should stay in its stage"):
            expect(self.ticket.column.name).to(equal("Discovery"))

        with context("that a person has moved on"):
            with before.each:
                self.ticket.move_next()

            with it("should be done in its stage, in the same column"):
                expect((self.ticket.column.name, self.ticket.is_done)).to(equal(("Discovery", True)))

            with it("should keep its done mark in its session.json"):
                kept = self.ticket.session.record.extra("ticket")
                expect((kept.get("stage"), kept.get("stage_mark"))).to(equal(("Discovery", "done")))

            with it("should have no next"):
                expect(self.ticket.next_fidelity).to(be_none)

    # (S) Person --> Send Next Fidelity Action
    with context("that a person has moved on with an earlier stage's fidelity still to validate"):
        with before.each:
            self.ticket = ticket_with([GENERATE_STORY_MAP])
            self.ticket.move_to("Specification")

        with it("should name Validate on that fidelity as next"):
            expect((self.ticket.next_fidelity.fidelity.slug, self.ticket.next_fidelity.next_action)).to(equal(("stories-story-map", "validate")))

    # (S) Person --> Drag Ticket To A Stage
    with context("that a person has dragged into a later stage's done part"):
        with before.each:
            self.ticket = ticket_with([GENERATE_STORY_MAP])
            self.ticket.move_to("Implementation", done=True)

        with it("should be done in that stage"):
            expect((self.ticket.column.name, self.ticket.is_done)).to(equal(("Implementation", True)))

    with context("that a person has dragged back into its own stage's in progress part"):
        with before.each:
            self.root, board = board_with(DISCOVERY_DONE)
            self.ticket = board.placement.ticket("pet-visits")
            self.ticket.move_to("Discovery")

        with it("should be in progress in that stage"):
            expect((self.ticket.column.name, self.ticket.is_done)).to(equal(("Discovery", False)))

    with context("that a person has dragged out of Complete"):
        with before.each:
            self.root, board = board_with([GENERATE_STORY_MAP])
            self.moved = board.placement.ticket("pet-visits").close().move_to("Specification")

        with it("should be open again, in progress in that stage"):
            expect((self.moved.column.name, self.moved.is_done)).to(equal(("Specification", False)))

    # Card 65f1510b86a4: ticket.move_to(stage="implementation") was refused with NotAStageError.
    with context("that a person moves into a stage named in other capitals"):
        with before.each:
            self.root, board = board_with([GENERATE_STORY_MAP])
            self.moved = board.placement.ticket("pet-visits").move_to("implementation")

        with it("should be in that stage"):
            expect(self.moved.column.name).to(equal("Implementation"))

    # Card 88aa6797c93a: a close puts a ticket in Complete, which asks what to do with its work; a move never does.
    with context("that a person moves into Complete"):
        with before.each:
            self.root, self.board = board_with([GENERATE_STORY_MAP])
            self.refusal = refusal_of(lambda: self.board.placement.ticket("pet-visits").move_to("Complete"))

        with it("should refuse it as no stage"):
            expect(self.refusal).to(be_a(NotAStageError))

        with it("should stay where it was"):
            expect(column_of(self.board, "pet-visits")).to(equal("Discovery"))

    # (S) Person --> Choose Ticket Practices
    with context("with every practice but Stories turned off"):
        with before.each:
            self.ticket = ticket_with(every_action("stories", "Stories", "story_map"))
            # Turned off through the session's own practices, which opens no graph: the state is the session's record.
            next(practice for practice in self.ticket.session.practices.every if practice.name == "ddd").enable(False)
            next(practice for practice in self.ticket.session.practices.every if practice.name == "ux").enable(False)

        with it("should be done with the one practice it works on"):
            expect(self.ticket.is_done).to(be_true)

    # A person finishing or dropping work closes it from whatever stage it reached, not only from Implementation's Done.
    with context("that is in progress in a stage and not open"):
        with before.each:
            self.root, board = board_with([GENERATE_STORY_MAP])
            self.ticket = board.placement.ticket("pet-visits")

        with it("should take Complete as a place to drop it"):
            expect(self.ticket.drop_targets).to(contain("Complete"))

        # The page lights a stage's list only where Python says the ticket can land, so a drop never meets a refusal.
        with it("should take every column as a place to drop it, in the board's order"):
            expect(self.ticket.drop_targets).to(equal(["Backlog", "Discovery", "Specification", "Implementation", "Hardening", "Complete"]))

        # A parent dropped on a stage moves there with its children (card 65f1510b86a4); it waits for them to close.
        with it("should take every stage as a place to drop its parent, which moves there with its children"):
            expect(self.ticket.parent.drop_targets).to(equal(["Backlog", "Discovery", "Specification", "Implementation", "Hardening"]))

    # (S) Person --> Close Active Session
    with context("that has been closed"):
        with before.each:
            self.root, board = board_with([GENERATE_STORY_MAP])
            self.closed = board.placement.ticket("pet-visits").close()

        with it("should be in Complete"):
            expect(self.closed.column.name).to(equal("Complete"))

        with it("should have its folder in closed"):
            expect((self.root / "_complete" / "pet-visits" / "session.log").is_file()).to(be_true)

    # Card adee78d3af14: a drop above a closed card closed the ticket and committed that close before its place in
    # Complete was kept, which went in a second commit, so a place that could not be kept left it closed and unplaced.
    with context("that is an open ticket dropped above a closed ticket"):
        with before.each:
            self.root, board = board_with([GENERATE_STORY_MAP])
            board.sessions.create("order-history", self.root.parent, title="Order history")
            board.sessions.create("checkout", self.root.parent, title="Checkout")
            closed_other = board.placement.ticket("order-history").close()
            self.saved = []
            patch.object(SessionSaves, "later", lambda saves, message: self.saved.append(("later", message))).start()
            patch.object(SessionSaves, "now", lambda saves, message: self.saved.append(("now", message))).start()
            self.drop = lambda: board.placement.ticket("checkout").move_before(closed_other)

        with after.each:
            patch.stopall()

        with it("should keep its place in Complete before the commit that saves its close, so one commit holds both"):
            self.drop()
            expect(self.saved[-2:]).to(equal([("later", "sessions: move checkout before order-history in Complete"), ("now", "sessions: close checkout")]))

        # Card 0f86563fb02f: the commit ran in a finally, so its own failure took the place of the one that stopped the
        # place being kept, and the person was told only that git refused.
        with context("with a place in Complete that cannot be kept and a commit that fails"):
            with before.each:
                def kept_or_refused(saves, message):
                    if message.startswith("sessions: move"):
                        raise OSError("the order of Complete is held open by another program")
                    self.saved.append(("later", message))

                def refused(saves, message):
                    raise OSError("git refused the commit")

                patch.object(SessionSaves, "later", kept_or_refused).start()
                patch.object(SessionSaves, "now", refused).start()
                self.refusal = refusal_of(self.drop)

            with it("should refuse the drop with the failure that kept its place from being kept"):
                expect(str(self.refusal)).to(equal("the order of Complete is held open by another program"))

            with it("should say beside it why the close was not committed"):
                expect(" ".join(getattr(self.refusal, "__notes__", []))).to(contain("git refused the commit"))

    # A parent moves only with its children, so it closes only once they have; a close or a drop above a closed card
    # that went through left each open child drawn twice, as a card of its own and inside the closed parent.
    with context("that is the parent of an open child"):
        with before.each:
            self.root, board = board_with([GENERATE_STORY_MAP])
            board.sessions.create("order-history", self.root.parent, title="Order history")
            self.closed_other = board.placement.ticket("order-history").close()
            self.parent = board.placement.ticket("pawplace")

        with it("should refuse its close, saying a parent moves only with its children"):
            expect(str(refusal_of(lambda: self.parent.close()))).to(equal("pawplace has child tickets; a parent moves only with its children"))

        with it("should refuse a drop above a closed ticket"):
            expect(refusal_of(lambda: self.parent.move_before(self.closed_other))).to(be_a(ParentMovesWithChildrenError))

        with it("should stay open after both are refused"):
            refusal_of(lambda: self.parent.close())
            refusal_of(lambda: self.parent.move_before(self.closed_other))
            expect((self.root / "pawplace" / "session.json").is_file()).to(be_true)

        # Card 65f1510b86a4: the person moved graph-fixes to Implementation and no tool could, even once each child had
        # been moved there by hand.
        with context("that a person moves into a stage"):
            with before.each:
                self.moved = self.parent.move_to("Implementation")

            with it("should show in that stage"):
                expect(self.moved.board.placement.ticket("pawplace").column.name).to(equal("Implementation"))

            with it("should take its open child there with it"):
                expect(self.moved.board.placement.ticket("pet-visits").column.name).to(equal("Implementation"))

        with context("that a person drops into its own child's stage's Done"):
            with before.each:
                self.moved = self.parent.move_to("Discovery", done=True)

            with it("should take its open child into Done with it"):
                child = self.moved.board.placement.ticket("pet-visits")
                expect((child.column.name, child.is_done)).to(equal(("Discovery", True)))

        with context("once its child has closed"):
            with before.each:
                self.parent.board.placement.ticket("pet-visits").close()
                self.closed = self.parent.board.placement.ticket("pawplace").close()

            with it("should close"):
                expect(self.closed.column.name).to(equal("Complete"))

        with it("should refuse Move next, which moves it alone"):
            expect(refusal_of(lambda: self.parent.move_next())).to(be_a(ParentMovesWithChildrenError))

        with it("should refuse Move previous, which moves it alone"):
            expect(refusal_of(lambda: self.parent.move_previous())).to(be_a(ParentMovesWithChildrenError))

        # Card d02277c6d140: a drop of the parent above a card in another stage moves it as a drag onto that stage does.
        with context("that a person drops above a card in another stage"):
            with before.each:
                board = self.parent.board
                board.sessions.create("checkout", self.root.parent, title="Checkout")
                board.placement.ticket("checkout").move_to("Implementation")
                self.parent.board.placement.reread()
                placement = self.parent.board.placement
                placement.ticket("pawplace").move_before(placement.ticket("checkout"))

            with it("should take its open child into that stage with it"):
                self.parent.board.placement.reread()
                expect(self.parent.board.placement.ticket("pet-visits").column.name).to(equal("Implementation"))

            # Card 88aa6797c93a: the parent's own card is the one dropped, so it lands just above the card it was dropped on.
            with it("should show the parent just above that card, in that stage"):
                board = self.parent.board
                board.placement.reread()
                cards = [card.name for card in board.stage("Implementation").in_progress]
                expect(cards.index("pawplace")).to(equal(cards.index("checkout") - 1))

        with context("that a person moves into the Backlog, named in other capitals"):
            with before.each:
                self.moved = self.parent.move_to("backlog")

            with it("should become a backlog item"):
                expect(self.moved).to(be_a(BacklogItem))

            with it("should take its open child out of every stage with it"):
                board = self.parent.board
                board.placement.reread()
                expect([card.name for stage in board.stages for card in [*stage.in_progress, *stage.done]]).not_to(contain("pet-visits"))

    # Card d02277c6d140: a parent moved into a stage moves only the open children that stand behind it.
    with context("that is the parent of a family spread over the board"):
        with context("with a closed child"):
            with before.each:
                self.root, self.board = family_board(("pet-photos", {"parent": "pawplace", "closed": True}))
                self.board.placement.ticket("pawplace").move_to("Implementation")

            with it("should leave the closed child in Complete"):
                expect(column_of(self.board, "pet-photos")).to(equal("Complete"))

        with context("with a child ahead of the stage it is moved into"):
            with before.each:
                self.root, self.board = family_board()
                self.board.placement.ticket("pet-visits").move_to("Hardening")
                self.board.placement.reread()
                self.board.placement.ticket("pawplace").move_to("Specification")

            with it("should leave that child where it is"):
                expect(column_of(self.board, "pet-visits")).to(equal("Hardening"))

            # Card 88aa6797c93a: a parent shows in the stage of its child furthest back, so a drag before every child
            # leaves it beside them.
            with it("should show the parent in the stage of that child"):
                expect(column_of(self.board, "pawplace")).to(equal("Hardening"))

        # Card 88aa6797c93a: a child in the Backlog is an idea, not a ticket on a stage, so a drag of its parent leaves it.
        with context("with a child in the Backlog"):
            with before.each:
                self.root, self.board = family_board(("pet-walks", {"parent": "pawplace"}))
                self.board.placement.ticket("pet-walks").move_to("Backlog")
                self.board.placement.reread()
                self.board.placement.ticket("pawplace").move_to("Implementation")

            with it("should leave that child in the Backlog"):
                self.board.placement.reread()
                expect([item.title for item in self.board.backlog_items]).to(contain("pet-walks"))

            with it("should give that child no stage"):
                expect(json.loads((self.root / "_backlog" / "pet-walks" / "session.json").read_text(encoding="utf-8")).get("stage")).to(be_none)

        with context("with a grandchild behind the stage it is moved into"):
            with before.each:
                self.root, self.board = family_board(("visit-booking", {"parent": "pet-visits"}))
                self.board.placement.ticket("pawplace").move_to("Implementation")

            with it("should take the grandchild there too"):
                expect(column_of(self.board, "visit-booking")).to(equal("Implementation"))

        # A session.json a killed writer left half written is refused by name; the family's other moves wait for it.
        with context("with a child whose session.json cannot be read when it moves"):
            with before.each:
                self.root, self.board = family_board(("pet-walks", {"parent": "pawplace"}))
                parent = self.board.placement.ticket("pawplace")
                parent.children
                (self.root / "pet-walks" / "session.json").write_text("{half written", encoding="utf-8")
                self.refusal = refusal_of(lambda: parent.move_to("Implementation"))

            with it("should refuse the move, naming the file"):
                expect(str(self.refusal)).to(contain("pet-walks"))

            with it("should move no other ticket of the family"):
                (self.root / "pet-walks" / "session.json").write_text('{"name": "pet-walks", "parent": "pawplace"}', encoding="utf-8")
                expect(column_of(self.board, "pet-visits")).to(equal("Discovery"))

            # Card 88aa6797c93a: the parent itself is written last, so a refusal partway leaves it unmoved too.
            with it("should leave the parent in its column, with no stage kept for it"):
                (self.root / "pet-walks" / "session.json").write_text('{"name": "pet-walks", "parent": "pawplace"}', encoding="utf-8")
                kept = json.loads((self.root / "pawplace" / "session.json").read_text(encoding="utf-8"))
                expect((column_of(self.board, "pawplace"), kept.get("stage"))).to(equal(("Discovery", None)))

        # Card 88aa6797c93a: the check read session.json past this answer's reads and kept nothing, and a file that was
        # not there read as empty, so a child whose session.json had gone passed and its move wrote a new one.
        with context("with a child whose session.json is gone when it moves"):
            with before.each:
                self.root, self.board = family_board(("pet-walks", {"parent": "pawplace"}))
                parent = self.board.placement.ticket("pawplace")
                parent.children
                (self.root / "pet-walks" / "session.json").unlink()
                self.refusal = refusal_of(lambda: parent.move_to("Implementation"))

            with it("should refuse the move, naming the child"):
                expect(str(self.refusal)).to(contain("pet-walks"))

            with it("should write no new session.json for it"):
                expect((self.root / "pet-walks" / "session.json").is_file()).to(be_false)

        # Card c7229069f6d5: the parent is checked after every child, so children that passed the check are written
        # only once the parent has passed it too.
        with context("with a parent whose session.json is gone after its children passed the check"):
            with before.each:
                self.root, self.board = family_board(("pet-walks", {"parent": "pawplace"}))
                parent = self.board.placement.ticket("pawplace")
                parent.children
                (self.root / "pawplace" / "session.json").unlink()
                self.refusal = refusal_of(lambda: parent.move_to("Implementation"))

            with it("should refuse the move, naming the parent"):
                expect(str(self.refusal)).to(contain("pawplace"))

            with it("should write no stage for either child"):
                stages = [json.loads((self.root / name / "session.json").read_text(encoding="utf-8")).get("stage") for name in ("pet-visits", "pet-walks")]
                expect(stages).to(equal([None, None]))

        # Card 0f86563fb02f: each child was written before the parent, so a parent write that failed left the children
        # moved and the parent where it was.
        with context("with a parent whose session.json cannot be written after its children passed the check"):
            with before.each:
                self.root, self.board = family_board(("pet-walks", {"parent": "pawplace"}))
                parent = self.board.placement.ticket("pawplace")
                parent.children
                self.children = ("pet-visits", "pet-walks")
                self.before = {name: family_files(self.root, name) for name in self.children}
                held_open, written = (self.root / "pawplace" / "session.json").resolve(), JsonFile.write

                def write(file, json_object):
                    if Path(file.path).resolve() == held_open:
                        raise PermissionError(f"{file.path} is held open by another program")
                    return written(file, json_object)

                with patch.object(JsonFile, "write", write):
                    self.refusal = refusal_of(lambda: parent.move_to("Implementation"))

            with it("should refuse the move, saying why the parent's file could not be written"):
                expect(str(self.refusal)).to(contain("held open by another program"))

            with it("should leave each child's session.json as it was"):
                expect([family_files(self.root, name)[0] for name in self.children]).to(equal([self.before[name][0] for name in self.children]))

            with it("should write no move into any child's session log"):
                expect([family_files(self.root, name)[1] for name in self.children]).to(equal([self.before[name][1] for name in self.children]))

        # Card f35388ae2983: a closed parent's folder was moved out of Complete before its place was written, so a write
        # that failed left it reopened in the stage it was closed from.
        with context("with a closed parent whose session.json cannot be written once it is reopened"):
            with before.each:
                sessions = SessionsFolder()
                sessions.session("pawplace", title="PawPlace", closed=True)
                sessions.session("pet-visits", title="Pet visits", scope="feature", parent="pawplace", closed=True)
                self.root = sessions.root
                self.board = Board(Sessions.of_project(sessions.project), BoardPractices(CatalogPractice.of_practices([Stories(), Ddd(), Ux()])))
                held_open, written = (self.root / "pawplace" / "session.json").resolve(), JsonFile.write

                def write(file, json_object):
                    if Path(file.path).resolve() == held_open:
                        raise PermissionError(f"{file.path} is held open by another program")
                    return written(file, json_object)

                with patch.object(JsonFile, "write", write):
                    self.refusal = refusal_of(lambda: self.board.placement.ticket("pawplace").move_to("Specification"))

            with it("should refuse the move, saying why the parent's file could not be written"):
                expect(str(self.refusal)).to(contain("held open by another program"))

            with it("should leave the parent closed, in Complete"):
                expect(column_of(self.board, "pawplace")).to(equal("Complete"))

    # A stacked child is no card of its own in any column, so a drop above or below it orders nothing; the drop once
    # moved the ticket into the other's stage first, and kept that move while answering the refusal.
    with context("that is stacked inside its parent, beside a ticket in another stage"):
        with before.each:
            self.root, self.board = board_with([GENERATE_STORY_MAP])
            self.board.sessions.create("order-history", self.root.parent, title="Order history")
            self.board.placement.ticket("order-history").move_to("Implementation")

        def stage_of(self, name: str) -> str:
            self.board.placement.reread()
            return self.board.placement.ticket(name).column.name

        with it("should refuse a drop of it above the other, before it moves"):
            child, other = self.board.placement.ticket("pet-visits"), self.board.placement.ticket("order-history")
            expect(str(refusal_of(lambda: child.move_before(other)))).to(equal("'pet-visits' is not a card of its own in Implementation"))

        with it("should stay in its stage after the drop is refused"):
            refusal_of(lambda: self.board.placement.ticket("pet-visits").move_before(self.board.placement.ticket("order-history")))
            expect(self.stage_of("pet-visits")).to(equal("Discovery"))

        with it("should leave the other in its stage when the other is dropped above it"):
            refusal_of(lambda: self.board.placement.ticket("order-history").move_before(self.board.placement.ticket("pet-visits")))
            expect(self.stage_of("order-history")).to(equal("Implementation"))

    # A misspelt step was once ignored, so a person's choice silently did nothing; it is refused before anything changes.
    with context("that a close names a step leaving does not take"):
        with before.each:
            self.root, board = board_with([GENERATE_STORY_MAP])
            self.ticket = board.placement.ticket("pet-visits")

        with it("should refuse the close, naming the step"):
            expect(lambda: self.ticket.close(["comit"])).to(raise_error(UnknownLeavingStepError, contain("comit")))

        with it("should leave the ticket open"):
            try:
                self.ticket.close(["comit"])
            except UnknownLeavingStepError:
                pass
            expect((self.root / "pet-visits" / "session.log").is_file()).to(be_true)

    # (S) Person --> Archive Ticket
    with context("that has been archived"):
        with before.each:
            self.root, self.board = board_with([GENERATE_STORY_MAP])
            self.board.placement.ticket("pet-visits").archive()

        with it("should be off the board"):
            expect(names(self.board.tickets)).not_to(contain("pet-visits"))

        with it("should have its folder in the archive"):
            expect((self.root / "_archive" / "pet-visits" / "session.log").is_file()).to(be_true)


def _progress(state: str, report_file: str) -> SimpleNamespace:
    """A fidelity's progress as a stage's work reads it for its report: its state and its latest report."""
    return SimpleNamespace(state=state, report_file=report_file)


# A stage head's link opens one fidelity's report: the board takes the one Python names and picks none of its own.
with description("a ticket's work in one stage taken together") as self:
    with it("should open the report of the first fidelity left with violations"):
        done, failing = _progress("done", "done.md"), _progress("violations", "failing.md")
        expect(StageWork(None, None, [done, failing]).reported).to(be(failing))

    with it("should open the first report when no fidelity is left with violations"):
        unreported, done = _progress("not_started", ""), _progress("done", "done.md")
        expect(StageWork(None, None, [unreported, done]).reported).to(be(done))

    with it("should open no report while no fidelity has one"):
        expect(StageWork(None, None, [_progress("not_started", "")]).reported).to(be_none)
