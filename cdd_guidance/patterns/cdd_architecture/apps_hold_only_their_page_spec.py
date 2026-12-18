"""Each app in ``panel/apps/`` holds only its page and where its panes sit (``app-holds-page-and-layout-only``): it
imports a practice's presentation, never its generated files (``app-imports-the-presentation``), reads no node and names
no tool. A read of a node written in an app behaves differently from the same read in every other app, and a generated
file imported there ties the app to the generated layer, so a change to it is made in more than one place (card
cb64efdd777e). Test files and test support are left out: they may reach any layer to set up what they test."""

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
TOOL_NAME = re.compile(r"""['"`][^'"`\n]*(?<![{.\w$/])(?:session|graph|story|epic|scenario|step|ticket|queue|windows|file-manager)\.[a-z]+(?:_[a-z]+)*\b(?![.(\w/-])|\bcalling [a-z][a-z-]*\.[a-z]+(?:_[a-z]+)*\b""")


def _app_sources(apps: Path) -> list[Path]:
    """Every source file of an app under apps that is neither a test nor test support."""
    return sorted(
        path for path in apps.rglob("*")
        if path.suffix in SOURCE_SUFFIXES and not any(part in LEFT_OUT for part in path.parts) and not any(mark in path.name for mark in TEST_MARKS)
    )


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
        self.sources = _app_sources(APPS)

    with it("should import no generated file of a practice"):
        expect(_breaking(self.sources, GENERATED_IMPORT, REPO)).to(equal([]))

    with it("should read no node of the session's graph"):
        expect(_breaking(self.sources, NODE_READ, REPO)).to(equal([]))

    with it("should name no cdd tool"):
        expect(_breaking(self.sources, TOOL_NAME, REPO)).to(equal([]))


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
