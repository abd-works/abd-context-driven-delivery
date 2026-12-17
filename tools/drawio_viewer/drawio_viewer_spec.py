"""Mamba spec for the links of a diagram the draw.io viewer shows. Reported 2026-11-26: a story's link in the story map
showed "not found" at 127.0.0.1:8791/story_tests/..., since the browser read the link against the viewer. The viewer
now sends a link to a file through the guidance page, and writes it back as it was when the diagram is saved."""

import html
import sys
import urllib.parse
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from expects import contain, equal, expect, raise_error
from mamba import after, before, context, description, it

from space.session.spec_support.outside_folder import OutsideFolder
from space.session.spec_support.spec_folders import SPEC_FOLDERS
from tools.drawio_viewer.drawio_viewer import DiagramLinks, DiagramOpening, DiagramRefused, DrawioFiles, links_written_back

STORY_LINK = "../story_tests/register/register_story.test.md"
DIAGRAM = '<mxfile><UserObject label="Register" link="{story}" id="1"/><UserObject label="Map" link="story-map.md#e-register" id="2"/><UserObject label="Web" link="https://example.org/a?b=1&amp;c=2" id="3"/><UserObject label="Page" link="#data-page" id="4"/></mxfile>'.format(story=STORY_LINK)


def _link_of(xml: str, cell: str) -> str:
    """The link the cell with id cell carries in xml, as a browser reads it."""
    start = xml.index(f'id="{cell}"')
    attribute = xml.rindex('link="', 0, start) + len('link="')
    return html.unescape(xml[attribute:xml.index('"', attribute)])


with description("a diagram opened in the draw.io viewer") as self:
    with before.each:
        self.links = DiagramLinks("C:/dev/shop/.context/story-map.drawio", DiagramOpening("http://localhost:5173", "C:/dev/shop", "chat-1", "ui-fixes"))
        self.shown = self.links.sent_through_page(DIAGRAM)

    with context("with a link to a story file beside it"):
        with before.each:
            self.sent = urllib.parse.urlparse(_link_of(self.shown, "1"))

        with it("should send the link to the guidance page's draw.io link route"):
            expect(f"{self.sent.scheme}://{self.sent.netloc}{self.sent.path}").to(equal("http://localhost:5173/api/drawio/link"))

        with it("should carry the link as the diagram holds it, with the diagram, project, chat and ticket"):
            query = {key: values[0] for key, values in urllib.parse.parse_qs(self.sent.query).items()}
            expect(query).to(equal({"diagram": "C:/dev/shop/.context/story-map.drawio", "project": "C:/dev/shop", "chat": "chat-1", "ticket": "ui-fixes", "link": STORY_LINK}))

    with context("with a link to a heading of a file beside it"):
        with it("should carry the heading's anchor in the link it sends"):
            query = urllib.parse.parse_qs(urllib.parse.urlparse(_link_of(self.shown, "2")).query)
            expect(query["link"]).to(equal(["story-map.md#e-register"]))

    with context("with a link to a web page"):
        with it("should leave it as it is"):
            expect(_link_of(self.shown, "3")).to(equal("https://example.org/a?b=1&c=2"))

    with context("with a link to a page of the diagram itself"):
        with it("should leave it as it is"):
            expect(_link_of(self.shown, "4")).to(equal("#data-page"))

    with context("that is saved"):
        with it("should write every link back exactly as the diagram held it"):
            expect(links_written_back(self.shown)).to(equal(DIAGRAM))

    with context("that is saved after the page was opened at its other address, 127.0.0.1"):
        with it("should write every link back exactly as the diagram held it"):
            shown = DiagramLinks("C:/dev/shop/.context/story-map.drawio", DiagramOpening("http://127.0.0.1:5173", "C:/dev/shop")).sent_through_page(DIAGRAM)
            expect(links_written_back(shown)).to(equal(DIAGRAM))

    with context("opened by hand, with no chat or ticket named"):
        with it("should send the link without them"):
            shown = DiagramLinks("C:/dev/shop/.context/story-map.drawio", DiagramOpening("http://localhost:5173", "C:/dev/shop")).sent_through_page(DIAGRAM)
            expect(sorted(urllib.parse.parse_qs(urllib.parse.urlparse(_link_of(shown, "1")).query))).to(equal(["diagram", "link", "project"]))


PLAN = "<mxfile><diagram/></mxfile>"
EDITED = "<mxfile><diagram><mxCell/></diagram></mxfile>"


def _project() -> Path:
    """A project a session works in: a repository whose top holds a .sessions folder, and a diagram in .context."""
    project = Path(SPEC_FOLDERS.made("drawio-project-")).resolve()
    (project / ".git").mkdir()
    (project / ".sessions" / "main").mkdir(parents=True)
    (project / ".context").mkdir()
    (project / ".context" / "plan.drawio").write_text(PLAN, encoding="utf-8")
    return project


with description("the draw.io viewer's files") as self:
    with before.each:
        self.project = _project()
        self.files = DrawioFiles(self.project)
        self.outside = OutsideFolder()
        (self.outside.folder / "plan.drawio").write_text(PLAN, encoding="utf-8")

    with after.each:
        self.outside.close()

    with context("asked for a diagram of the project it serves"):
        with it("should read it"):
            expect(self.files.read(".context/plan.drawio")[1]).to(equal(PLAN))

        with it("should write it"):
            self.files.write(".context/plan.drawio", EDITED)
            expect((self.project / ".context" / "plan.drawio").read_text(encoding="utf-8")).to(equal(EDITED))

    with context("asked for a diagram of another project a session works in"):
        with it("should read it"):
            other = _project()
            expect(self.files.read(str(other / ".context" / "plan.drawio"))[1]).to(equal(PLAN))

    with context("asked for a diagram in a folder no session works in"):
        with it("should refuse to read it, naming the diagram"):
            named = str(self.outside.folder / "plan.drawio")
            expect(lambda: self.files.read(named)).to(raise_error(DiagramRefused, f"{named} is in no folder a session works in"))

        with it("should refuse to write it, leaving it as it was"):
            named = str(self.outside.folder / "plan.drawio")
            expect(lambda: self.files.write(named, EDITED)).to(raise_error(DiagramRefused))
            expect((self.outside.folder / "plan.drawio").read_text(encoding="utf-8")).to(equal(PLAN))

    with context("asked for a diagram through a folder link that leads outside every folder a session works in"):
        with it("should refuse it, judged where the link leads"):
            self.outside.link_from(self.project / "notes")
            expect(lambda: self.files.read("notes/plan.drawio")).to(raise_error(DiagramRefused, "notes/plan.drawio is in no folder a session works in"))

    with context("asked for a diagram inside the project's .git folder"):
        with before.each:
            (self.project / ".git" / "plan.drawio").write_text(PLAN, encoding="utf-8")

        with it("should refuse to read it"):
            expect(lambda: self.files.read(".git/plan.drawio")).to(raise_error(DiagramRefused, ".git/plan.drawio is inside a .git folder"))

        with it("should refuse to write it, leaving it as it was"):
            expect(lambda: self.files.write(".GIT/plan.drawio", EDITED)).to(raise_error(DiagramRefused, contain("is inside a .git folder")))
            expect((self.project / ".git" / "plan.drawio").read_text(encoding="utf-8")).to(equal(PLAN))
