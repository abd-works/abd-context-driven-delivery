"""Heavy spec: the board's tools on a project that is a real git repository, activating, opening, leaving, and
closing tickets on branches and worktrees. Kept apart from kanban_tools_spec.py because each example makes a
repository."""
import json
import os
import shutil
import subprocess
import time
from pathlib import Path
from unittest.mock import patch

from expects import be_false, be_true, contain, equal, expect
from mamba import after, before, context, description, it

from harness.installation.repository_toolsets import RepositoryToolsets

RepositoryToolsets(Path(__file__).resolve().parents[2]).ensure_import_path()

from harness.chat.chat import CHAT_GONE_SECONDS, Chat  # noqa: E402
from harness.installation.data_class import DataClass  # noqa: E402
from space.repo.repo import Branch, Repo  # noqa: E402
from space.session import Sessions  # noqa: E402
from space.repo.cdd_written import PROGRESS_CACHE_FILE  # noqa: E402

from space.kanban.board_tools_examples import ProjectTools  # noqa: E402
from space.session.spec_support.throwaway_project import OPEN_PROJECTS
from space.session.spec_support.spec_folders import SPEC_FOLDERS

# The session records with nothing left off origin's main: none uncommitted, none unpushed.
SAVED = {"uncommitted": "", "unpushed": ""}
# How long a check waits for the saving thread to commit and push a change, and how often it looks.
SAVE_WAIT_SECONDS = 20
SAVE_POLL_SECONDS = 0.2


def repository_with_two_tickets(project: ProjectTools) -> ProjectTools:
    """The project made a git repository with one commit, holding two tickets."""
    subprocess.run(["git", "init", "-q", "-b", "main"], cwd=project.root, check=False)
    # A CDD project ignores the board's progress cache, which it writes beside each ticket's records after a read.
    (project.root / ".gitignore").write_text(f".sessions/**/{PROGRESS_CACHE_FILE}\n", encoding="utf-8")
    subprocess.run(["git", "add", ".gitignore"], cwd=project.root, check=True)
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "-m", "start"], cwd=project.root, check=True)
    project.ticket("pet-visits", title="Pet visits")
    project.ticket("sign-up", title="Sign up")
    return project


class LiveChats:
    """Live chats, as the board finds them: each checked in to the cdd chats folder, with a Claude config folder of
    their own, where a chat's title is read. Both folders are throwaway ones of their own."""

    def __init__(self) -> None:
        self.chats = Path(SPEC_FOLDERS.made(prefix="kanban-chats-"))
        self.claude_config = Path(SPEC_FOLDERS.made(prefix="kanban-claude-config-"))
        self._prior = {name: os.environ.get(name) for name in ("CDD_CHATS_FOLDER", "CLAUDE_CONFIG_DIR")}
        os.environ["CDD_CHATS_FOLDER"] = str(self.chats)
        os.environ["CLAUDE_CONFIG_DIR"] = str(self.claude_config)

    def check_in(self, chat: str, name: str, folder: Path) -> None:
        Chat.load(chat).check_in(name=name, folder=str(folder))

    def close(self) -> None:
        for name, value in self._prior.items():
            if value is None:
                os.environ.pop(name, None)
            else:
                os.environ[name] = value
        shutil.rmtree(self.chats, ignore_errors=True)
        shutil.rmtree(self.claude_config, ignore_errors=True)


