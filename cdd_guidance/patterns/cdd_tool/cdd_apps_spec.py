"""A new CDD app scaffolded around generated views: the app's folder in panel/apps, its root that instantiates one
generated client for each view, its page that draws each view with that client, its entry, its server that lists the
generated routes, and what it needs to build, each written from the CDD tool pattern's templates."""

import json
import shutil
import tempfile
from pathlib import Path

from expects import contain, equal, expect, have_key, raise_error
from mamba import after, before, context, description, it

from harness.agent_tools.agent_tools import ToolsetReference

from cdd_guidance.patterns.cdd_tool.cdd_apps import AppFolderHeld, AppPortHeld, CddApps
from cdd_guidance.patterns.cdd_tool.hand_written_code import GeneratedClassNotInstalled

_SESSION_TS = """export class Session {}
export class SessionClientGenerated extends Session {
  static named(api: CddApi, session: string): SessionClientGenerated {
    return new SessionClientGenerated(api, null, session)
  }
}
export const sessionRoutes: CddRoute[] = []
"""
_SESSIONS_TS = """export class Sessions {}
export class SessionsClientGenerated extends Sessions {
  constructor(readonly api: CddApi, state: SessionsData | null = null) {
    super(state)
  }
}
export const sessionsRoutes: CddRoute[] = []
"""
_STAGE_TS = """export class SessionStage {}
export class SessionStageClientGenerated extends SessionStage {
  static named(api: CddApi, session: string, stage: string): SessionStageClientGenerated {
    return new SessionStageClientGenerated(api, null, session, stage)
  }
}
export const sessionStageRoutes: CddRoute[] = []
"""


def _view(name: str) -> str:
    return f"export function {name}({{ client }}: Props): ReactNode {{ return null }}\n"


def _installed(project: Path) -> None:
    (project / ".claude" / "language-adapters" / "typescript").mkdir(parents=True)
    for module, object_file, text, view in (
        ("space/session", "session", _SESSION_TS, "SessionViewGenerated"),
        ("space/session", "sessions", _SESSIONS_TS, "SessionsViewGenerated"),
        ("harness/guidance", "session-stage", _STAGE_TS, "SessionStageViewGenerated"),
    ):
        folder = project / module / "web" / "generated"
        folder.mkdir(parents=True, exist_ok=True)
        (folder / f"{object_file}.ts").write_text(text, encoding="utf-8")
        (folder / f"{object_file}-views.tsx").write_text(_view(view), encoding="utf-8")


_VIEWS = ["space/session/session/SessionViewGenerated", "harness/guidance/session-stage/SessionStageViewGenerated"]


with description("the CDD apps of a project, each a folder of panel/apps"):
    with before.each:
        self.project = Path(tempfile.mkdtemp(prefix="cdd-apps-"))
        _installed(self.project)
        self.apps = CddApps.load(project=self.project)

    with after.each:
        shutil.rmtree(self.project, ignore_errors=True)

    with it("should be published as the toolset cdd-apps, offering new_cdd_app"):
        expect(ToolsetReference.of(CddApps).made().tools).to(have_key("new_cdd_app"))

    with context("and a new app is scaffolded around two generated views"):
        with before.each:
            self.answer = self.apps.new_cdd_app("Session Board", _VIEWS, 5190)
            self.folder = self.project / "panel" / "apps" / "session_board"
            self.read = lambda file: (self.folder / file).read_text(encoding="utf-8")

        with it("should write the app's folder in panel/apps, named after the app"):
            expect(self.answer["folder"]).to(equal("panel/apps/session_board"))

        with it("should write its root, page, entry, page file, server and what it builds with"):
            expect(sorted(self.answer["files"])).to(equal(sorted([
                "session-board.ts", "session-board-page.tsx", "main.tsx", "index.html", "server.ts",
                "package.json", "tsconfig.json", "vite.config.ts", "ports.json",
            ])))

        with it("should make the root instantiate one generated client for each view, by its identity"):
            root = self.read("session-board.ts")
            expect(root).to(contain("export class SessionBoard {"))
            expect(root).to(contain("this.session = SessionClientGenerated.named(api, session)"))
            expect(root).to(contain("this.sessionStage = SessionStageClientGenerated.named(api, session, stage)"))

        with it("should take each identity the clients are named by once, in the root's constructor"):
            expect(self.read("session-board.ts")).to(contain("constructor(api: CddApi, session: string, stage: string)"))

        with it("should carry the pattern's rules in the root's text, so the agent filling it need not remember them"):
            root = self.read("session-board.ts")
            expect(root).to(contain("state-lives-behind-the-tool"))
            expect(root).to(contain("domain-lives-in-python"))

        with it("should make the page draw each generated view with the client the root made for it"):
            page = self.read("session-board-page.tsx")
            expect(page).to(contain("import { SessionViewGenerated } from '../../../space/session/web/generated/session-views'"))
            expect(page).to(contain("<SessionViewGenerated client={app.session} />"))
            expect(page).to(contain("<SessionStageViewGenerated client={app.sessionStage} />"))

        with it("should make the entry read each identity from the page's address"):
            expect(self.read("main.tsx")).to(contain("address.get('stage') ?? ''"))

        with it("should make the server list the generated routes of each view's domain class"):
            server = self.read("server.ts")
            expect(server).to(contain("import { sessionStageRoutes } from '../../../harness/guidance/web/generated/session-stage'"))
            expect(server).to(contain("...sessionRoutes,"))

        with it("should give the app the port it was asked for, in the ports file its server reads"):
            expect(json.loads(self.read("ports.json"))).to(equal({"app": [5190]}))

        with it("should map @cdd to the project's install for the type check and the build"):
            expect(self.read("tsconfig.json")).to(contain('"@cdd/*": ["../../../.claude/language-adapters/typescript/*"]'))
            expect(self.read("vite.config.ts")).to(contain("'@cdd': resolved('../../../.claude/language-adapters/typescript')"))

        with it("should refuse to scaffold an app again over the folder it wrote"):
            expect(lambda: self.apps.new_cdd_app("Session Board", _VIEWS, 5191)).to(raise_error(AppFolderHeld))

        with it("should refuse a port another app of the project already answers on"):
            expect(lambda: self.apps.new_cdd_app("Stage Board", _VIEWS, 5190)).to(raise_error(AppPortHeld))

    with context("and a new app is scaffolded around the view of a client named by no identity"):
        with it("should make the root instantiate the client with the page's api alone"):
            self.apps.new_cdd_app("Session List", ["space/session/sessions/SessionsViewGenerated"], 5192)
            root = (self.project / "panel" / "apps" / "session_list" / "session-list.ts").read_text(encoding="utf-8")
            expect(root).to(contain("this.sessions = new SessionsClientGenerated(api)"))

    with context("and a new app names a view the project's install does not hold"):
        with it("should refuse it before any file is written"):
            missing = lambda: self.apps.new_cdd_app("Nothing Board", ["space/session/session/NoSuchViewGenerated"], 5193)
            expect(missing).to(raise_error(GeneratedClassNotInstalled))
            expect((self.project / "panel" / "apps" / "nothing_board").exists()).to(equal(False))
