"""A language adapter: typed code for a CDD domain object, deployed by the installer like its other channels."""

import json
from typing import Self
from enum import Enum
from pathlib import Path

from expects import be_false, be_true, contain, equal, expect, have_key, raise_error
from mamba import after, before, context, description, it

from harness.installation.install_diagnostics import Deployed
from harness.installation.repository_toolsets import RepositoryToolsets

_REPO = Path(__file__).resolve().parents[2]
RepositoryToolsets(_REPO).ensure_import_path()

from harness.agent_tools.agent_tools import AgentToolSet, ToolsetReference  # noqa: E402
from harness.installation.data_class import (  # noqa: E402
    DataClass,
    Identity,
    ReferenceWithoutIdentityError,
    data_field,
    data_of,
    edits,
    identity,
    language_adapter,
)
from harness.installation.home_path import HomePath  # noqa: E402
from harness.installation.ide_layout import IdeLayout  # noqa: E402
from harness.installation.install_target import InstallTarget  # noqa: E402
from harness.installation.repository_toolsets import RepositoryToolsets  # noqa: E402
import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
from harness.installation.language_adapter import (  # noqa: E402
    ChildNotAddedByItsTool,
    GeneratedPlaces,
    LanguageAdapters,
    MissingIdentityError,
    NodeClassNotNamedByPlace,
    PublishedSchema,
    ToolsetNameSharedError,
)
from harness.agent_tools import agent_tool, agent_toolset  # noqa: E402
from harness.mcp.mcp_annotations import mcp  # noqa: E402
from harness.agent_tools.agent_tools import tool_subject  # noqa: E402
from harness.agent_tools.tool_call import ToolCall  # noqa: E402
from harness.graph.declared_tools import AddedBy  # noqa: E402
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_KANBAN = (
    "space.kanban.board:Board",
    "space.kanban.ticket:Ticket",
    "space.kanban.ticket:FidelityProgress",
    "space.kanban.backlog_item:BacklogItem",
    "harness.guidance.practice:Practice",
)
_ADAPTERS = "language-adapters/typescript"
# Where a practice's generated files go in the checkout an install writes the practices' web packages into.
_GENERATED = "cdd_guidance/practices/{practice}/web/generated"
_IDENTITY_FLAG = Identity.flag


def _install(install_path, references=_KANBAN, web_packages=None):
    adapters = LanguageAdapters.into(InstallTarget(IdeLayout("Claude"), install_path), RepositoryToolsets(_REPO), web_packages=web_packages)
    for reference in references:
        adapters.record(ToolsetReference.parsed(reference).made())
    adapters.write_all()
    return adapters


# The toolsets a practice node's data names besides its own, which its install is given so their types resolve.
_NODE_PEERS = ("harness.guidance.practice:Fidelity",)


def _install_made_up(toolset_class):
    """Install a made-up toolset class beside the peers its data names, as a repository's install would write it."""
    out = Path(SPEC_FOLDERS.made(prefix="language-adapter-made-up-"))
    adapters = LanguageAdapters.into(InstallTarget(IdeLayout("Claude"), out), RepositoryToolsets(_REPO))
    for reference in _NODE_PEERS:
        adapters.record(ToolsetReference.parsed(reference).made())
    adapters.record(ToolsetReference.of(toolset_class).made())
    return adapters.write_all()


def _generated(web_packages, practice, path):
    """The text of a file the install wrote into practice's web package, under the checkout web_packages."""
    return (web_packages / _GENERATED.format(practice=practice) / path).read_text(encoding="utf-8")


def _between(text, start, end):
    return text[text.index(start) : text.index(end)]


