"""The apps the session board's server serves, registered when the board is: the CDD Kanban and the Story UI editor."""
from expects import contain, equal, expect

from mamba import description, it

from harness.apps.app import APPS, CHECKOUT
from space.kanban.board_app import APP_FOLDER, BOARD_SERVER_IMPORTS, BOARD_APP_PORTS, BOARD_SERVER, KANBAN_APP, STORY_UI_APP, STORY_UI_FOLDER


with description("the session board's apps"):
    with it("should read the board's ports from the file its server reads"):
        expect(list(BOARD_APP_PORTS.of("board"))).to(equal(BOARD_APP_PORTS.file.read()["board"]))

    with it("should register the CDD Kanban and the Story UI editor with every app"):
        expect(APPS.registered).to(contain(KANBAN_APP, STORY_UI_APP))

    with it("should give the CDD Kanban the board's app folder and server"):
        expect((KANBAN_APP.folder, KANBAN_APP.server)).to(equal((APP_FOLDER, BOARD_SERVER)))

    # The chat that opens the board starts this command, as /board did, and stops it when the chat ends.
    with it("should start the board's server with node on its script, through tsx, in the board's app folder, on its ports"):
        expect((BOARD_SERVER.command, BOARD_SERVER.folder, BOARD_SERVER.ports)).to(equal((["node", "--import", "tsx", "packages/session-board/serve.ts"], APP_FOLDER.as_posix(), BOARD_APP_PORTS.of("board"))))

    # The board's server serves the Story UI editor, an app of the panel.
    with it("should open the Story UI editor on the board's port at /story-map, from its app folder, panel/apps/story_ui"):
        expect((STORY_UI_APP.folder, STORY_UI_APP.server, STORY_UI_APP.page)).to(equal((STORY_UI_FOLDER, BOARD_SERVER, "/story-map")))

    with it("should keep the Story UI editor in the panel's apps, apart from the Stories practice it draws"):
        expect(STORY_UI_FOLDER.relative_to(APP_FOLDER.parents[2]).as_posix()).to(equal("panel/apps/story_ui"))

    # A deploy writes the language adapters (the generated routes the board's server serves) and the practices' web
    # packages (the generated classes and presentations the Story UI draws) outside the app folders, so app.open builds
    # the page again and restarts the board when they change; else the page and the server keep what they started with.
    with it("should build the Story UI page again when the language adapters or the practices it imports change"):
        expect(STORY_UI_APP.package.sources.imported).to(equal((CHECKOUT / ".claude" / "language-adapters" / "typescript", CHECKOUT / "cdd_guidance" / "practices")))

    with it("should restart the board's server when what it imports from the guidance panel by a relative path changes"):
        expect(KANBAN_APP.package.sources.imported).to(contain(*BOARD_SERVER_IMPORTS))