with description("the board tools") as self:
    # A context whose examples only read what one action left makes its project once, in a before.all, as
    # shared_project; every other example gets a project of its own.
    with before.all:
        self.shared_project = None

    with before.each:
        self.project = self.shared_project or ProjectTools()

    with after.each:
        if self.shared_project is None:
            OPEN_PROJECTS.close_all()
            patch.stopall()

    # (E) See Work On Session Board
    # (S) Person --> Activate Ticket
    with context("with a git repository and two tickets"):
        with before.each:
            if self.project is not self.shared_project:
                repository_with_two_tickets(self.project)

        # (S) Person --> Open Ticket Session
        # A ticket opens from main in its own worktree, where its own chat works; the chat that opened it stays on main.
        # Opening it is the one action here: every example reads what it left, so it opens once for them all.
        with context("that opens a ticket from the repository's own folder"):
            with before.all:
                self.shared_project = repository_with_two_tickets(ProjectTools())
                self.shared_project.call("ticket.activate", ticket="sign-up")
                self.opened = Path(self.shared_project.ticket_json("sign-up")["worktree"])

            with after.all:
                subprocess.run(["git", "worktree", "remove", "--force", str(self.opened)], cwd=self.shared_project.root, check=False)
                self.shared_project.close()

            with it("should open the ticket's own worktree on its branch"):
                branch = subprocess.run(["git", "rev-parse", "--abbrev-ref", "HEAD"], cwd=self.opened, check=True, capture_output=True, text=True)
                expect(branch.stdout.strip()).to(equal("sign-up"))

            with it("should leave the repository's own folder on main"):
                expect(Repo(self.project.root).current_branch.name).to(equal("main"))

            with it("should keep main as the session of the chat that opened it"):
                expect(self.project.call("board.show")["active"]["name"]).to(equal("main"))

            with it("should keep the ticket's session folder in the repository's own .sessions"):
                expect((self.project.root / ".sessions" / "sign-up" / "session.json").is_file()).to(be_true)

            with it("should read the sessions of a chat in the worktree from the repository's own .sessions"):
                expect(Sessions(self.opened).folder).to(equal(self.project.root.resolve() / ".sessions"))

            with it("should give a chat in the worktree the ticket's session"):
                expect(Sessions(self.opened).current().name).to(equal("sign-up"))

            # Closing a ticket that is open asks what to do with its work, so its Close dialog lets it into Complete.
            with it("should let the open ticket be dropped on the Backlog, every stage, and Complete"):
                expect(self.project.ticket_json("sign-up")["drop_targets"]).to(equal(["Backlog", "Discovery", "Specification", "Implementation", "Hardening", "Complete"]))

            # A ticket not opened has no worktree or chat to wind up, so dropping it on Complete closes it at once.
            with it("should let a ticket not opened be dropped on the Backlog, every stage, and Complete"):
                expect(self.project.ticket_json("pet-visits")["drop_targets"]).to(equal(["Backlog", "Discovery", "Specification", "Implementation", "Hardening", "Complete"]))

            # The board offers Close on an open ticket's card even while no chosen chat works on it.
            with it("should say the ticket is open"):
                expect(self.project.ticket_json("sign-up")["is_open"]).to(be_true)

            with it("should say a ticket not opened is not open"):
                expect(self.project.ticket_json("pet-visits")["is_open"]).to(be_false)

            with it("should offer to delete its worktree when closing it"):
                expect(self.project.call("ticket.close_choices", ticket="sign-up")["choices"]).to(contain("delete_worktree"))
            with context("that is opened again"):
                with before.all:
                    self.shared_project.call("ticket.activate", ticket="sign-up")

                with it("should keep the worktree it has"):
                    expect(Path(self.project.ticket_json("sign-up")["worktree"]).resolve()).to(equal(self.opened.resolve()))

        # Every ticket's record is kept on main: each change a tool makes to one is committed there and pushed at once.
        with context("with main pushed to an origin"):
            with before.each:
                self.origin = Path(SPEC_FOLDERS.made(prefix="kanban-origin-"))
                subprocess.run(["git", "init", "-q", "--bare", str(self.origin)], check=True)
                subprocess.run(["git", "remote", "add", "origin", str(self.origin)], cwd=self.project.root, check=True)
                subprocess.run(["git", "push", "-q", "-u", "origin", "main"], cwd=self.project.root, check=True)

            with after.each:
                shutil.rmtree(self.origin, ignore_errors=True)

            def records_on_origin(self) -> dict:
                """What is left of the session records off origin's main: files not committed, and commits not pushed.
                A session's change is committed and pushed on the saving thread a moment after the tool answers, so
                this waits for it to land, up to SAVE_WAIT_SECONDS, before answering what is left."""
                deadline = time.monotonic() + SAVE_WAIT_SECONDS
                while True:
                    # Without optional locks: a plain status writes git's index as it reads it, holding index.lock,
                    # and the save's own git add on the saving thread then fails on that lock.
                    status = subprocess.run(["git", "--no-optional-locks", "status", "--porcelain", "--", ".sessions"], cwd=self.project.root, check=True, capture_output=True, text=True)
                    unpushed = subprocess.run(["git", "rev-list", "origin/main..main"], cwd=self.project.root, check=True, capture_output=True, text=True)
                    left = {"uncommitted": status.stdout.strip(), "unpushed": unpushed.stdout.strip()}
                    if left == SAVED or time.monotonic() > deadline:
                        return left
                    time.sleep(SAVE_POLL_SECONDS)

            with it("should commit and push a new ticket's record"):
                self.project.call("ticket.create", title="Order history")
                expect(self.records_on_origin()).to(equal(SAVED))

            with it("should commit and push a ticket's move to the next column"):
                self.project.call("ticket.move_next", ticket="sign-up")
                expect(self.records_on_origin()).to(equal(SAVED))

            with it("should commit and push a ticket's move back"):
                self.project.call("ticket.move_to", ticket="sign-up", stage="Specification")
                self.project.call("ticket.move_previous", ticket="sign-up")
                expect(self.records_on_origin()).to(equal(SAVED))

            with it("should commit and push a ticket's move straight into a stage"):
                self.project.call("ticket.move_to", ticket="sign-up", stage="Implementation", done=True)
                expect(self.records_on_origin()).to(equal(SAVED))

            with it("should commit and push a ticket sent back to the Backlog"):
                self.project.call("ticket.move_to", ticket="sign-up", stage="Backlog")
                expect(self.records_on_origin()).to(equal(SAVED))

            with it("should commit and push an archived ticket"):
                self.project.call("ticket.archive", ticket="sign-up")
                expect(self.records_on_origin()).to(equal(SAVED))

            with it("should commit and push the chat assigned to a ticket"):
                self.project.call("ticket.assign_chat", ticket="sign-up", chat="picked")
                expect(self.records_on_origin()).to(equal(SAVED))

            with it("should commit and push a new backlog item"):
                self.project.call("backlog-item.create", title="Gift cards", text="Sell gift cards.")
                expect(self.records_on_origin()).to(equal(SAVED))

            with it("should commit and push a ticket started from the Backlog"):
                self.project.backlog_item("returns.md", "Returns and refunds")
                self.project.call("backlog-item.start", backlog_item="Returns and refunds")
                expect(self.records_on_origin()).to(equal(SAVED))

            with context("with a ticket opened in its worktree"):
                with before.each:
                    self.project.call("ticket.activate", ticket="sign-up")
                    self.opened = Path(self.project.ticket_json("sign-up")["worktree"])

                with after.each:
                    subprocess.run(["git", "worktree", "remove", "--force", str(self.opened)], cwd=self.project.root, check=False)

                with it("should commit and push the branch and worktree it records"):
                    expect(self.records_on_origin()).to(equal(SAVED))

                with it("should commit and push its record again when it is opened again"):
                    (self.project.root / ".sessions" / "sign-up" / "session.json").write_text(json.dumps({"name": "sign-up"}), encoding="utf-8")
                    self.project.call("ticket.activate", ticket="sign-up")
                    expect(self.records_on_origin()).to(equal(SAVED))

        with it("should say a ticket has no branch yet"):
            expect(self.project.call("ticket.branch", ticket="sign-up")["exists"]).to(be_false)

        # A ticket's checkout holds its own branch, made once with the ticket however many of its answers ask for it.
        with context("whose closing choices are asked for twice"):
            with before.each:
                with patch.object(Repo, "branch_named", autospec=True, side_effect=Repo.branch_named) as made:
                    self.answers = [self.project.call("ticket.close_choices", ticket="sign-up") for _ in range(2)]
                self.own_branches_made = sum(1 for call in made.call_args_list if call.args[1] == "sign-up")

            with it("should make the ticket's own branch once for each ticket the calls read"):
                expect(self.own_branches_made).to(equal(2))

            with it("should give the same answers each time"):
                expect(self.answers[1]).to(equal(self.answers[0]))

        with it("should name no worktree for a ticket that has none"):
            expect(self.project.ticket_json("sign-up")["worktree"]).to(equal(""))

        # The board finds a ticket's chat by the worktree the ticket's work is in.
        with context("with a worktree opened for a ticket"):
            with before.each:
                self.worktree = self.project.root.parent / f"{self.project.root.name}-sign-up"
                subprocess.run(["git", "worktree", "add", "-q", "-b", "sign-up", str(self.worktree)], cwd=self.project.root, check=True)

            with after.each:
                subprocess.run(["git", "worktree", "remove", "--force", str(self.worktree)], cwd=self.project.root, check=False)

            with it("should name the ticket's worktree folder"):
                expect(Path(self.project.ticket_json("sign-up")["worktree"]).resolve()).to(equal(self.worktree.resolve()))

        # The board finds the chat working in a ticket's worktree, or opens one there for a ticket that has none.
        with context("with a ticket opened in its worktree"):
            with before.each:
                self.project.call("ticket.activate", ticket="sign-up")
                self.opened = Path(self.project.ticket_json("sign-up")["worktree"])

            with after.each:
                subprocess.run(["git", "worktree", "remove", "--force", str(self.opened)], cwd=self.project.root, check=False)

            # git deletes no branch a worktree has checked out, so deleting the branch takes its worktree with it.
            with it("should delete its worktree when closing deletes its branch"):
                self.project.call("ticket.close", ticket="sign-up", leaving=["delete_branch"])
                expect(self.opened.exists()).to(be_false)

            # (S) Person --> Open Ticket Chat
            with context("with chats connected"):
                with before.each:
                    self.chats = LiveChats()

                with after.each:
                    self.chats.close()

                with it("should name the chat working in a folder inside the ticket's worktree as its chat"):
                    self.chats.check_in("elsewhere", "other", self.project.root)
                    self.chats.check_in("ticket-chat", "first words", self.opened / "src")
                    expect(self.project.ticket_json("sign-up")["working_chat"]).to(equal({"id": "ticket-chat"}))

                # A chat is found by its id and the folder it works in, never by its title: a rename of the chat or the
                # ticket would lose it, and a chat of another repository can bear the same title (pml-web's main, 2026-12-02).
                with it("should name no chat that is only titled by the ticket"):
                    self.chats.check_in("titled", "sign-up", self.project.root.parent / "another-repository")
                    expect(self.project.ticket_json("sign-up")["working_chat"]).to(equal(None))

                with it("should name no chat while none works on the ticket"):
                    self.chats.check_in("elsewhere", "other", self.project.root)
                    expect(self.project.ticket_json("sign-up")["working_chat"]).to(equal(None))

                with it("should name the chat in its worktree, not one titled by the ticket"):
                    self.chats.check_in("named", "sign-up", self.project.root)
                    self.chats.check_in("ticket-chat", "first words", self.opened / "src")
                    expect(self.project.ticket_json("sign-up")["working_chat"]).to(equal({"id": "ticket-chat"}))

                with context("that a person assigns another chat to"):
                    with before.each:
                        self.chats.check_in("in-worktree", "first words", self.opened)
                        self.chats.check_in("picked", "story map from design canvas backlog", self.project.root)
                        self.project.call("ticket.assign_chat", ticket="sign-up", chat="picked")

                    with it("should name the assigned chat as its chat"):
                        expect(self.project.ticket_json("sign-up")["working_chat"]).to(equal({"id": "picked"}))

                    with it("should keep the assigned chat in the ticket's session.json"):
                        session = json.loads((self.project.root / ".sessions" / "sign-up" / "session.json").read_text(encoding="utf-8"))
                        expect(session["chat"]).to(equal("picked"))

                    with it("should name no chat while the assigned one is not connected, rather than look for another"):
                        Chat.load("picked")._folder.joinpath("chat.json").unlink()
                        expect(self.project.ticket_json("sign-up")["working_chat"]).to(equal(None))

                    # The desktop app keeps a closed chat's process running, so only its check-ins stopping say it
                    # is gone; the ticket is then free to open in another chat (#137).
                    with it("should name no chat once the assigned one has stopped checking in"):
                        with patch.object(Chat, "clock", staticmethod(lambda: time.time() + CHAT_GONE_SECONDS + 1)):
                            expect(self.project.ticket_json("sign-up")["working_chat"]).to(equal(None))

                    with it("should give the ticket back to the chat in its worktree when the assignment is cleared"):
                        self.project.call("ticket.assign_chat", ticket="sign-up", chat="")
                        expect(self.project.ticket_json("sign-up")["working_chat"]).to(equal({"id": "in-worktree"}))

        with context("with the active ticket on no branch of its own"):
            with before.each:
                Sessions(self.project.root).switch("pet-visits", create=True)
                (self.project.root / "work.txt").write_text("work\n", encoding="utf-8")

            with it("should say the ticket being left has no branch yet"):
                expect(self.project.call("ticket.branch", ticket="pet-visits")["is_checked_out"]).to(be_false)

            # A ticket with no worktree is worked on by the chat that has its session open in the repository's own
            # folder, which the cdd server keeps by the chat's id (open-sessions.json).
            with context("with chats in the repository's own folder"):
                with before.each:
                    self.chats = LiveChats()
                    sessions = Sessions(self.project.root)
                    self.chats.check_in("on-main", "main work", self.project.root)
                    self.chats.check_in("on-pet-visits", "first words", self.project.root)
                    sessions.opened.open(sessions.named("pet-visits"), "on-pet-visits")

                with after.each:
                    self.chats.close()

                with it("should name the chat that has the ticket's session open as its chat"):
                    expect(self.project.ticket_json("pet-visits")["working_chat"]).to(equal({"id": "on-pet-visits"}))

                with it("should name the chat that has no other session open as main's chat"):
                    expect(self.project.ticket_json("main")["working_chat"]).to(equal({"id": "on-main"}))

                with it("should name no chat of another repository that has a session of the same name open"):
                    elsewhere = self.project.root.parent / "another-repository"
                    elsewhere.mkdir(exist_ok=True)
                    self.chats.check_in("elsewhere", "main", elsewhere)
                    expect(self.project.ticket_json("main")["working_chat"]).not_to(equal({"id": "elsewhere"}))

            with it("should name main as the branch its work is on"):
                expect(self.project.call("ticket.work_branch", ticket="pet-visits")).to(equal({"name": "main", "exists": True, "is_checked_out": True}))

            with it("should offer to close it with a handoff and a commit and push of main"):
                expect(self.project.call("ticket.close_choices", ticket="pet-visits")).to(equal({"branch": "main", "own_branch": "", "choices": ["handoff", "commit", "push"], "chosen": [], "unsaved_work": [], "warning": ""}))

            with it("should leave the branch checked out as it was"):
                self.project.call("ticket.close", ticket="pet-visits", leaving=["commit", "merge"])
                branch = subprocess.run(["git", "rev-parse", "--abbrev-ref", "HEAD"], cwd=self.project.root, check=True, capture_output=True, text=True)
                expect(branch.stdout.strip()).to(equal("main"))

        # As after its worktree was deleted: git still has the branch, and the main checkout is on main.
        with context("with the active ticket's own branch in git but checked out nowhere"):
            with before.each:
                subprocess.run(["git", "branch", "pet-visits"], cwd=self.project.root, check=True)
                Sessions(self.project.root).switch("pet-visits", create=True)

            # Nothing checked out is its own, so closing it commits and pushes nothing: the main clone's edits are never
            # committed under its name.
            with it("should offer to close it with a merge and a delete of its branch, naming that branch, and no commit or push of main"):
                expect(self.project.call("ticket.close_choices", ticket="pet-visits")).to(equal({"branch": "", "own_branch": "pet-visits", "choices": ["handoff", "merge", "delete_branch"], "chosen": [], "unsaved_work": [], "warning": ""}))

        with context("with the active ticket on its own branch"):
            with before.each:
                subprocess.run(["git", "checkout", "-q", "-b", "pet-visits"], cwd=self.project.root, check=True)
                subprocess.run(["git", "config", "user.name", "t"], cwd=self.project.root, check=True)
                subprocess.run(["git", "config", "user.email", "t@t"], cwd=self.project.root, check=True)
                Sessions(self.project.root).switch("pet-visits", create=True)
                (self.project.root / "work.txt").write_text("work\n", encoding="utf-8")

            with it("should say the ticket being left is on its branch"):
                expect(self.project.call("ticket.branch", ticket="pet-visits")["is_checked_out"]).to(be_true)

            with it("should offer to close it with a merge into main and a delete of its branch, neither chosen at first"):
                expect(self.project.call("ticket.close_choices", ticket="pet-visits")).to(equal({"branch": "pet-visits", "own_branch": "pet-visits", "choices": ["handoff", "commit", "push", "merge", "delete_branch"], "chosen": [], "unsaved_work": [], "warning": ""}))

            with it("should put the repository's folder on main when it closes, whatever was chosen"):
                self.project.call("ticket.close", ticket="pet-visits", leaving=["commit"])
                branch = subprocess.run(["git", "rev-parse", "--abbrev-ref", "HEAD"], cwd=self.project.root, check=True, capture_output=True, text=True)
                expect(branch.stdout.strip()).to(equal("main"))


        with context("with specs in the repository and one changed on the ticket's branch"):
            with before.each:
                (self.project.root / "src").mkdir()
                (self.project.root / "src" / "theirs_spec.py").write_text("", encoding="utf-8")
                subprocess.run(["git", "add", "src"], cwd=self.project.root, check=True)
                subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "-m", "spec"], cwd=self.project.root, check=True)
                subprocess.run(["git", "checkout", "-q", "-b", "pet-visits"], cwd=self.project.root, check=True)
                (self.project.root / "src" / "mine_spec.py").write_text("", encoding="utf-8")

            with it("should mark only the files the ticket's branch changed as changed"):
                files = self.project.call("fidelity-progress.files", ticket="pet-visits", fidelity="bdd-behavior")["python"]
                expect({entry["path"]: entry["is_changed"] for entry in files}).to(equal({"src/mine_spec.py": True, "src/theirs_spec.py": False}))

        # The main session works in the repository's own folder, on whatever branch that folder has checked out, so what
        # the folder changed is the main session's work, as a ticket's branch changes are the ticket's.
        with context("with specs in the repository, the main session open, and the folder on a branch that changed one"):
            with before.each:
                (self.project.root / "src").mkdir()
                (self.project.root / "src" / "theirs_spec.py").write_text("", encoding="utf-8")
                subprocess.run(["git", "add", "src"], cwd=self.project.root, check=True)
                subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "-m", "spec"], cwd=self.project.root, check=True)
                subprocess.run(["git", "checkout", "-q", "-b", "someone-else"], cwd=self.project.root, check=True)
                Sessions(self.project.root).switch("main")
                (self.project.root / "src" / "mine_spec.py").write_text("", encoding="utf-8")

            with it("should mark the files the folder changed as the main session's changes"):
                files = self.project.call("fidelity-progress.files", ticket="main", fidelity="bdd-behavior")["python"]
                expect({entry["path"]: entry["is_changed"] for entry in files}).to(equal({"src/mine_spec.py": True, "src/theirs_spec.py": False}))

        with context("with the active ticket's branch not checked out, and another branch checked out"):
            with before.each:
                subprocess.run(["git", "branch", "pet-visits"], cwd=self.project.root, check=True)
                subprocess.run(["git", "checkout", "-q", "-b", "someone-else"], cwd=self.project.root, check=True)
                Sessions(self.project.root).switch("pet-visits", create=True)
                (self.project.root / "work.txt").write_text("work\n", encoding="utf-8")

            # Nothing checked out is its own, so nothing is committed or pushed; its branch can still be merged and deleted.
            with it("should offer to close it with a handoff and a merge and delete of its branch, and no commit or push"):
                expect(self.project.call("ticket.close_choices", ticket="pet-visits")).to(equal({"branch": "", "own_branch": "pet-visits", "choices": ["handoff", "merge", "delete_branch"], "chosen": [], "unsaved_work": [], "warning": ""}))


    # The shapes in data.py are the only agreement between the two languages: the language adapter is written from them.
    # A ticket's branch is read from git, so this one makes a repository (kanban_tools_spec.py compares the rest).
    with context("whose JSON is compared with the shapes in data.py"):
        with before.each:
            self.project.ticket("pet-visits", title="Pet visits")
            self.project.backlog_item("returns.md", "Returns and refunds")

        with it("should return exactly the fields a Branch marks as its data"):
            subprocess.run(["git", "init", "-q", "-b", "main"], cwd=self.project.root, check=False)
            branch = self.project.call("ticket.branch", ticket="pet-visits")
            expect(set(branch)).to(equal(set(DataClass(Branch).fields)))
