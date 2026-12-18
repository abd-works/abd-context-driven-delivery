"""Each app in ``panel/apps/`` holds only its page and where its panes sit (``app-holds-page-and-layout-only``). An app's
file may import a generated client or view through ``@cdd/`` to instantiate or place it, and holds no logic of a node:
it imports no file of a practice's ``web/generated/`` folder, which only that practice's web package imports
(``app-imports-the-presentation``), reads no node of the session's graph and names no tool. A read of a node written in
an app behaves differently from the same read in every other app, and a generated file imported there ties the app to
the generated layer, so a change to it is made in more than one place (card cb64efdd777e). An app's test tests the app:
it imports a file of an app, and a test of a generated class or a base component sits beside that class, in the
practice's web package or beside the base template, where a change to the class finds it. Test files may use a
generated client as a fake, name tools and read nodes: their fakes answer as the cdd server does, which names each tool
it ran."""

import re
from pathlib import Path

from expects import equal, expect
from mamba import before, description, it

REPO = Path(__file__).resolve().parents[3]
APPS = REPO / "panel" / "apps"
SOURCE_SUFFIXES = (".ts", ".tsx")
LEFT_OUT = ("node_modules", "dist")
TEST_MARKS = (".test.", ".spec.", ".story.")

# An import, a dynamic import or a glob of files, from a practice's generated folder.
GENERATED_IMPORT = re.compile(r"""(?:from|import|import\.meta\.glob[^(]*\()\s*\(?\s*['"`][^'"`]*/web/generated/""")
# The reads of the session's knowledge graph that answer nodes, which only the base components call.
NODE_READ = re.compile(r"\.(graphNodeRanges|graphMembers|fileNodes|graphBranch|graphTrees|graphChangesAfter|matchingNodes|graphFilter|graphFixPrompt)\(")
# The name of a cdd tool written as text, alone or inside a longer string or template, such as 'session.graph_node_ranges'
# or `Opening a file, calling session.file`: the objects whose tools a page calls, a dot, and a snake_case operation; not
# a field read in code inside the text, such as `${session.root}`, nor a path such as session.json.
TOOL_OBJECTS = (
    "session|sessions|graph|story|story-map|epic|scenario|step|example|background|increment|ticket|backlog-item|queue|item"
    "|item-step|windows|file-manager|file-comments|fix-sending|failure-fix|render|repo|repos|app|board|bot|chat|chats"
    "|domain-class|ooad-class|module|package|aggregate|bounded-context|ux-map|screen|region|control|interaction|transition"
    "|spec|stage|pane|pane-layout|robot-brief|server-health|fidelity-progress|format-alignment|cdd"
)
# A file's extension after a name, such as ticket.py or app.tsx, which is a file, not a tool.
FILE_EXTENSION = r"(?:ts|tsx|js|mjs|py|md|json|css|html|drawio|whiteboard|log|yaml|yml|txt|toml)\b"
TOOL_NAME = re.compile(
    rf"""['"`][^'"`\n]*(?<![{{.\w$/-])(?:{TOOL_OBJECTS})\.(?!{FILE_EXTENSION})[a-z]+(?:_[a-z]+)*\b(?![.(\w/-])"""
    rf"""|\bcalling [a-z][a-z-]*\.[a-z]+(?:_[a-z]+)*\b"""
)


def _app_files(apps: Path, are_tests: bool) -> list[Path]:
    """Every source file of an app under apps, its test files when are_tests, else those that are neither a test nor
    test support."""
    return sorted(
        path for path in apps.rglob("*")
        if path.suffix in SOURCE_SUFFIXES and not any(part in LEFT_OUT for part in path.parts) and any(mark in path.name for mark in TEST_MARKS) == are_tests
    )


# An import of a file of an app: beside it, or of the guidance page every pane is built with.
APP_IMPORT = re.compile(r"""(?:from|import\()\s*['"](?:\./|\.\./|@guidance-panel/|@panes-app/)""")