with description("a language adapter"):
    with description("a toolset annotated for a language"):
        with it("should name that language"):
            @language_adapter(language="typescript")
            class Annotated:
                pass

            expect(DataClass(Annotated).languages).to(equal(("typescript",)))

        with context("whose base class is annotated for that language too"):
            with it("should name that language once, as an aggregate that is a module is"):
                @language_adapter(language="typescript")
                class Base:
                    pass

                @language_adapter(language="typescript")
                class Annotated(Base):
                    pass

                expect(DataClass(Annotated).languages).to(equal(("typescript",)))

        with it("should name the field of its data that holds an object's name"):
            @identity("name")
            class Named:
                pass

            expect(DataClass(Named).identity).to(equal(("name",)))

        with it("should name a subclass as its base is named"):
            @identity("name")
            class Named:
                pass

            class Kind(Named):
                pass

            expect(DataClass(Kind).identity).to(equal(("name",)))

        with it("should name the fields an operation changes when its arguments are named differently"):
            @edits("title")
            def rename(new_title):
                return new_title

            expect(DataClass(type(None)).edited_by(rename)).to(equal(("title",)))

        with context("that no annotation names"):
            with it("should name no language"):
                class Unmarked:
                    pass

                expect(DataClass(Unmarked).languages).to(equal(()))

    with description("the data of a domain object"):
        with before.all:
            class Place:
                def __init__(self, folder):
                    self._folder = folder

                @property
                @data_field
                def folder(self) -> Path:
                    return self._folder

            @identity("name")
            class Stage:
                def __init__(self, name, cards):
                    self._name = name
                    self._cards = cards

                @property
                @data_field
                def name(self) -> str:
                    return self._name

                @property
                @data_field
                def cards(self) -> list:
                    return self._cards

            class Card:
                def __init__(self, title, places):
                    self._title = title
                    self._places = places
                    self._stage = Stage("Discovery", [self])

                @property
                @data_field
                def title(self) -> str:
                    return self._title

                @property
                @data_field(key="column", reference=True)
                def stage(self) -> Stage:
                    return self._stage

                @property
                @data_field
                def places(self) -> list[Place]:
                    return self._places

                @property
                def unshown(self) -> str:
                    return "kept in Python"

            class PinnedCard(Card):
                @property
                @data_field
                def is_pinned(self) -> bool:
                    return True

                @property
                def title(self) -> str:
                    return f"Pinned: {self._title}"

            self.card_class, self.pinned_class = Card, PinnedCard
            self.card = PinnedCard("Visits", [Place(Path("notes"))])

        with it("should be the properties annotated as its data, under their names"):
            expect(list(DataClass(self.card_class).fields)).to(equal(["title", "column", "places"]))

        with it("should keep the data a base class annotates, ahead of its own"):
            expect(list(DataClass(self.pinned_class).fields)).to(equal(["title", "column", "places", "is_pinned"]))

        with it("should be written as a plain value, each object it holds written as its own data"):
            expect(data_of(self.card)).to(equal({"title": "Pinned: Visits", "column": {"name": "Discovery"}, "places": [{"folder": "notes"}], "is_pinned": True}))

        with it("should send an object a reference field holds by that object's identity alone, so an object can name the one holding it"):
            expect(data_of(self.card)["column"]).to(equal({"name": "Discovery"}))

        with context("whose reference field holds an object with no identity"):
            with it("should refuse, because nothing could say which object it names"):
                class Unnamed:
                    pass

                class Holder:
                    @property
                    @data_field(reference=True)
                    def held(self) -> Unnamed:
                        return Unnamed()

                expect(lambda: data_of(Holder())).to(raise_error(ReferenceWithoutIdentityError))

        with it("should read a field a subclass overrides from the subclass, though only the base annotates it"):
            expect(data_of(self.card)["title"]).to(equal("Pinned: Visits"))

        with it("should leave out a property it does not annotate"):
            expect(data_of(self.card)).not_to(have_key("unshown"))

        with it("should send an enumeration built on str as its value, though it is a str"):
            class Mark(str, Enum):
                DONE = "done-mark"

            expect(type(data_of(Mark.DONE))).to(equal(str))

    with description("the installation of an annotated toolset"):
        with before.all:
            self.made_all = SPEC_FOLDERS.since()
            self.install_path = Path(SPEC_FOLDERS.made(prefix="language-adapter-"))
            self.adapters = _install(self.install_path)
            self.root = self.install_path / _ADAPTERS
            self.ticket = (self.root / "space/kanban/ticket.ts").read_text(encoding="utf-8")
            self.board = (self.root / "space/kanban/board.ts").read_text(encoding="utf-8")
            self.backlog_item = (self.root / "space/kanban/backlog-item.ts").read_text(encoding="utf-8")
            self.progress = (self.root / "space/kanban/fidelity-progress.ts").read_text(encoding="utf-8")
            self.practice = (self.root / "harness/guidance/practice.ts").read_text(encoding="utf-8")

        with after.all:
            made = getattr(self, "made_all", None)
            if made is not None:
                made.remove()

        with it("should mirror the folders the toolset's source sits in, with every generated class of an object in one file"):
            written = sorted(path.relative_to(self.root).as_posix() for path in self.root.rglob("*.ts*"))
            expect(written).to(equal([
                "cdd-browser-api.ts",
                "cdd-connection.ts",
                "cdd-page-api.ts",
                "cdd-repeatable-routes.ts",
                "cdd-shared.ts",
                "cdd-views.tsx",
                "harness/guidance/practice-views.tsx",
                "harness/guidance/practice.ts",
                "space/kanban/backlog-item-views.tsx",
                "space/kanban/backlog-item.ts",
                "space/kanban/board-views.tsx",
                "space/kanban/board.ts",
                "space/kanban/fidelity-progress-views.tsx",
                "space/kanban/fidelity-progress.ts",
                "space/kanban/ticket-views.tsx",
                "space/kanban/ticket.ts",
            ]))

        with it("should declare ES modules, so Node loads the files wherever the install sits"):
            manifest = json.loads((self.root / "package.json").read_text(encoding="utf-8"))
            expect(manifest).to(equal({"private": True, "type": "module"}))

        with it("should say it is generated"):
            expect(self.ticket.splitlines()[0]).to(contain("Generated by cdd"))

        with it("should keep every file it writes in the install record, so clean removes them"):
            adapters = LanguageAdapters.into(InstallTarget(IdeLayout("Claude"), self.install_path), RepositoryToolsets(_REPO))
            adapters.record(ToolsetReference.parsed("space.kanban.ticket:Ticket").made())
            adapters.write_all()
            tracked = [Path(path) for path in adapters.install_record.installed_files]
            expect(sorted(path.name for path in tracked)).to(equal(["cdd-browser-api.ts", "cdd-connection.ts", "cdd-page-api.ts", "cdd-repeatable-routes.ts", "cdd-shared.ts", "cdd-views.tsx", "package.json", "ticket-views.tsx", "ticket.ts"]))

        with context("written whole over a folder that holds files it does not write, such as a copy left beside one"):
            with before.all:
                self.whole_path = Path(SPEC_FOLDERS.made(prefix="language-adapter-"))
                _install(self.whole_path)
                whole_root = self.whole_path / _ADAPTERS
                self.copy = whole_root / "space/kanban/ticket (1).ts"
                self.copy.write_text("// a stale copy", encoding="utf-8")
                adapters = LanguageAdapters.into(InstallTarget(IdeLayout("Claude"), self.whole_path), RepositoryToolsets(_REPO))
                for reference in _KANBAN:
                    adapters.record(ToolsetReference.parsed(reference).made())
                adapters.write_all(whole=True)

            with it("should remove each file it did not write, so the folder holds only the adapters"):
                expect(self.copy.exists()).to(be_false)

            with it("should keep every file it wrote"):
                expect((self.whole_path / _ADAPTERS / "space/kanban/ticket.ts").is_file()).to(be_true)

        with context("written in part over a folder that holds files it does not write"):
            with it("should leave them, since another install's toolsets may have written them"):
                # Written over the whole install this context made, which holds the board's file it does not write.
                _install(self.install_path, ("space.kanban.ticket:Ticket",))
                expect((self.root / "space/kanban/board.ts").is_file()).to(be_true)

        with context("whose tools run on the one toolset a project holds, which no call loads by name"):
            with before.all:
                install_path = Path(SPEC_FOLDERS.made(prefix="language-adapter-"))
                _install(install_path, ("harness.graph.graph:Graph",))
                self.graph = (install_path / _ADAPTERS / "harness/graph/graph.ts").read_text(encoding="utf-8")

            with it("should type data that holds a type another of its modules defines, as the graph's filtered nodes type their rules"):
                expect(self.graph).to(contain("rules: RuleOnNodeData[]"))

            with it("should call each operation on the client the page holds, not on the class"):
                expect(self.graph).to(contain("  inventory(): Promise<InventoryData | null> {"))

            with it("should type the edits graph.batch is sent as the edits each object's client builds"):
                expect(self.graph).to(contain("  batch(edits: { tool: string; arguments: Record<string, unknown> }[]): Promise<BatchAnsweredData | null> {"))

            with context("with data a page draws before the server answers, as the tree draws a node being added"):
                with it("should write a blank of that data, so the page sets only what it knows"):
                    expect(self.graph).to(contain("export function blankExplorerEntryData(): ExplorerEntryData {\n  return {\n"))

                with it("should write each field empty: a string, a list, a record, a number, a flag, or null where it may be null"):
                    blank = self.graph[self.graph.index("export function blankExplorerEntryData") :]
                    expect(blank).to(contain("    label: '',\n    children: [],\n"))
                    expect(blank).to(contain("    rule_texts: {},\n"))
                    expect(blank).to(contain("    unread_files_naming_it: null,\n    files_changed_since_check: 0,\n"))
                    expect(blank).to(contain("    is_unread: false,\n"))

                with it("should write a nested shape whole, every field of it empty too"):
                    blank = self.graph[self.graph.index("export function blankExplorerEntryData") :]
                    expect(blank).to(contain("    node: { node_id: '', name: '', type: '', source: null, type_label: '', removal_question: '', practice: '', path: '', file_named_by_tools: '' },\n"))

                with it("should write no blank of data no page draws before it is answered"):
                    expect(self.graph).not_to(contain("function blankNodeData"))

        with context("that has no annotation"):
            with it("should write nothing"):
                install_path = Path(SPEC_FOLDERS.made(prefix="language-adapter-"))
                _install(install_path, ("tools.echo.echo:Echo",))
                expect((install_path / _ADAPTERS).exists()).to(be_false)

        with context("whose tools load one object by name, with no identity on its annotation"):
            with it("should refuse, because a browser object could not say which object its routes act on"):
                ticket_class = type(ToolsetReference.parsed("space.kanban.ticket:Ticket").made())
                named = getattr(ticket_class, _IDENTITY_FLAG)
                delattr(ticket_class, _IDENTITY_FLAG)
                try:
                    expect(lambda: _install(Path(SPEC_FOLDERS.made(prefix="language-adapter-")))).to(raise_error(MissingIdentityError))
                finally:
                    setattr(ticket_class, _IDENTITY_FLAG, named)

        with context("beside another toolset of the same class name in another module"):
            with it("should refuse, naming both with their modules, since one client would otherwise replace the other unwritten"):
                from cdd_guidance.practices.stories.model.story_map import Scenario

                @agent_toolset
                class Stage(Scenario):
                    pass

                first = Stage

                @agent_toolset
                class Stage(Scenario):  # noqa: F811
                    pass

                first.__module__ = "session.stage"
                Stage.__module__ = "space.kanban.stage"
                out = Path(SPEC_FOLDERS.made(prefix="language-adapter-same-name-"))
                adapters = LanguageAdapters.into(InstallTarget(IdeLayout("Claude"), out), RepositoryToolsets(_REPO))
                adapters.record(ToolsetReference.of(first).made())
                adapters.record(ToolsetReference.of(Stage).made())
                expect(adapters.write_all).to(raise_error(ToolsetNameSharedError, contain("Stage", "session.stage", "space.kanban.stage")))

        with description("its connection"):
            with before.all:
                self.connection =(self.root / "cdd-connection.ts").read_text(encoding="utf-8")

            with it("should be one class that carries every call"):
                expect(self.connection).to(contain("export class CddConnection {"))

            with it("should import only Node's own modules, so the install needs no package"):
                imports = [line for line in self.connection.splitlines() if line.startswith("import ") and "from './" not in line]
                expect(all("from 'node:" in line for line in imports)).to(be_true)

            with it("should start cdd from the checkout it was installed from"):
                expect(self.connection).to(contain(f"const SOURCE_ROOT = {HomePath(_REPO).typescript}"))

            with it("should raise the text of an answer the server marks as an error, a refusal as the call's answer"):
                expect(self.connection).to(contain("if (result.isError || text === undefined) throw toolFailure(tool, text ?? 'no result')"))

            with it("should answer the text itself for an operation that answers a string"):
                expect(self.connection).to(contain("return text as Result"))

            with it("should give up on a call after ten minutes"):
                expect(self.connection).to(contain("const LONGEST_TOOL_MILLISECONDS = 600_000"))

            with it("should ask for the progress of every tool call under that call's own id"):
                expect(self.connection).to(contain("_meta: { progressToken: id }"))

            with it("should keep the newest step each running call reported"):
                expect(self.connection).to(contain("progress(): CddProgress[] {"))

        with description("its shared code"):
            with it("should import only types, so a browser loads nothing of Node"):
                shared = (self.root / "cdd-shared.ts").read_text(encoding="utf-8")
                imports = [line for line in shared.splitlines() if line.startswith("import ")]
                expect(all(line.startswith("import type ") for line in imports)).to(be_true)

            with it("should answer the steps of the running calls at one shared route"):
                shared = (self.root / "cdd-shared.ts").read_text(encoding="utf-8")
                expect(shared).to(contain("{ path: '/cdd/progress', run: async cdd => cdd.progress() }"))

        with description("its data"):
            with it("should state the data the Python class annotates"):
                expect(self.ticket).to(contain("export type TicketData = {"))
                expect(self.ticket).to(contain("  is_done: boolean\n"))

            with it("should keep a field that may be absent optional"):
                expect(self.board).to(contain("  wip_limit?: number\n"))

            with it("should keep a field that may be null nullable"):
                expect(self.ticket).to(contain("  next: { ticket: { name: string }; fidelity: { slug: string } } | null\n"))

            with it("should name a referenced object by its identity, and an identity field that is an object by that object's own identity"):
                expect(self.progress).to(contain("  ticket: { name: string }\n"))

            with it("should read an identity field that is an object by the field that names it"):
                expect(self.progress).to(contain("ticket: string = state?.ticket?.name ?? '', fidelity: string = state?.fidelity?.slug ?? ''"))

            with it("should state a nested shape in the file that uses it"):
                expect(self.ticket).to(contain("export type ReportData = {"))

            with it("should type a field holding objects as their data, named after their class"):
                expect(self.ticket).to(contain("  source: SourceLineData[]\n"))

            with it("should type a field holding another annotated object as that object's data, imported from its file"):
                expect(self.board).to(contain("  in_progress?: TicketData[]\n"))

            with context("with a field that takes one of a few named words"):
                with it("should allow only those words"):
                    install_path = Path(SPEC_FOLDERS.made(prefix="language-adapter-"))
                    _install(install_path, ("harness.chat.chat:Chat",))
                    chat = (install_path / _ADAPTERS / "harness/chat/chat.ts").read_text(encoding="utf-8")
                    expect(chat).to(contain("  state: 'waiting' | 'taken' | 'shown' | 'done' | 'failed'\n"))

            with context("with a field that holds a member of an enumeration"):
                with it("should allow only the enumeration's values"):
                    install_path = Path(SPEC_FOLDERS.made(prefix="language-adapter-"))
                    _install(install_path, ("harness.apps.app:App",))
                    app = (install_path / _ADAPTERS / "harness/apps/app.ts").read_text(encoding="utf-8")
                    expect(app).to(contain("  status: 'not installed' | 'not running' | 'running'\n"))

            with context("of a toolset with no data of its own, whose operation answers an object that has data"):
                with it("should state the answered object's data"):
                    install_path = Path(SPEC_FOLDERS.made(prefix="language-adapter-"))
                    _install(install_path, ("space.repo.repo:Repo",))
                    repo = (install_path / _ADAPTERS / "space/repo/repo.ts").read_text(encoding="utf-8")
                    expect(repo).to(contain("export type CommitData = {"))

            with context("with a field holding records whose dataclass fields are their data"):
                with before.all:
                    install_path = Path(SPEC_FOLDERS.made(prefix="language-adapter-"))
                    _install(install_path, ("space.repo.repo:Repo",))
                    self.repo_adapter = (install_path / _ADAPTERS / "space/repo/repo.ts").read_text(encoding="utf-8")

                with it("should type each record by its fields"):
                    expect(self.repo_adapter).to(contain("export type ClearedFolderData = {\n  folder: string\n  reason: string\n}"))

                with it("should type a list of records as a list of that record's data"):
                    expect(self.repo_adapter).to(contain("export type ClearedWorktreesData = {\n  removed: ClearedFolderData[]\n  kept: ClearedFolderData[]\n"))

        with description("its shared base"):
            with before.all:
                self.base = _between(self.ticket, "export class Ticket {", "export class TicketClientGenerated")

            with it("should read each field in camelCase"):
                expect(self.base).to(contain("get isDone(): boolean {\n    return this.#read().is_done\n  }"))

            with it("should serialize back to exactly what Python sent"):
                expect(self.base).to(contain("toJSON(): TicketData {\n    return this.#read()\n  }"))

            with it("should let its subtypes take on new state"):
                expect(self.base).to(contain("protected changed(state: TicketData): this {"))

            with it("should tell whatever is drawing it when it takes on new state"):
                expect(self.base).to(contain("for (const listener of this.#listeners) listener()"))

            with it("should say whether it holds the state Python sent, so a view of an object it was handed by name alone can read it first"):
                expect(self.base).to(contain("get isRead(): boolean {\n    return this.#state !== null\n  }"))

            with it("should make no call, so nothing reaches a tool through the base itself"):
                expect("call<" in self.base or "post<" in self.base).to(be_false)

        with description("its server adapter"):
            with it("should extend the shared base"):
                expect(self.ticket).to(contain("export class TicketAdapter extends Ticket {"))

            with it("should call only its own object's tools, so no connector knows every tool"):
                expect("board.show" in self.ticket).to(be_false)

            with context("for an object loaded by its identity"):
                with it("should hold the identity, so a caller never passes it again"):
                    expect(self.ticket).to(contain("constructor(protected readonly cdd: CddConnection, ticket: string, state: TicketData | null = null) {"))

                with it("should send the identity under its Python name"):
                    expect(self.ticket).to(contain("'ticket.move_next', { ticket: this.#ticket }"))

                with it("should build the adapter for the object a request names"):
                    expect(self.ticket).to(contain("static fromRequest(cdd: CddConnection, request: CddRequest): TicketAdapter {"))

            with context("for an object with no identity"):
                with it("should need only the connection"):
                    expect(self.board).to(contain("constructor(protected readonly cdd: CddConnection, state: BoardData | null = null) {"))

            with context("for an operation with its own arguments"):
                with it("should type each argument from the published schema"):
                    expect(self.practice).to(contain("async enable(isEnabled: boolean): Promise<this> {"))

                with it("should mark an argument with a Python default as optional"):
                    expect(self.ticket).to(contain("async close(leaving?: string[] | null): Promise<this> {"))

                with it("should send camelCase arguments under their Python names"):
                    expect(self.practice).to(contain("is_enabled: isEnabled"))

            with context("for a result"):
                with it("should take on the object's own state its tool returns"):
                    expect(self.ticket).to(contain("return this.changed(await this.cdd.call<TicketData>('ticket.move_next'"))

                with it("should import another object it returns"):
                    expect(self.ticket).to(contain("import type { BacklogItemData } from './backlog-item'"))

                with it("should leave a choice of objects as their data"):
                    expect(self.ticket).to(contain("movePrevious(): Promise<TicketData | BacklogItemData>"))

                with it("should type a shape Python declares"):
                    expect(self.progress).to(contain("report(): Promise<ReportData>"))

                with it("should type a list of strings"):
                    expect(self.board).to(contain("Promise<string[]>"))

            with context("for a class operation, which no loaded object runs"):
                with it("should be a static operation that takes the connection and returns the new object's data"):
                    expect(self.ticket).to(contain("static create(cdd: CddConnection, title: string, scope?: string, parent?: string, path?: string): Promise<TicketData>"))

        with description("its browser client"):
            with it("should extend the shared base"):
                expect(self.ticket).to(contain("export class TicketClientGenerated extends Ticket {"))

            with it("should take its identity from the field the annotation names"):
                expect(self.ticket).to(contain("ticket: string = state?.name ?? ''"))

            with it("should type a reference field as the identity of the object it names"):
                expect(self.ticket).to(contain("  column: { name: string }"))

            with it("should type a reference field that names several objects as a list of their identities"):
                expect(self.board).to(contain("  open_tickets: { name: string }[]\n"))

            with it("should show a reference field in its view by the field that names the object it refers to"):
                views = (self.root / "space/kanban/ticket-views.tsx").read_text(encoding="utf-8")
                expect(views).to(contain('<ReadOnlyField label="Column" value={ticket.column.name} />'))

            with it("should post to its object's route, with the name safe in the path"):
                expect(self.ticket).to(contain("this.api.post<TicketData>(`/ticket/${encodeURIComponent(this.#ticket)}/move-next`, {})"))

            with it("should send arguments under their Python names"):
                expect(self.practice).to(contain("{ is_enabled: isEnabled }"))

            # Review of card c4f072ef9c9d: an answer of another shape, such as a bare 'ok', failed later in the page as
            # 'undefined is not iterable', far from the call.
            with it("should check that a call answering an object's data was answered an object, naming its route"):
                expect(self.ticket).to(contain("await dataAnswered(this.api.post<TicketData>(`/ticket/${encodeURIComponent(this.#ticket)}/move-next`, {}), `/ticket/${encodeURIComponent(this.#ticket)}/move-next`, 'object')"))

            with it("should share the check every generated client makes from the shared file"):
                shared = (self.root / "cdd-shared.ts").read_text(encoding="utf-8")
                expect(shared).to(contain("throw new CddAnswerNotData(route, answered, expected)"))

            with it("should keep its state when the page has already shown a failure"):
                expect(self.ticket).to(contain("return answeredState ? this.changed(answeredState) : null"))

            with it("should build each operation as the edit graph.batch is sent, naming its object and its arguments under their Python names"):
                expect(self.ticket).to(contain("return { tool: 'ticket.move_to', arguments: { ticket: this.#ticket, stage, done } }"))

            with it("should hand the page the edits of the object it holds"):
                expect(self.ticket).to(contain("  get edits(): TicketEdits {\n    return new TicketEdits(this.#ticket)\n  }"))

            with context("for page code that knows only an object's name"):
                with it("should act on that object before it has read it"):
                    expect(self.ticket).to(contain("static named(api: CddApi, ticket: string): TicketClientGenerated {"))

            with context("for a class operation"):
                with it("should post with the API it is given and return the new object's data"):
                    expect(self.backlog_item).to(contain("static create(api: CddApi, title: string, text?: string): Promise<BacklogItemData | null> {"))

        with description("its routes"):
            with it("should give each tool one path under its object and identity"):
                expect(self.ticket).to(contain("path: '/ticket/:ticket/move-next'"))

            with it("should name each tool's path by its operation, so a page tells its calls apart by the operation, never by a path written by hand"):
                expect(self.ticket).to(contain("export const ticketPaths = {"))
                expect(self.ticket).to(contain("  moveNext: '/ticket/:ticket/move-next',"))

            with it("should run the tool through the server adapter for the object the path names"):
                expect(self.ticket).to(contain("TicketAdapter.fromRequest(cdd, request).moveNext()"))

            with it("should read the operation's arguments from the request, checked against the published schema"):
                expect(self.practice).to(contain('readArguments<{ is_enabled: boolean }>(request, {"is_enabled": {"type": "boolean"}}, ["is_enabled"])'))

            with context("for an object no tool loads by name"):
                with it("should leave the name out of the path"):
                    expect(self.board).to(contain("path: '/board/show', run: (cdd, request) => new BoardAdapter(cdd).show()"))

    with description("the places of the generated files"):
        with context("of an install of another project, which writes no practice's web package"):
            with before.all:
                self.places = GeneratedPlaces(Path("install"), {})

            with it("should write no practice's file"):
                expect(self.places.place("practices/bdd/model/spec.ts")).to(equal(None))

            with it("should still name the import of one practice's file by another's, as neither is written"):
                imported = self.places.imported("practices/bdd/model/spec.ts", "practices/stories/model/epic.ts")
                expect(imported).to(equal("../../stories/model/epic"))

            with it("should refuse a file it writes that imports a practice's file, which it writes nowhere"):
                expect(lambda: self.places.imported("space/kanban/ticket.ts", "practices/stories/model/epic.ts")).to(raise_error(ValueError))

    with description("the window sync toggle every page draws"):
        with before.all:
            self.made_windows = SPEC_FOLDERS.since()
            install_path = Path(SPEC_FOLDERS.made(prefix="language-adapter-windows-"))
            _install(install_path, ("harness.windows.windows:Windows",))
            self.windows_folder = install_path / _ADAPTERS / "harness/windows"

        with after.all:
            self.made_windows.remove()

        with it("should write the toggle's style beside it, once for every page, which the toggle imports"):
            style = (self.windows_folder / "window-sync-bar.css").read_text(encoding="utf-8")
            toggle = (self.windows_folder / "window-sync-bar.tsx").read_text(encoding="utf-8")
            expect([style.startswith("/* Generated by cdd"), ".window-sync-bar.is-parent" in style, "import './window-sync-bar.css';" in toggle]).to(equal([True, True, True]))

    with description("the generated views of an annotated toolset"):
        with before.all:
            self.made_all = SPEC_FOLDERS.since()
            install_path = Path(SPEC_FOLDERS.made(prefix="language-adapter-views-"))
            _install(install_path, ("harness.installation._examples.note:Note", "space.session.files.file_manager:FileManager"))
            root = install_path / _ADAPTERS
            self.note = (root / "harness/installation/_examples/note.ts").read_text(encoding="utf-8")
            self.views = (root / "harness/installation/_examples/note-views.tsx").read_text(encoding="utf-8")
            self.shared_views = (root / "cdd-views.tsx").read_text(encoding="utf-8")
            self.file_views = (root / "cdd-files.tsx").read_text(encoding="utf-8")

        with after.all:
            made = getattr(self, "made_all", None)
            if made is not None:
                made.remove()

        with it("should take React from the application, the only package it imports"):
            imports = [line for line in self.shared_views.splitlines() if line.startswith("import ") and " from '" in line and "from './" not in line]
            expect(all(line.endswith("from 'react'") for line in imports)).to(be_true)

        with it("should say which JSX it uses, since the install has no settings of its own"):
            expect(self.views).to(contain("/** @jsxRuntime automatic @jsxImportSource react */"))

        with it("should draw the object again whenever its client takes on new state"):
            expect(self.views).to(contain("export function useNote<Client extends Note>(client: Client): Client {"))

        with context("for a field an operation's argument of the same name changes"):
            with it("should make it an input that saves through that operation"):
                expect(self.views).to(contain('<EditableField label="Text" kind="text" value={note.text} onSave={value => note.updateText(value as string)} />'))

        with context("for a field an operation annotates with @edits"):
            with it("should make it an input that saves through that operation"):
                expect(self.views).to(contain("onSave={value => note.rename(value as string)}"))

        with context("for a field no operation changes"):
            with it("should show it read-only"):
                expect(self.views).to(contain('<ReadOnlyField label="Is pinned" value={note.isPinned} />'))

        with context("for an operation with no arguments of its own"):
            with it("should draw a button"):
                expect(self.views).to(contain('<OperationForm label="Pin" inputs={[]} onRun={() => note.pin()} />'))

        with context("for an operation that answers with something other than the object"):
            with it("should show its answer"):
                expect(self.views).to(contain("showsResult onRun={async () => { const answer = await note.wordCount(); await note.show(); return answer }}"))

        with context("for an object its show operation reads"):
            with it("should read a client it was handed unread, before drawing it"):
                expect(self.views).to(contain("  const readFailure = useReadFirst(note, () => note.show())\n"))

            with it("should say a read that failed, with the reason the server gave, instead of reading it for ever"):
                expect(self.views).to(contain("  if (readFailure) return <ReadFailedView what=\"note\" reason={readFailure} />\n  if (!note.isRead) return <p className=\"cdd-view-reading\">Reading the note…</p>"))

            with it("should take the read and the view of its failure from the shared views"):
                expect(self.views).to(contain("import { EditableField, OperationForm, ReadFailedView, ReadOnlyField, useReadFirst } from '../../../cdd-views'"))

            with it("should edit a field an operation answering something else changes, and read the object again once it is saved"):
                expect(self.views).to(contain('<EditableField label="Folder" kind="text" value={note.folder} onSave={async value => { await note.fileUnder(value as string); return note.show() }} />'))

            with it("should not draw its show operation again as a button"):
                expect(self.views).not_to(contain('label="Show"'))

            with it("should take on the state its show operation answers, typed as the object's own data"):
                expect(self.note).to(contain("  async show(): Promise<this | null> {\n    const answeredState = await dataAnswered(this.api.post<NoteData>("))

        # Card b4ff53a63098: a page closed while it held a call open on the session's comments still took on what that
        # call answered, and read the file shown again, on a page nobody had open any more.
        with context("for an operation that holds its call open until there is news, annotated @waits_for_news"):
            with before.all:
                from harness.installation._examples.note import Note
                from harness.mcp.mcp_annotations import waits_for_news

                @agent_toolset
                class WaitedNote(Note):
                    @waits_for_news
                    @mcp
                    @agent_tool
                    def show_after(self, version: int) -> Self:
                        """Show the note once it changes past version."""
                        return self

                written = _install_made_up(WaitedNote)
                self.waited = next(path for path in written if path.name == "waited-note.ts").read_text(encoding="utf-8")
                self.routes = next(path for path in written if path.name == "cdd-repeatable-routes.ts").read_text(encoding="utf-8")

            with it("should take the signal that lets go of the call"):
                expect(self.waited).to(contain("  async showAfter(version: number, signal?: AbortSignal): Promise<this | null> {\n"))

            with it("should send the signal with the call, so the page's api closes the call once it is let go of"):
                expect(self.waited).to(contain("/show-after`, { version }, signal)"))

            with it("should keep the state it had when the answer comes after the call was let go of"):
                expect(self.waited).to(contain("    return answeredState && !signal?.aborted ? this.changed(answeredState) : null\n"))

            with it("should take no signal for an operation that answers at once"):
                expect(self.waited).to(contain("  async show(): Promise<this | null> {\n"))

            # Card cde6a821b69f: a page holds each such call on one socket of its own, since three tabs' held calls took
            # all six connections a browser keeps to the page's server, and every other call waited behind them.
            with it("should list its route among the routes a page holds on its socket"):
                expect(self.routes.split("HELD_ROUTES")[1]).to(contain("  '/waited-note/:note/show-after',\n"))

            with it("should leave out of them the route of an operation that answers at once"):
                expect(self.routes.split("HELD_ROUTES")[1]).not_to(contain("/show'"))

        with context("for an operation that edits a field"):
            with it("should not draw it again as a form"):
                expect(self.views).to(contain("operations?: Partial<Record<'pin' | 'wordCount',"))

        with context("for a field the page draws itself"):
            with it("should draw the page's own field in its place"):
                expect(self.views).to(contain("{fields.title ? fields.title(note) :"))

        with context("for a class operation that answers with a new object"):
            with it("should draw a form that creates it"):
                expect(self.views).to(contain("export function NoteNewViewGenerated({ api, onCreated }: NoteNewViewProps): ReactNode {"))

        with context("for a field Python annotates as a source file"):
            with it("should type it as the path it holds"):
                expect(self.note).to(contain("  source: string\n"))

            with it("should open it in the shared source view at the line the same data holds"):
                expect(self.views).to(contain('<SourceField api={note.api} label="Source" path={note.source} line={note.line} />'))

        with it("should show the newest step of each running call while a page waits"):
            expect(self.shared_views).to(contain("export function ProgressViewGenerated("))

        with description("the shared file views"):
            with it("should read files through the file manager's generated client"):
                expect(self.file_views).to(contain("from './space/session/files/file-manager'"))

            with it("should take Monaco from the application"):
                expect(self.file_views).to(contain("from '@monaco-editor/react'"))

    with description("the installation of a toolset whose objects are named, with an operation that names none"):
        with before.all:
            self.made_all = SPEC_FOLDERS.since()
            out = Path(SPEC_FOLDERS.made(prefix="language-adapter-session-"))
            _install(out, ["space.session.session:Session"])
            self.session = (out / _ADAPTERS / "space/session/session.ts").read_text(encoding="utf-8")

        with after.all:
            made = getattr(self, "made_all", None)
            if made is not None:
                made.remove()

        with it("should route the operation to the class, since it acts on no one object"):
            expect(self.session).to(contain("run: (cdd, request) => SessionAdapter.recordDecisionsSession(cdd) }"))

    with description("the installation of a toolset whose object is named by a word a module reserves"):
        with before.all:
            self.made_all = SPEC_FOLDERS.since()
            out = Path(SPEC_FOLDERS.made(prefix="language-adapter-package-"))
            _install(out, ["cdd_guidance.practices.clean_engineering.model.package:Package"], web_packages=out)
            self.views = _generated(out, "clean_engineering", "model/package-views.tsx")

        with after.all:
            made = getattr(self, "made_all", None)
            if made is not None:
                made.remove()

        with it("should name the object its view draws apart from the word, so the view compiles"):
            expect(self.views).to(contain("const packageValue = usePackage(client)"))

    with description("the installation of a toolset with an operation that answers its own object and takes an argument called state"):
        with before.all:
            self.made_all = SPEC_FOLDERS.since()
            out = Path(SPEC_FOLDERS.made(prefix="language-adapter-control-"))
            _install(out, ["cdd_guidance.practices.ux.model.nodes:Control", "harness.graph.graph:Graph", "harness.guidance.practice:Fidelity"], web_packages=out)
            self.control = _generated(out, "ux", "model/control.ts")

        with after.all:
            made = getattr(self, "made_all", None)
            if made is not None:
                made.remove()

        with it("should keep the state its browser call answers apart from the argument, so the client compiles"):
            expect(self.control).to(contain("const answeredState = await dataAnswered(this.api.post<ControlData>(`/control/${encodeURIComponent(this.#file)}/${encodeURIComponent(this.#readPath)}/new-interaction`, { name, when, thens, state })"))

    with description("the installation of a practice's node toolsets"):
        # Writing a practice's node toolsets takes over a unit example's budget, so they are written once for the file.
        with before.all:
            self.made_all = SPEC_FOLDERS.since()
            out = Path(SPEC_FOLDERS.made(prefix="language-adapter-node-kinds-"))
            self.install_root = out / _ADAPTERS
            self.web = out / "checkout"
            self.web.mkdir()
            _install(out, [
                "cdd_guidance.practices.stories.model.story_map:StoryMap",
                "cdd_guidance.practices.stories.model.story_map:Epic",
                "cdd_guidance.practices.stories.model.story_map:Story",
                "cdd_guidance.practices.stories.model.story_map:Scenario",
                "cdd_guidance.practices.stories.model.story_map:Step",
                "cdd_guidance.practices.stories.model.story_map:Increment",
                "cdd_guidance.practices.ux.model.nodes:Region",
                "cdd_guidance.practices.ddd.model.nodes:ContextMapping",
                "harness.graph.graph:Graph",
                "space.session.session:Session",
                "harness.guidance.practice:Fidelity",
            ], web_packages=self.web)
            self.session = (self.web / "space/session/web/generated/session-views.tsx").read_text(encoding="utf-8")
            self.drawn_edits = (self.install_root / "harness/graph/drawn-edits.ts").read_text(encoding="utf-8")
            self.context_mapping = _generated(self.web, "ddd", "model/context-mapping-views.tsx")
            ddd_kinds = self.web / _GENERATED.format(practice="ddd") / "ddd-node-kinds.tsx"
            self.ddd = ddd_kinds.read_text(encoding="utf-8") if ddd_kinds.is_file() else ""
            self.epic = _generated(self.web, "stories", "model/epic-views.tsx")
            self.epic_classes = _generated(self.web, "stories", "model/epic.ts")
            self.story_map = _generated(self.web, "stories", "model/story-map-views.tsx")
            self.story = _generated(self.web, "stories", "model/story-views.tsx")
            self.scenario = _generated(self.web, "stories", "model/scenario-views.tsx")
            self.step = _generated(self.web, "stories", "model/step-views.tsx")
            self.increment = _generated(self.web, "stories", "model/increment-views.tsx")
            self.region = _generated(self.web, "ux", "model/region-views.tsx")
            self.stories = _generated(self.web, "stories", "stories-node-kinds.tsx")
            self.stories_routes = _generated(self.web, "stories", "stories-node-routes.ts")
            self.graph_folder = out / _ADAPTERS / "harness/graph"
            self.stories_view = _generated(self.web, "stories", "stories-node-view.tsx")
            self.ux_view = _generated(self.web, "ux", "ux-node-view.tsx")
            self.ux_parts = _generated(self.web, "ux", "ux-node-view-parts.tsx")

        with after.all:
            made = getattr(self, "made_all", None)
            if made is not None:
                made.remove()

        with description("where a practice's files are written"):
            with it("should write each practice's generated files into the generated folder of the practice's web package, mirroring the folders below the practice"):
                written = sorted(path.relative_to(self.web).as_posix() for path in (self.web / _GENERATED.format(practice="stories")).rglob("*.ts*"))
                expect(written).to(contain(
                    "cdd_guidance/practices/stories/web/generated/model/story.ts",
                    "cdd_guidance/practices/stories/web/generated/model/story-views.tsx",
                    "cdd_guidance/practices/stories/web/generated/stories-node-kinds.tsx",
                    "cdd_guidance/practices/stories/web/generated/stories-node-view.tsx",
                ))

            with it("should write no practice's file into the install, which keeps the files every practice shares"):
                expect([(self.install_root / "practices").exists(), (self.install_root / "harness/graph/node-view.tsx").is_file()]).to(equal([False, True]))

            # The person, 2026-12-20: "put them where they should go in the domain folders according to where i said
            # they should go in the architecture pattern ... DOMAIN ORIENTED PACKAGING IS A MUST".
            with it("should write each domain class's generated files into its own package's web/generated folder"):
                written = sorted(path.relative_to(self.web).as_posix() for path in self.web.rglob("web/generated/*.ts*") if "cdd_guidance" not in path.as_posix())
                expect(written).to(contain(
                    "harness/graph/web/generated/graph.ts",
                    "space/session/web/generated/session.ts",
                    "space/session/web/generated/session-views.tsx",
                    "harness/guidance/web/generated/fidelity.ts",
                ))

            with it("should write no domain class's file into the install"):
                expect([(self.install_root / "space/session/session.ts").exists(), (self.install_root / "harness/graph/graph.ts").exists()]).to(equal([False, False]))

            with it("should have the shared base import a domain class's generated file from its package's web/generated folder"):
                expect(self.drawn_edits).to(contain("/harness/graph/web/generated/graph'"))

            with it("should import nothing of space into the base every practice shares, which takes what an app's objects answer as type parameters"):
                naming_space = sorted(
                    f"{path.name}: {line.strip()}"
                    for path in self.graph_folder.glob("*.ts*")
                    for line in path.read_text(encoding="utf-8").splitlines()
                    if line.startswith("import") and "space/" in line
                )
                expect(naming_space).to(equal([]))

            with it("should reach the install's shared files from a practice's classes through the install's alias, and a domain class's from its package"):
                expect([
                    "import type { CddConnection } from '@cdd/cdd-connection'" in self.epic_classes,
                    "from '@cdd/cdd-shared'" in self.epic_classes,
                    "harness/guidance/web/generated/fidelity'" in self.epic_classes,
                ]).to(equal([True, True, True]))

            with it("should list a practice's kinds from beside its base view, and the kind type through the install's alias"):
                expect([
                    "import type { NodeKind } from '@cdd/cdd-node-kinds'" in self.stories,
                    "import { epicKind } from './model/epic-views'" in self.stories,
                ]).to(equal([True, True]))

            # Card cb64efdd777e: a server serves a practice's nodes from the practice's web package, never by importing
            # each node class's generated routes itself.
            with it("should list the routes of every node class of a practice in one file beside its kinds"):
                expect([
                    "import { epicRoutes } from './model/epic'" in self.stories_routes,
                    "import { incrementRoutes } from './model/increment'" in self.stories_routes,
                    "export const STORIES_NODE_ROUTES: CddRoute[] = [...epicRoutes, ...incrementRoutes, ...scenarioRoutes, ...stepRoutes, ...storyRoutes, ...storyMapRoutes]" in self.stories_routes,
                ]).to(equal([True, True, True]))

            with context("written whole over a practice's generated folder that holds a file it no longer writes"):
                with before.all:
                    out = Path(SPEC_FOLDERS.made(prefix="language-adapter-stale-practice-"))
                    references = ("cdd_guidance.practices.stories.model.story_map:Epic", "harness.guidance.practice:Fidelity")
                    _install(out, references, web_packages=out)
                    self.stale = out / _GENERATED.format(practice="stories") / "model/retired-node.ts"
                    self.stale.write_text("// a node class since removed", encoding="utf-8")
                    adapters = LanguageAdapters.into(InstallTarget(IdeLayout("Claude"), out), RepositoryToolsets(_REPO), web_packages=out)
                    for reference in references:
                        adapters.record(ToolsetReference.parsed(reference).made())
                    adapters.write_all(whole=True)
                    self.kept = out / _GENERATED.format(practice="stories") / "model/epic.ts"

                with it("should remove it, so the folder holds only what this install wrote"):
                    expect([self.stale.exists(), self.kept.is_file()]).to(equal([False, True]))

        with description("each node class's kind"):
            with it("should name the tools it is published under"):
                expect(self.epic).to(contain("export const epicKind: NodeKind = {\n  tools: 'epic',\n"))

            with it("should name every type of graph node its tools take, as an epic takes a sub-epic"):
                expect(self.epic).to(contain("  nodeTypes: ['Epic', 'SubEpic'],\n"))

            with it("should build each child it adds as the edit graph.batch is sent, by what a person calls the child"):
                expect(self.epic).to(contain("{ type: 'Epic', label: 'Sub-epic', newName: 'New SubEpic', edit: (place, name, before) => new EpicEdits(place.file, place.read_path).newEpic(name, before) }"))

            with it("should name the type of node each child is, so a page picks the child's add by its type"):
                offered = next(line for line in self.epic.splitlines() if line.startswith("  childKinds: "))
                expect([offered.count("type: 'Epic'"), offered.count("type: 'Story'")]).to(equal([1, 1]))

            with it("should give each child the name its class declares it takes when none is typed, as an epic's sub-epic"):
                expect(self.epic).to(contain("label: 'Sub-epic', newName: 'New SubEpic',"))

            with it("should give each child its class declares no name for New and its type, as a story's scenario"):
                expect(self.story).to(contain("label: 'Scenario', newName: 'New Scenario',"))

            with it("should give a child a tool written by hand adds the name its class declares, as a scenario's step"):
                offered = next(line for line in self.scenario.splitlines() if line.startswith("  childKinds: "))
                expect(offered.count("newName: 'New step'")).to(equal(offered.count("label: ")))

            with it("should send the sibling a child goes before when its add takes one, each optional argument between sent as undefined, as an epic's story"):
                expect(self.epic).to(contain("{ type: 'Story', label: 'Story', newName: 'New Story', edit: (place, name, before) => new EpicEdits(place.file, place.read_path).newStory(name, undefined, undefined, before) }"))

            with it("should offer each child its name alone adds, as a story's scenario"):
                expect(self.story).to(contain("{ type: 'Scenario', label: 'Scenario', newName: 'New Scenario', edit: (place, name, before) => new StoryEdits(place.file, place.read_path).newScenario(name, before) }"))

            with it("should offer no child whose add needs more than its name, as a story's background needs its givens"):
                offered = next(line for line in self.story.splitlines() if line.startswith("  childKinds: "))
                expect(offered).not_to(contain("label: 'Background'"))

            with it("should offer each child a tool written by hand adds, with what the tool is given besides the name typed, as a scenario's Then through new_step"):
                expect(self.scenario).to(contain("{ type: 'Then', label: 'Then', newName: 'New step', edit: (place, name) => new ScenarioEdits(place.file, place.read_path).newStep('then', name) }"))

            with it("should offer every step type a scenario adds, Given, When and Then, in that order"):
                offered = next(line for line in self.scenario.splitlines() if line.startswith("  childKinds: "))
                expect([label for label in ("Given", "When", "Then") if f"label: '{label}'" in offered]).to(equal(["Given", "When", "Then"]))
                expect(offered.index("label: 'Given'") < offered.index("label: 'When'") < offered.index("label: 'Then'")).to(be_true)

            # Card cb64efdd777e item 4: an And or But step had no child kind, so a page chose its add by hand.
            with it("should offer an And and a But a scenario adds after its Given, When and Then, through new_step"):
                expect(self.scenario).to(contain("{ type: 'And', label: 'And', newName: 'New step', edit: (place, name) => new ScenarioEdits(place.file, place.read_path).newStep('and', name) }"))
                expect(self.scenario).to(contain("{ type: 'But', label: 'But', newName: 'New step', edit: (place, name) => new ScenarioEdits(place.file, place.read_path).newStep('but', name) }"))

            with it("should leave the operation a child is added through out of the node's own view, which the tree offers beside it"):
                expect(self.scenario).to(contain("operations={offeredBeside('moveBefore', 'moveUnder', 'newStep', 'remove', 'rename')}"))

            with it("should name a node its tools find by its file alone by that file, as a story map's"):
                expect(self.story_map).to(contain("{ type: 'Epic', label: 'Epic', newName: 'New Epic', edit: (place, name, before) => new StoryMapEdits(place.file).newEpic(name, before) }"))

            with it("should name the types it moves under"):
                expect(self.epic).to(contain("  movableUnder: ['Epic', 'SubEpic'],\n"))

            with it("should send the parent it moves under as its move_under takes it, a place for an epic"):
                expect(self.epic).to(contain("  moveUnder: (place, parent) => new EpicEdits(place.file, place.read_path).moveUnder(parent),\n"))

            with it("should send the parent it moves under as its move_under takes it, a path for a region"):
                expect(self.region).to(contain("  moveUnder: (place, parent) => new RegionEdits(place.file, place.read_path).moveUnder(parent.read_path),\n"))

            with it("should name the fields its edit_field writes"):
                expect(self.epic).to(contain("  editableFields: ['estimate'],\n"))

            with it("should name each list of its data that holds the nodes under it, with the types of node each holds, as an epic's sub-epics and stories"):
                expect(self.epic).to(contain("  childLists: { epics: ['Epic', 'SubEpic'], stories: ['Story'] },\n"))

            with it("should name a step's chained steps as a list of steps, by the types a step is held as"):
                expect(self.step).to(contain("  childLists: { ands: ['Given', 'When', 'Then'] },\n"))

            with it("should name each list that names nodes held elsewhere apart, as an increment's stories"):
                expect(self.increment).to(contain("  childLists: {},\n  referenceLists: ['stories'],\n"))

            with it("should draw the node with its view, leaving out each operation the tree offers beside it"):
                expect(self.epic).to(contain("operations={offeredBeside('moveBefore', 'moveUnder', 'newEpic', 'newStory', 'remove', 'rename')}"))

            # From the fourth judge of card 5257b958bc64: the adapter knew an add's place by the argument's name, "before",
            # so a tool's own argument of that name was left out of its form, and a place the base names otherwise asked for.
            with context("with a tool of its own that takes an argument called before, which the base does not mark as a place"):
                # The made-up install writes every file of the install to disk, so it is made once for the examples here.
                with before.all:
                    from cdd_guidance.practices.stories.model.story_map import Epic

                    @agent_toolset
                    class NotedEpic(Epic):
                        @mcp
                        @agent_tool
                        def note_before(self, text: str, before: str = "") -> "Epic":
                            """Note text before the line at before."""
                            return self

                    self.noted_views = next(path for path in _install_made_up(NotedEpic) if path.name == "noted-epic-views.tsx").read_text(encoding="utf-8")

                with it("should ask for it in the tool's form, since only the base's mark says an argument is a place"):
                    expect(self.noted_views).to(contain("{ name: 'before', label: 'Before', kind: 'text', isRequired: false }"))

            # From the review of card 4b1c03dc98d6: a child whose tool needed an argument nothing gave was left out of the
            # + without a word, so the person never saw the child and nobody knew why.
            with context("with a child a tool written by hand adds, given no argument the tool cannot go without"):
                with it("should stop the install, naming the kind, the child and the argument"):
                    from cdd_guidance.practices.stories.model.story_map import Scenario

                    @agent_toolset
                    class StepTypeUntold(Scenario):
                        child_added_by = {"Then": AddedBy("new_step", "text")}

                    expect(lambda: _install_made_up(StepTypeUntold)).to(raise_error(ChildNotAddedByItsTool, contain("StepTypeUntold", "Then", "step_type")))

            with context("with a child added through a tool the class does not have"):
                with it("should stop the install, naming the kind, the child and the tool"):
                    from cdd_guidance.practices.stories.model.story_map import Scenario

                    @agent_toolset
                    class StepToolMisnamed(Scenario):
                        child_added_by = {"Then": AddedBy("new_steps", "text", step_type="then")}

                    expect(lambda: _install_made_up(StepToolMisnamed)).to(raise_error(ChildNotAddedByItsTool, contain("StepToolMisnamed", "Then", "new_steps")))

            # From the review of card 59b066c258c3: a name typed as an argument the tool does not take, or an argument
            # given that it does not take, sent the child short with no refusal, and an optional argument nothing gave
            # ended the check, so a required one after it was never looked at.
            with context("with a child whose name typed is given as an argument its tool does not take"):
                with it("should stop the install, naming the kind, the child and the argument"):
                    from cdd_guidance.practices.stories.model.story_map import Scenario

                    @agent_toolset
                    class StepTypedAsWords(Scenario):
                        child_added_by = {"Then": AddedBy("new_step", "words", step_type="then", text="then")}

                    expect(lambda: _install_made_up(StepTypedAsWords)).to(raise_error(ChildNotAddedByItsTool, contain("StepTypedAsWords", "Then", "words")))

            with context("with a child given an argument its tool does not take"):
                with it("should stop the install, naming the kind, the child and the argument"):
                    from cdd_guidance.practices.stories.model.story_map import Scenario

                    @agent_toolset
                    class StepGivenKeyword(Scenario):
                        child_added_by = {"Then": AddedBy("new_step", "text", step_type="then", keyword="and")}

                    expect(lambda: _install_made_up(StepGivenKeyword)).to(raise_error(ChildNotAddedByItsTool, contain("StepGivenKeyword", "Then", "keyword")))

            with context("with a child whose tool takes an argument it cannot go without after one nothing gives that it can"):
                with it("should stop the install, naming the kind, the child and the argument it cannot go without"):
                    from cdd_guidance.practices.stories.model.story_map import Scenario, StoryMap

                    @agent_toolset
                    class NoteAfterTone(Scenario):
                        child_added_by = {"Note": AddedBy("new_note", "text")}

                        @mcp
                        @agent_tool
                        def new_note(self, text: str, tone: str = "", *, mood: str) -> StoryMap:
                            """Add a note saying text, in tone and mood."""
                            raise NotImplementedError

                    expect(lambda: _install_made_up(NoteAfterTone)).to(raise_error(ChildNotAddedByItsTool, contain("NoteAfterTone", "Note", "mood")))

        with description("a view of a node whose add of a child answers the node itself"):
            with it("should save no field through that add, whose name argument names the child it adds"):
                expect(self.story_map).not_to(contain("storyMap.newEpic(value as string)"))

        with description("a view of a node holding a list of nodes"):
            with it("should draw the list by the nodes' names"):
                expect(self.epic).to(contain('<ReadOnlyField label="Epics" value={epic.epics.map((each) => each.name)} />'))

            with it("should draw a list of nodes sent by their identity by the field that names each in its file, which the data holds"):
                expect(self.story_map).to(contain('value={storyMap.scope.map((each) => each.read_path)}'))

        with description("the base node view"):
            with it("should be written in the install with the sending it sends through, the graph's client in the graph's own package"):
                names = {path.name for path in self.graph_folder.iterdir()}
                expect([{"drawn-edits.ts", "node-edits-views.tsx", "node-view.tsx"} <= names, (self.web / "harness/graph/web/generated/graph.ts").is_file()]).to(equal([True, True]))

            with it("should be written with the tree of nodes every app reads and the following of the graph's changes every view reads again by"):
                expect(sorted(path.name for path in self.graph_folder.iterdir())).to(contain("explorer-trees.ts", "node-tree.ts", "graph-changes-followed.ts"))

            with it("should be written with the reading of the tree, the edits it missed and the panes that show it, each beside the tree"):
                expect(sorted(path.name for path in self.graph_folder.iterdir())).to(contain("tree-reading.ts", "missed-edits.ts", "tree-panes.ts"))

            with it("should be written with the nodes each pane shows open, beside the tree"):
                expect(sorted(path.name for path in self.graph_folder.iterdir())).to(contain("open-nodes.ts"))

            with it("should be written with the reordering of a node among its siblings by dragging it, beside the tree"):
                expect(sorted(path.name for path in self.graph_folder.iterdir())).to(contain("sibling-drag.ts"))

            with it("should be written with the reading of the root a page shows whole, beside the tree"):
                expect(sorted(path.name for path in self.graph_folder.iterdir())).to(contain("root-reading.ts"))

            with it("should be written with the edits a page makes on the root it shows whole, each refused one kept for its Retry, beside the tree"):
                expect(sorted(path.name for path in self.graph_folder.iterdir())).to(contain("root-edits.ts"))

            with it("should be written with the root a page shows whole, its edits drawn at once, which a practice sub-types once, beside the tree"):
                expect(sorted(path.name for path in self.graph_folder.iterdir())).to(contain("root-shown-whole.ts"))

            with it("should be written with the nodes of the root a page shows whole, each edit drawn as the kinds hold each node, beside the tree"):
                expect(sorted(path.name for path in self.graph_folder.iterdir())).to(contain("root-nodes.ts"))

            with it("should be what each practice's generated base view builds on"):
                expect(self.stories_view).to(contain("export function StoriesNodeViewGenerated(props: PracticeNodeViewProps): ReactNode {\n  return <NodeView {...props} parts={{ ...storiesNodeViewParts, ...props.parts }} practice=\"stories\" />\n}"))

            with it("should take the parts a practice keeps by hand from its web package, beside the generated folder, and copy none"):
                expect([
                    "import { storiesNodeViewParts } from '../stories-node-view-parts'" in self.stories_view,
                    (self.web / _GENERATED.format(practice="stories") / "stories-node-view-parts.tsx").exists(),
                ]).to(equal([True, False]))

            with it("should give a practice that keeps no parts of its own none, written beside its base view, so its nodes are drawn as every node is"):
                expect([
                    "export const uxNodeViewParts: NodeViewParts = {}" in self.ux_parts,
                    "import { uxNodeViewParts } from './ux-node-view-parts'" in self.ux_view,
                ]).to(equal([True, True]))

            with it("should be reached by a practice's base view through the install's alias, wherever the install sits"):
                expect([
                    "import { NodeView, type PracticeNodeViewProps } from '@cdd/harness/graph/node-view'" in self.stories_view,
                    "import type { NodeViewParts } from '@cdd/harness/graph/node-view'" in self.ux_parts,
                ]).to(equal([True, True]))

            with it("should be what a node's view builds on, through its practice's base view, which reads the node first"):
                expect(self.epic).to(contain("    <StoriesNodeViewGenerated node={epic} kind=\"epic\" read={() => epic.show()} editOptions={editOptions}>\n      {(edited) => (\n"))

            with it("should send each field edit a node's view makes, caught as what the person entered, so it says Saving and Saved with no hand code"):
                expect(self.epic).to(contain("onSave={value => edited.sent({ field: 'descriptionText', value }, () => epic.editDescription(value as string))}"))

            with it("should send each operation a node's view runs, caught with the values the person entered"):
                expect(self.epic).to(contain("onRun={values => edited.sent({ operation: 'newStory', values }, () => epic.newStory(values.name as string, values.actor as string, values.kind as string))}"))

            with it("should ask nothing of the sibling an add goes before in its form, which only a page that knows where the child goes gives"):
                expect(self.epic).to(contain("<OperationForm label=\"New story\" inputs={[{ name: 'name', label: 'Name', kind: 'text', isRequired: true }, { name: 'actor', label: 'Actor', kind: 'text', isRequired: false }, { name: 'kind', label: 'Kind', kind: 'text', isRequired: false }]}"))

            with it("should leave the read, Saving and Saved to the base, so a node's view says them in no line of its own"):
                expect([self.epic.count("useReadFirst"), self.epic.count("saying")]).to(equal([0, 0]))

            with it("should let a page set what its answers say beside Saved"):
                expect(self.epic).to(contain("  editOptions?: EditOptions\n}"))

        with description("each practice's kinds"):
            with it("should list the kind of each node class of the practice"):
                expect(self.stories).to(contain("export const STORIES_NODE_KINDS: NodeKind[] = [epicKind, incrementKind, scenarioKind, stepKind, storyKind, storyMapKind]"))

        with context("the two kinds of generated view"):
            with context("with an object the knowledge graph holds no node of, as a session"):
                with it("should read the object itself before drawing it, saying a read that failed"):
                    expect(self.session).to(contain("  const readFailure = useReadFirst(session, () => session.show())\n  if (readFailure) return <ReadFailedView what=\"session\" reason={readFailure} />\n"))

                with it("should import nothing of the base node view, a practice's base view, the node kinds or the edit options"):
                    imported = "\n".join(line for line in self.session.splitlines() if line.startswith("import "))
                    expect([name for name in ("node-view", "cdd-node-kinds", "node-edits-views", "EditOptions", "NodeKind", "offeredBeside") if name in imported]).to(equal([]))

            with context("with a practice node, as a story"):
                with it("should be built on its practice's base view, which reads the node"):
                    expect(self.story).to(contain("    <StoriesNodeViewGenerated node={story} kind=\"story\" read={() => story.show()} editOptions={editOptions}>\n"))

                with it("should import its practice's base view, the node kinds and the edit options, and no read of its own"):
                    imported = [line for line in self.story.splitlines() if line.startswith("import ")]
                    expect([
                        "import { StoriesNodeViewGenerated } from '../stories-node-view'" in imported,
                        "import { offeredBeside, type NodeKind } from '@cdd/cdd-node-kinds'" in imported,
                        "import type { EditOptions } from '@cdd/harness/graph/node-edits-views'" in imported,
                        "useReadFirst" in self.story or "ReadFailedView" in self.story,
                    ]).to(equal([True, True, True, False]))

                with it("should import its edits class, which builds each child it adds as graph.batch is sent"):
                    expect(self.story).to(contain("import { StoryClientGenerated, StoryEdits, type Story, type StoryData } from './story'\n"))

            with context("with a practice node that moves under another, as a region"):
                with it("should import its edits class, which builds its move as graph.batch is sent"):
                    expect(self.region).to(contain("import { RegionClientGenerated, RegionEdits, type Region, type RegionData } from './region'\n"))

            with context("with a practice node its tools never rename, remove or move, as a context mapping"):
                with it("should be built on its practice's base view too"):
                    expect(self.context_mapping).to(contain("    <DddNodeViewGenerated node={contextMapping} kind=\"context-mapping\" read={() => contextMapping.show()} editOptions={editOptions}>\n"))

                with it("should be listed among its practice's kinds, with nothing offered beside it"):
                    expect([self.ddd.splitlines()[-1:], "operations={" in self.context_mapping]).to(equal([["export const DDD_NODE_KINDS: NodeKind[] = [contextMappingKind]"], False]))

                with it("should import no edits class, since its kind builds no edit"):
                    expect(self.context_mapping).to(contain("import { ContextMappingClientGenerated, type ContextMapping, type ContextMappingData } from './context-mapping'\n"))

            # From the review of card 4c0db17feca3: nothing showed the install stops for such a class rather than write it
            # as a plain object's view.
            with context("with a practice node class its tools name by something other than its file and its path"):
                with it("should stop the install, naming the class and what its tools name a node by"):
                    from cdd_guidance.practices.ddd.model.nodes import ContextMapping

                    @identity("name")
                    @agent_toolset
                    class NamedByItsName(ContextMapping):
                        @classmethod
                        @tool_subject
                        def load(cls, name: str, *, call: ToolCall) -> "NamedByItsName":
                            raise NotImplementedError

                    expect(lambda: _install_made_up(NamedByItsName)).to(raise_error(NodeClassNotNamedByPlace, contain("NamedByItsName", "by name")))

    with description("a published schema"):
        with it("should keep only what checking a sent value needs"):
            expect(PublishedSchema({"type": "string", "title": "Stage", "default": ""}).argument_check).to(equal({"type": "string"}))

        with it("should become a TypeScript array"):
            expect(PublishedSchema({"type": "array", "items": {"type": "string"}}).typescript_type).to(equal("string[]"))

        with context("naming its fields"):
            with it("should become a TypeScript object of those fields, as a reference to a class named by several is sent"):
                schema = {"type": "object", "properties": {"file": {"type": "string"}, "identity": {"type": "string"}}, "required": ["file", "identity"]}
                expect(PublishedSchema(schema).typescript_type).to(equal("{ file: string; identity: string }"))

        with context("with a union"):
            with it("should keep every option"):
                expect(PublishedSchema({"anyOf": [{"type": "integer"}, {"type": "null"}]}).typescript_type).to(equal("number | null"))

    with description("the installer"):
        with it("should deploy this channel beside the others"):
            expect("language-adapter" in Deployed.CHANNELS).to(be_true)


