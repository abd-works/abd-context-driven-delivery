"""Read Files In Source View: the shared scenarios the Python tiers replay.

Scenarios: story_tests/interact-with-generated-content-using-guidance-panel/work-in-a-session/list-session-files/list_session_files_story.test.md.
Realizations: .context/review-work-in-board-files-scenario-realization.md, written for the board's files
panel when these scenarios lived there; the session operations they name are the ones the Files app calls.
Map: .context/story-map.md, (E) Review Generated Work In File Viewer. Moved here from
space/kanban/review-files-in-viewer.story.shared.py on 2026-11-14, when the Files app became the one place files are viewed.

Steps reach the session only through the namespace a tier hands them (`world.Ticket`, `world.Chat`), so the domain spec
and the cdd tools spec replay the same steps. A file is named from the project, as the Files app names it.

Covered by the guidance page's own specs (`space/guidance_panel/app/shared/files/*.spec.ts`), not here, because only the page shows them: the source
view drawing Python, a comment marker beside a line, opening a comment from its marker, a toast, the practice toggles,
and the page showing a file again once its comment is processed. The Thens below check what the session answers for
each: the file's text and language, the comments and their state, and the chat's queue.
"""

from __future__ import annotations

from pathlib import Path

from expects import be_a, contain, equal, expect

from space.kanban.session_board_examples import (
    CHECKOUT_FLOW_IN_SRC_CHECKOUT,
    EDITED_LINE_14,
    ORDER_FILE,
    ORDER_TEXT,
    PLACE_LINES,
    README_FILE,
    README_TEXT,
    seed_checkout_flow,
)
from space.kanban.story_test import SharedStories, refusal_of
from space.session import Sessions
from space.session.files.file_manager import FileChangedSinceReadError, VersionControlPathRefused
from space.session.spec_support.spec_folders import SPEC_FOLDERS

shared_stories = SharedStories("Read Files In Source View")

CHECKOUT_FLOW = CHECKOUT_FLOW_IN_SRC_CHECKOUT
# Interaction: the words a person changes a comment to.
README = "README.md"
README_TEXT = "# Checkout\n\n## Place an order\nPick the books.\n\n## Pay\n\n```\n# not a heading\n```\nCard or invoice.\n"


# The example's notes/session.json: a session record kept in the project, outside its .sessions folder.
STRAY_SESSION_FILE = "notes/session.json"
CHANGED_ON_DISK_TEXT = ORDER_TEXT + "# changed on disk by someone else" + chr(10)


@shared_stories.scenario("View File In Source View", "Show a code file in the viewer with its lines numbered")
def _(s):
    @s.given("checkout-flow's session holds order.py")
    def _(world):
        seed_checkout_flow(world)

    @s.when("the Person views order.py")
    def _(world):
        world.opened = world.data_of(world.Ticket.load(CHECKOUT_FLOW.name).session.read_file(path=ORDER_FILE))

    @s.then("the viewer shows order.py as Python, with line 12 reading def place(self, cart: Cart) -> Order:")
    def _(world):
        expect((world.opened["language"], world.opened["text"].splitlines()[11])).to(equal(("python", PLACE_LINES[0])))


@shared_stories.scenario("Render File As A Page", "Render a markdown file as the page it describes")
def _(s):
    @s.given("checkout-flow's session holds README.md, which starts # Checkout")
    def _(world):
        seed_checkout_flow(world)
        world.project.seed_file(README_FILE, README_TEXT)

    @s.when("the Person views README.md")
    def _(world):
        world.opened = world.data_of(world.Ticket.load(CHECKOUT_FLOW.name).session.read_file(path=README_FILE))

    @s.then("the viewer shows Checkout rendered as a heading, not as # Checkout")
    def _(world):
        expect((world.opened["language"], world.opened["text"])).to(equal(("markdown", README_TEXT)))


@shared_stories.scenario("Render File As A Page", "Serve a page's files only from the project its session works in")
def _(s):
    @s.given("a request to the Files server names *C:/Windows* as its project, a folder no session works in")
    def _(world):
        # The example's C:/Windows: a folder of its own, holding no sessions and no clone.
        world.unworked = Path(SPEC_FOLDERS.made(prefix="unworked-"))

    @s.when("it asks where an HTML page's files are served from")
    def _(world):
        world.refused = refusal_of(lambda: setattr(world, "served", Sessions.of_project(world.unworked).open_session.page_files_folder()))

    @s.then("it is refused, and no file of *C:/Windows* is served")
    def _(world):
        expect((type(world.refused).__name__, getattr(world, "served", None))).to(equal(("NoSessionWorksInError", None)))


@shared_stories.scenario("Render File As A Page", "Serve no page files for a session kept outside the project's .sessions folder")
def _(s):
    @s.given("a request to the Files server names as its session *notes/session.json*, a session.json kept in the project but outside its .sessions folder")
    def _(world):
        seed_checkout_flow(world)
        world.project.seed_file(STRAY_SESSION_FILE, '{"name": "notes"}')

    @s.when("it asks where an HTML page's files are served from")
    def _(world):
        world.refused = refusal_of(lambda: setattr(world, "served", Sessions.of_project(world.project.root).with_file(STRAY_SESSION_FILE).page_files_folder()))

    @s.then("it is refused, saying no session *notes/session.json* is found")
    def _(world):
        expect((type(world.refused).__name__, getattr(world.refused, "session", None))).to(equal(("SessionNotFoundError", STRAY_SESSION_FILE)))

    @s.and_("no file of the project is served")
    def _(world):
        expect(getattr(world, "served", None)).to(equal(None))