def _testing_no_app(tests: list[Path], root: Path) -> list[str]:
    """Each test of tests that imports no file of an app, so tests a generated class or a base component instead."""
    return [path.relative_to(root).as_posix() for path in tests if not APP_IMPORT.search(path.read_text(encoding="utf-8"))]


# A line that is only a comment, which may name a tool to say what the code beside it reaches.
COMMENT_LINE = re.compile(r"^\s*(?://|/\*|\*|\{/\*)")


def _breaking(sources: list[Path], rule: re.Pattern[str], root: Path) -> list[str]:
    """Each line of sources that rule finds, as file:line; a line that is only a comment is left out."""
    return [
        f"{path.relative_to(root).as_posix()}:{number}"
        for path in sources
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1)
        if not COMMENT_LINE.match(line) and rule.search(line)
    ]


with description("the apps in panel/apps") as self:
    with before.all:
        self.sources = _app_files(APPS, are_tests=False)
        self.tests = _app_files(APPS, are_tests=True)

    with it("should import no generated file of a practice"):
        expect(_breaking(self.sources, GENERATED_IMPORT, REPO)).to(equal([]))

    with it("should read no node of the session's graph"):
        expect(_breaking(self.sources, NODE_READ, REPO)).to(equal([]))

    with it("should name no cdd tool"):
        expect(_breaking(self.sources, TOOL_NAME, REPO)).to(equal([]))

    with it("should import no generated file of a practice in their tests"):
        expect(_breaking(self.tests, GENERATED_IMPORT, REPO)).to(equal([]))

    with it("should test an app in each of their tests"):
        expect(_testing_no_app(self.tests, REPO)).to(equal([]))


with description("an app's source as the check reads it") as self:
    with it("should find an import of a generated file"):
        expect(bool(GENERATED_IMPORT.search("import { storyRoutes } from '@practices/stories/web/generated/model/story';"))).to(equal(True))

    with it("should find a glob of generated files"):
        expect(bool(GENERATED_IMPORT.search("import.meta.glob('@practices/*/web/generated/*-node-kinds.tsx')"))).to(equal(True))

    with it("should find an import of a practice's presentation clean"):
        expect(bool(GENERATED_IMPORT.search("import { STORY_MAP_SERVED } from '@practices/stories/web/served';"))).to(equal(False))

    with it("should find a read of a node"):
        expect(bool(NODE_READ.search("await this.session.graphMembers(path)"))).to(equal(True))

    with it("should find a tool named as text"):
        expect(bool(TOOL_NAME.search("listAnswered('session.graph_members', answer)"))).to(equal(True))

    with it("should find a tool named inside a longer text"):
        expect(bool(TOOL_NAME.search("notices.fail(reason, 'Opening a file, calling session.file')"))).to(equal(True))

    with it("should find a dynamic import of a generated file"):
        expect(bool(GENERATED_IMPORT.search("await import(`@practices/${practice}/web/generated/${practice}-node-kinds.tsx`)"))).to(equal(True))

    with it("should find a read of the session's graph filter"):
        expect(bool(NODE_READ.search("await this.session.graphFilter()"))).to(equal(True))

    with it("should find a render tool named as text"):
        expect(bool(TOOL_NAME.search("notices.fail(reason, 'render.render did not answer')"))).to(equal(True))

    with it("should find a repository tool named as text"):
        expect(bool(TOOL_NAME.search("'repo.push_commit'"))).to(equal(True))

    with it("should find a test of a base component, which imports no file of an app"):
        expect(bool(APP_IMPORT.search("import { NodeRemoval } from '@cdd/harness/graph/node-view';"))).to(equal(False))

    with it("should find a test of an app's own file"):
        expect(bool(APP_IMPORT.search("import { PanelPatterns } from './panel-patterns';"))).to(equal(True))

    with it("should find a test of the page by a dynamic import"):
        expect(bool(APP_IMPORT.search("const { PaneActions } = await import('@panes-app/pane-actions');"))).to(equal(True))

    with it("should find a file's name clean"):
        expect(bool(TOOL_NAME.search("'Ticket (ticket.py)'"))).to(equal(False))