with description("the TypeScript files of the kanban toolsets being written"):
    # Writing every kanban toolset's files takes over a unit example's budget, so they are written once for the file.
    with before.all:
        self.made_all = SPEC_FOLDERS.since()
        import harness.installation.language_adapter as language_adapter

        made: list[tuple[int, type]] = []
        original = language_adapter._DataShape

        class CountedShape(original):
            def __init__(self, shape, owner) -> None:
                made.append((id(owner), shape))
                super().__init__(shape, owner)

        language_adapter._DataShape = CountedShape
        try:
            self.install = Path(SPEC_FOLDERS.made(prefix="adapter-shapes-"))
            _install(self.install)
        finally:
            language_adapter._DataShape = original
        self.shapes_made = made

    with after.all:
        made = getattr(self, "made_all", None)
        if made is not None:
            made.remove()

    with it("should make each class's data shape once for each file it is written into"):
        expect(len(self.shapes_made)).to(equal(len(set(self.shapes_made))))

    # Card 13c17fe549d7: a page sends a call a cdd server restart left unanswered once more only when its call can be
    # made again with the same outcome, which only the Python operation's @idempotent says.
    with context("with the routes a page sends again"):
        with it("should list the route of a ticket's violations, which is marked @idempotent"):
            written = (self.install / _ADAPTERS / "cdd-repeatable-routes.ts").read_text(encoding="utf-8")
            expect(written).to(contain("  '/ticket/:ticket/violations-of',\n"))

        with it("should leave out the route of a ticket's move to the next stage, which changes it"):
            written = (self.install / _ADAPTERS / "cdd-repeatable-routes.ts").read_text(encoding="utf-8")
            expect(written).not_to(contain("'/ticket/:ticket/move-next'"))

