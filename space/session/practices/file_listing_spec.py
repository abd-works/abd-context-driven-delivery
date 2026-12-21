"""Which of a session's files a page lists (model: space/session/.context/module-context.md, FileListing)."""
from types import SimpleNamespace

from expects import equal, expect
from mamba import before, context, description, it

from space.session.area_files import AreaFiles
from space.session.practices.file_listing import FileListing
from space.session.files.file_manager import FileEntry
from space.session.files.file_manager import Publication
from space.session.session_paths import SessionPaths

STORY_MAP = "stories-story-map"
MODEL = "ddd-bounded-context"
CODE = "clean-engineering-code"
SESSION = "checkout-flow"
CANVAS = ".sessions/_complete/fill-cart/design-canvas/version-1/project/canvas.json"


def selection(fidelities: list[str], formats: list[list[str]] | None = None, *, is_stage_chosen: bool = True, practices: tuple[bool, ...] = (True,), of_practices: list[str] | None = None, offered: dict[str, list[list[str]]] | None = None, chosen_by: dict[str, list[list[str]]] | None = None, formats_shown: list[str] | None = None, declared: dict[str, list[str]] | None = None):
    """A session as the listing reads it: the fidelities its stages cover, the formats each of them enabled,
    whether stages were chosen, whether each practice is selected, the fidelities of the practices selected in every
    stage (those it covers when none are given), the formats a fidelity it does not cover enabled, and the formats one
    fidelity enabled apart from the others, by slug; the formats left on once a chip was pressed off; and the formats a
    fidelity declares a file in, by the file's path, as the practice's outputs say (none for any other file). Each
    format is named by the first of the formats it uses."""
    def chosen(each: list[list[str]]) -> list[SimpleNamespace]:
        return [SimpleNamespace(name=group[0], used=group, enabled=True) for group in each]

    of_fidelity = {**{slug: chosen(each) for slug, each in (offered or {}).items()}, **{slug: chosen(each) for slug, each in (chosen_by or {}).items()}}
    stages = SimpleNamespace(
        is_chosen=is_stage_chosen,
        covered=[SimpleNamespace(slug=slug) for slug in fidelities],
        of_practices=[SimpleNamespace(slug=slug) for slug in (fidelities if of_practices is None else of_practices)],
        formats_of=lambda slug: of_fidelity.get(slug, chosen(formats or []) if slug in fidelities else []),
        formats_declaring=lambda slug, path: list((declared or {}).get(path, [])),
    )
    return SimpleNamespace(stages=stages, formats=SimpleNamespace(shown=formats_shown or []), practices=SimpleNamespace(every=[SimpleNamespace(enabled=on) for on in practices]))


def listing_of(selection, linked: list[str] | None = None, *, is_repository: bool = True, changed: tuple[str, ...] = (), areas: AreaFiles | None = None) -> FileListing:
    """A listing for the session checkout-flow, whose sketch is checkout-flow-sketch.md in a .context folder; changed
    are the files changed since the last commit of its repository, when it has one; areas are the files its areas hold, every file while they hold none."""
    session_filter = SimpleNamespace(area_files=areas or AreaFiles.whole())
    uncommitted = SimpleNamespace(from_top=list(changed)) if is_repository else None
    return FileListing(selection, linked or [], uncommitted, SessionPaths(SimpleNamespace(name=SESSION)), session_filter)


def board(path: str) -> FileEntry:
    """A whiteboard file published to its board's address."""
    return FileEntry(path, True).linked(Publication("https://claude.ai/artifact/board", "claude_artifact"))