@shared_stories.scenario("Save Edited File", "Save the edited text to the file on disk")
def _(s):
    @s.given("the Files app shows *order.py* of checkout-flow, read with its version")
    def _(world):
        seed_checkout_flow(world)
        world.read = world.data_of(world.Ticket.load(CHECKOUT_FLOW.name).session.read_file(path=ORDER_FILE))

    @s.and_('the Person has edited line 14 to read raise EmptyCartError(cart.id, "a cart needs one item to be placed")')
    def _(world):
        world.edited = ORDER_TEXT.replace(PLACE_LINES[2], EDITED_LINE_14)

    @s.when("the Person saves the file with the version it was read with")
    def _(world):
        world.saved = world.data_of(world.Ticket.load(CHECKOUT_FLOW.name).session.write_file(path=ORDER_FILE, text=world.edited, version=world.read["version"]))

    @s.then("order.py on disk reads that line 14")
    def _(world):
        expect((world.project.root / ORDER_FILE).read_text(encoding="utf-8").splitlines()[13]).to(equal(EDITED_LINE_14))

    @s.and_("the viewer is read-only again, showing the saved text")
    def _(world):
        expect(world.saved["text"]).to(equal(world.edited))


# Interaction: what someone else writes into order.py on disk while the viewer shows it.
@shared_stories.scenario("Save Edited File", "Refuse to save over a file changed on disk since it was read")
def _(s):
    @s.given("the viewer shows order.py of checkout-flow, read with its version")
    def _(world):
        seed_checkout_flow(world)
        world.read = world.data_of(world.Ticket.load(CHECKOUT_FLOW.name).session.read_file(path=ORDER_FILE))

    @s.and_("someone else has since changed order.py on disk")
    def _(world):
        (world.project.root / ORDER_FILE).write_text(CHANGED_ON_DISK_TEXT, encoding="utf-8")

    @s.when("the Person saves the file with the version it was read with")
    def _(world):
        session = world.Ticket.load(CHECKOUT_FLOW.name).session
        world.refusal = refusal_of(lambda: session.write_file(path=ORDER_FILE, text=ORDER_TEXT, version=world.read["version"]))

    @s.then("the save is refused, saying order.py changed on disk since it was read")
    def _(world):
        expect(world.refusal).to(be_a(FileChangedSinceReadError))
        expect(str(world.refusal)).to(contain(ORDER_FILE, "changed on disk since it was read"))

    @s.and_("order.py on disk keeps the change someone else made")
    def _(world):
        expect((world.project.root / ORDER_FILE).read_text(encoding="utf-8")).to(equal(CHANGED_ON_DISK_TEXT))

    @s.but_("a save of a file not there yet, with no version, is saved")
    def _(world):
        world.Ticket.load(CHECKOUT_FLOW.name).session.write_file(path="src/checkout/receipt.py", text=ORDER_TEXT)
        expect((world.project.root / "src" / "checkout" / "receipt.py").read_text(encoding="utf-8")).to(equal(ORDER_TEXT))


@shared_stories.scenario("Save Edited File", "Refuse to read or save a file inside the repository's .git folder")
def _(s):
    @s.given("checkout-flow's repository holds .git/config")
    def _(world):
        seed_checkout_flow(world)
        (world.project.root / ".git").mkdir(exist_ok=True)
        (world.project.root / ".git" / "config").write_text("[core]" + chr(10), encoding="utf-8")

    @s.when("the Person reads .git/config, or saves .git/hooks/pre-commit")
    def _(world):
        session = world.Ticket.load(CHECKOUT_FLOW.name).session
        world.refusals = [refusal_of(lambda: session.read_file(path=".git/config")), refusal_of(lambda: session.write_file(path=".git/hooks/pre-commit", text="exit 1"))]

    @s.then("each is refused, naming the path as inside a .git folder, which holds git's own record")
    def _(world):
        expect([(type(refusal), str(refusal).split(" is inside")[0]) for refusal in world.refusals]).to(equal([(VersionControlPathRefused, ".git/config"), (VersionControlPathRefused, ".git/hooks/pre-commit")]))

    @s.and_("nothing is written under .git")
    def _(world):
        expect((world.project.root / ".git" / "hooks" / "pre-commit").exists()).to(equal(False))

    @s.but_("a file whose name only starts with .git, such as .gitignore, is read and saved as any other")
    def _(world):
        session = world.Ticket.load(CHECKOUT_FLOW.name).session
        session.write_file(path=".gitignore", text="dist" + chr(10))
        expect(world.data_of(session.read_file(path=".gitignore"))["text"]).to(equal("dist" + chr(10)))


# --- Add Comment To File Selection --------------------------------------------------------------------------------