with description("a listing of a session's files") as self:
    with context("for the fidelities the selection covers, with no format selected"):
        with before.each:
            self.listing = listing_of(selection([STORY_MAP]), is_repository=True)

        with it("should list every file of a fidelity listed"):
            expect(self.listing.of_fidelity(STORY_MAP, FileEntry(".context/story-map.md", True)).is_listed).to(equal(True))

        with it("should leave out a file of a fidelity not listed"):
            expect(self.listing.of_fidelity(MODEL, FileEntry(".context/context-map.md", True)).is_listed).to(equal(False))

    # A board published from the story map is listed with the diagram, which stands for a whiteboard since 2026-11-20
    # ("whiteboard isn't a separate format, there's only a button for 'diagram'"); requested 2026-11-18: "first of all
    # where is whiteboard link" while only markdown and drawio were chosen.
    with context("with markdown and the diagram selected"):
        with before.each:
            self.listing = listing_of(selection([STORY_MAP], [["markdown"], ["drawio", "claude_artifact"]]), is_repository=True)

        with it("should list a published whiteboard"):
            expect(self.listing.of_fidelity(STORY_MAP, board(".context/story-map.version-2.whiteboard")).is_listed).to(equal(True))

        with it("should leave out a code file"):
            expect(self.listing.of_fidelity(STORY_MAP, FileEntry("src/story_map.py", True)).is_listed).to(equal(False))

    # A diagram is a draw.io file and a Claude Whiteboard board, so the diagram filter shows a board not yet published
    # too; requested 2026-11-20: "whiteboard isn't a separate format, there's only a button for 'diagram'".
    with context("with the diagram group selected"):
        with it("should list the whiteboard beside the draw.io file, and not the markdown"):
            listing = listing_of(selection([STORY_MAP], [["drawio", "claude_artifact"]]), is_repository=True)
            shown = [listing.of_fidelity(STORY_MAP, FileEntry(f".context/story-map.{extension}", True)).is_listed for extension in ("md", "drawio", "claude_artifact")]
            expect(shown).to(equal([False, True, True]))

    # The Files app says why it lists nothing when the formats chosen leave out every file of the fidelities listed;
    # Python says which formats leave each file out, and the page only words it (release-1-2-fixes report, section 7,
    # item 13).
    with context("with markdown selected and a draw.io file of a fidelity listed"):
        with before.each:
            self.listing = listing_of(selection([STORY_MAP], [["markdown"]]), is_repository=True)

        with it("should say the markdown format chosen leaves it out"):
            expect(self.listing.of_fidelity(STORY_MAP, FileEntry(".context/story-map.drawio", True)).hidden_by_formats).to(equal(["markdown"]))

        with it("should say no format leaves out a markdown file it lists"):
            expect(self.listing.of_fidelity(STORY_MAP, FileEntry(".context/story-map.md", True)).hidden_by_formats).to(equal([]))

        with it("should say no format leaves out a file of a fidelity not listed, which no format would show"):
            expect(self.listing.of_fidelity(MODEL, FileEntry(".context/context-map.drawio", True)).hidden_by_formats).to(equal([]))

        with it("should say the markdown format chosen leaves out the draw.io file under the root"):
            held = FileEntry(".context/story-map.drawio", True).belonging_to([STORY_MAP])
            expect(self.listing.of_root(held).hidden_by_formats).to(equal(["markdown"]))

    # A fidelity's files are listed in the formats that fidelity chose, whatever another fidelity of the stage chose:
    # in Discovery, UX IA chooses neither markdown nor a diagram, and its choice hid the story map's files (Ledger-1,
    # card b3baca601096).
    with context("with the story map choosing markdown and the diagram, and another fidelity of the stage only code"):
        with before.each:
            self.listing = listing_of(selection([STORY_MAP, "ux-ia"], chosen_by={STORY_MAP: [["markdown"], ["drawio", "claude_artifact"]], "ux-ia": [["typescript"]]}), is_repository=True)

        with it("should list the story map's markdown and draw.io files"):
            shown = [self.listing.of_fidelity(STORY_MAP, FileEntry(f".context/story-map.{extension}", True)).is_listed for extension in ("md", "drawio")]
            expect(shown).to(equal([True, True]))

        with it("should say only the story map's own formats leave out its code file"):
            expect(self.listing.of_fidelity(STORY_MAP, FileEntry("src/story_map.py", True)).hidden_by_formats).to(equal(["markdown", "drawio"]))

    # A fidelity keeps its only format when that format's chip is pressed off, so its choice alone does not say what shows
    # (card 4a77ae0b0333).
    with context("with the markdown chip pressed off, leaving code on, and a story map that has only markdown chosen"):
        with before.each:
            listing = listing_of(selection([STORY_MAP], [["markdown"]], formats_shown=["code"]), is_repository=True)
            self.entry = listing.of_fidelity(STORY_MAP, FileEntry(".context/story-map.md", True))

        with it("should leave out the story map's markdown"):
            expect(self.entry.is_listed).to(equal(False))

        with it("should say the code format left on leaves it out"):
            expect(self.entry.hidden_by_formats).to(equal(["code"]))

    with context("before anyone chose stages"):
        with it("should list the fidelities the link names that the selection covers"):
            listing = listing_of(selection([STORY_MAP, MODEL], is_stage_chosen=False), [MODEL, "ux-ia"], is_repository=True)
            expect(listing.listed).to(equal([MODEL]))

        # The selection shows the stage the session's ticket stands in until someone chooses, but a link that names a
        # fidelity of another stage, such as the Files app opened on a ticket's code, still lists it.
        with context("with a link naming a fidelity of a stage other than the ticket's"):
            with before.each:
                self.listing = listing_of(
                    selection([STORY_MAP], [["markdown"]], is_stage_chosen=False, of_practices=[STORY_MAP, CODE], offered={CODE: [["python"]]}),
                    [CODE],
                    is_repository=True,
                )

            with it("should list that fidelity while its practice is selected"):
                expect(self.listing.listed).to(equal([CODE]))

            with it("should list its files in the formats selected that it offers"):
                expect(self.listing.of_fidelity(CODE, FileEntry("app/checkout/order.py", True)).is_listed).to(equal(True))

    # A design canvas is the UX mockup's Claude artifact, which the diagram chip stands for, so it is listed, at its
    # link, while the diagram is chosen and left out while it is not, though its canvas.json reads as json by its
    # extension (Show Only Chosen Formats In Every Open UI, walked 2026-12-19; requested 2026-11-16: a design canvas
    # opens where it is published, wherever it lies).
    with context("for a design canvas under the root, published to its link, which the UX mockup declares as its Claude artifact"):
        with before.each:
            self.canvas = FileEntry(CANVAS, True).belonging_to(["ux-mockup"]).linked(Publication("https://claude.ai/artifact/canvas", "design canvas"))

        with it("should leave it out with only code selected"):
            listing = listing_of(selection(["ux-mockup"], [["python"]], declared={CANVAS: ["claude_artifact"]}), is_repository=True)
            expect(listing.of_root(self.canvas).is_listed).to(equal(False))

        with it("should list it with the diagram selected"):
            listing = listing_of(selection(["ux-mockup"], [["drawio", "claude_artifact"]], declared={CANVAS: ["claude_artifact"]}), is_repository=True)
            expect(listing.of_root(self.canvas).is_listed).to(equal(True))

    with context("for a file under the root that no fidelity declares"):
        with it("should leave it out while a practice is selected"):
            expect(listing_of(selection([STORY_MAP]), is_repository=True).of_root(FileEntry("notes/plain.txt", True)).is_listed).to(equal(False))

        with it("should list it while no practice is selected"):
            expect(listing_of(selection([STORY_MAP], practices=(False,)), [], is_repository=True).of_root(FileEntry("notes/plain.txt", True)).is_listed).to(equal(True))

    # The lead, 2026-12-19, on the walk of Show Only Chosen Practices And Patterns: with every practice turned off,
    # Session files lists no file of a practice; the selection still covers every practice's fidelities then, since a
    # filter with nothing chosen filters nothing for the actions and the trees.
    with context("with every practice turned off"):
        with before.each:
            self.listing = listing_of(selection([STORY_MAP], practices=(False,)), [STORY_MAP], is_repository=True)

        with it("should list no fidelity's files"):
            expect(self.listing.listed).to(equal([]))

        with it("should leave out a file of a practice under the root"):
            expect(self.listing.of_root(FileEntry(".context/story-map.md", True).belonging_to([STORY_MAP])).is_listed).to(equal(False))

        with it("should leave out a file a fidelity declares"):
            expect(self.listing.of_fidelity(STORY_MAP, FileEntry(".context/story-map.md", True)).is_listed).to(equal(False))

    # The person (2026-12-05): All files is every file under the session's roots; no practice, fidelity or format filter
    # applies to it.
    with context("for All files, with only markdown of the story map selected"):
        with before.each:
            self.listing = listing_of(selection([STORY_MAP], [["markdown"]]), is_repository=True)

        with it("should list a file no fidelity declares"):
            expect(self.listing.of_any(FileEntry("notes/plain.txt", True)).is_listed).to(equal(True))

        with it("should list a file of a fidelity not selected"):
            expect(self.listing.of_any(FileEntry("orders/order.py", True).belonging_to([CODE])).is_listed).to(equal(True))

        with it("should list a file in a format not selected, hidden by no format"):
            entry = self.listing.of_any(FileEntry(".context/story-map.drawio", True).belonging_to([STORY_MAP]))
            expect((entry.is_listed, entry.hidden_by_formats)).to(equal((True, [])))

        with it("should say a file changed since the last commit is in Changes"):
            listing = listing_of(selection([STORY_MAP]), changed=("orders/order.py",))
            expect(listing.of_any(FileEntry("orders/order.py", True)).is_in_changes).to(equal(True))

    # The person (2026-12-14): once a session has areas, its lists follow them, and only All files goes on listing every
    # file.
    with context("for a session whose areas hold the story map and the tests of one sub-epic"):
        with before.each:
            self.listing = listing_of(selection([STORY_MAP, CODE]), areas=AreaFiles([".context/story-map.md"], ["story_tests/fill-cart"]))

        with it("should list the files the areas hold"):
            held = [FileEntry(".context/story-map.md", True).belonging_to([STORY_MAP]), FileEntry("story_tests/fill-cart/add_book_story.test.py", True).belonging_to([CODE])]
            expect([self.listing.of_root(entry).is_listed for entry in held]).to(equal([True, True]))

        with it("should leave out a file none of them holds, blaming no format"):
            entry = self.listing.of_root(FileEntry("orders/order.py", True).belonging_to([CODE]))
            expect((entry.is_listed, entry.hidden_by_formats)).to(equal((False, [])))

        with it("should leave it out of its fidelity's own files too"):
            expect(self.listing.of_fidelity(CODE, FileEntry("orders/order.py", True)).is_listed).to(equal(False))

        with it("should still list a file its fidelity has yet to write"):
            expect(self.listing.of_fidelity(CODE, FileEntry("orders/refund.py", False)).is_listed).to(equal(True))

        with it("should still list the session's sketch"):
            expect(self.listing.of_root(FileEntry(f".context/{SESSION}-sketch.md", True, True)).is_listed).to(equal(True))

        with it("should list every file in All files"):
            expect(self.listing.of_any(FileEntry("orders/order.py", True)).is_listed).to(equal(True))

    # The sketch action writes one file for every practice, which no fidelity declares, and the person reviews it next;
    # reported 2026-11-18 (Nov 18 demo, "bug 1"): the Files app opened from the chat bar without the sketch just written.
    with context("for the session's sketch under the root, while a practice is selected"):
        with it("should list it"):
            listing = listing_of(selection([STORY_MAP]), is_repository=True)
            expect(listing.of_root(FileEntry(f".context/{SESSION}-sketch.md", True, True)).is_listed).to(equal(True))

        with it("should list it whatever formats are selected"):
            listing = listing_of(selection([STORY_MAP], [["drawio"]]), is_repository=True)
            expect(listing.of_root(FileEntry(f".context/{SESSION}-sketch.md", True, True)).is_listed).to(equal(True))

        with it("should leave out another session's sketch"):
            listing = listing_of(selection([STORY_MAP]), is_repository=True)
            expect(listing.of_root(FileEntry(".context/other-sketch.md", True, True)).is_listed).to(equal(False))

    with context("in a git repository"):
        with it("should say a file is in Changes exactly when it changed since the last commit, whatever the branch changed"):
            listing = listing_of(selection([STORY_MAP]), changed=("a.md",))
            expect([listing.of_root(FileEntry(path, True, True)).is_in_changes for path in ("a.md", "b.md")]).to(equal([True, False]))

    with context("in a folder that is no git repository"):
        with it("should say a file a fidelity holds that is there is in Changes, and a file of none is not"):
            listing = listing_of(selection([STORY_MAP]), is_repository=False)
            held = FileEntry(".context/story-map.md", True).belonging_to([STORY_MAP])
            expect([listing.of_root(held).is_in_changes, listing.of_root(FileEntry("notes/plain.txt", True)).is_in_changes]).to(equal([True, False]))

    # Each ask works out the stage the session's ticket stands in, read from the board: asked for each of 8,000 files, a
    # list took minutes.
    with context("of several files, for the formats the chips left on"):
        with it("should ask the selection for them once"):
            asked = []

            class Asked:
                @property
                def shown(self) -> list[str]:
                    asked.append(1)
                    return ["markdown"]

            chosen = selection([STORY_MAP], [["markdown"], ["drawio"]])
            chosen.formats = Asked()
            listing = listing_of(chosen)
            listed = [listing.of_fidelity(STORY_MAP, FileEntry(path, True)).is_listed for path in (".context/story-map.md", ".context/story-map.drawio", ".context/thin-slice.md")]
            expect((listed, len(asked))).to(equal(([True, False, True], 1)))
