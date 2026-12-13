"""Mamba spec for the files a prototype screen's markup source needs in a canvas version (ScreenFiles): each file and
folder it names copied into the version's project folder, and the component file of a ported canvas copied beside the
screens with its links repointed at those copies and the links it names to drop removed."""

import shutil
from pathlib import Path

from expects import be_false, be_true, contain, equal, expect, raise_error
from mamba import after, before, context, description, it

from cdd_guidance.practices.ux.model.claude_design.screen_files import ScreenFiles, ScreenViewMissing, ScreenViewRefused
from space.session.spec_support.spec_folders import SPEC_FOLDERS

COMPONENT = """<!doctype html><html><head>
<script src="./vendor/react.js"></script>
<script src="./support.js"></script>
<link rel="stylesheet" href="../../../assets/ds/tokens.css">
<script src="../../../assets/ds/components/bundle.js"></script>
<script src="domain.js"></script>
<script src="__feedback/frame.js" data-prototype-version="1" defer></script></head>
<body><a href="https://example.com/terms">Terms</a></body></html>
"""


def write(root: Path, path: str, text: str) -> Path:
    (root / path).parent.mkdir(parents=True, exist_ok=True)
    (root / path).write_text(text, encoding="utf-8")
    return root / path


with description("the files a prototype screen's markup source needs in a canvas version") as self:
    with before.each:
        self.root = Path(SPEC_FOLDERS.made(prefix="screen-files-"))
        self.component = write(self.root, "ux/prototype/flow/Main.dc.html", COMPONENT)
        write(self.root, "ux/prototype/flow/domain.js", "window.Domain = {};")
        write(self.root, "assets/ds/tokens.css", ":root{}")
        write(self.root, "assets/ds/components/bundle.js", "window.DS = {};")
        self.project = self.root / "ux" / "design-canvas" / "version-1" / "project"
        self.files = ScreenFiles(component=self.component,
                                 needs={"ds": self.root / "assets" / "ds", "domain.js": self.root / "ux/prototype/flow/domain.js"},
                                 dropped=(r"vendor/react", r"__feedback/"))

    with after.each:
        shutil.rmtree(self.root, ignore_errors=True)

    with context("copied into a version with the component's place beside the screens"):
        with before.each:
            self.written = self.files.copy_into(self.project, "screens/flow.dc.html")
            self.copied = (self.project / "screens" / "flow.dc.html").read_text(encoding="utf-8")

        with it("should copy each file and folder it needs to its path in the project folder"):
            expect((self.project / "ds" / "tokens.css").is_file()).to(be_true)
            expect((self.project / "ds" / "components" / "bundle.js").is_file()).to(be_true)
            expect((self.project / "domain.js").read_text(encoding="utf-8")).to(equal("window.Domain = {};"))

        with it("should repoint the component's links to those files at the copies, from where the component now sits"):
            expect(self.copied).to(contain('<link rel="stylesheet" href="../ds/tokens.css">'))
            expect(self.copied).to(contain('<script src="../ds/components/bundle.js"></script>'))
            expect(self.copied).to(contain('<script src="../domain.js"></script>'))

        with it("should drop the component's links it names to drop, with their line"):
            expect(self.copied).not_to(contain("vendor/react"))
            expect(self.copied).not_to(contain("__feedback"))
            expect(self.copied).to(contain('<html><head>\n<script src="./support.js"></script>'))

        with it("should keep links to files it does not copy, and links off the project, as they are"):
            expect(self.copied).to(contain('<script src="./support.js"></script>'))
            expect(self.copied).to(contain('href="https://example.com/terms"'))

        with it("should name every file it wrote"):
            expect(self.project / "screens" / "flow.dc.html" in self.written).to(be_true)
            expect(self.project / "domain.js" in self.written).to(be_true)

        with it("should copy over files already in the version"):
            write(self.root, "assets/ds/tokens.css", ":root{--ink:#000}")
            self.files.copy_into(self.project, "screens/flow.dc.html")
            expect((self.project / "ds" / "tokens.css").read_text(encoding="utf-8")).to(equal(":root{--ink:#000}"))

    with context("with no place for the component, as an app page's stylesheets have"):
        with it("should copy only the files it needs"):
            self.files.copy_into(self.project)
            expect((self.project / "domain.js").is_file()).to(be_true)
            expect((self.project / "screens").exists()).to(be_false)

    with context("when it names no files"):
        with it("should copy nothing"):
            expect(ScreenFiles().copy_into(self.project, "screens/flow.dc.html")).to(equal([]))
            expect(self.project.exists()).to(be_false)


PORTED_STYLESHEET = """:root{--ink:#000}
[data-theme="dark"]{--ink:#fff}
.plans{display:grid;grid-template-columns:1fr}
@media (min-width: 768px){.plans{grid-template-columns:1fr 1fr 1fr}}
@media (prefers-reduced-motion: reduce){.plans{transition:none}}
.sheet{width:100vw}
.drawer{width:50dvw;min-width:20svw;max-width:90lvw;inline-size:10vmin;block-size:5vmax}
@media not all and (min-width: 600px){.wide{display:none}}
@media screen and (max-width: 400px){.narrow{padding:0}}
@media print and (max-width: 400px){.paper{margin:0}}
"""

PORTED_COMPONENT = """<!doctype html><html><head>
<link rel="stylesheet" href="ds/bundle.css"></head>
<body><x-dc><helmet><style>.flow{padding:8px}
@media (max-width: 600px){.flow{padding:0}}</style></helmet><div class="flow"></div></x-dc></body></html>
"""


with description("a ported screen's stylesheets, copied into a canvas version") as self:
    with before.all:
        self.root = Path(SPEC_FOLDERS.made(prefix="screen-files-css-"))
        component = write(self.root, "prototype/Main.dc.html", PORTED_COMPONENT)
        write(self.root, "prototype/ds/bundle.css", PORTED_STYLESHEET)
        project = self.root / "version-1" / "project"
        ScreenFiles(component=component, needs={"ds": self.root / "prototype" / "ds"}).copy_into(project, "screens/flow.dc.html")
        self.stylesheet = (project / "ds" / "bundle.css").read_text(encoding="utf-8")
        self.component = (project / "screens" / "flow.dc.html").read_text(encoding="utf-8")

    with after.all:
        shutil.rmtree(self.root, ignore_errors=True)

    with it("should ask a width media query of the screen's frame, as a container query"):
        expect(self.stylesheet).to(contain("@container canvas-screen (min-width: 768px){.plans{grid-template-columns:1fr 1fr 1fr}}"))
        expect(self.stylesheet).not_to(contain("@media (min-width"))

    with it("should keep a media query that asks about anything but size"):
        expect(self.stylesheet).to(contain("@media (prefers-reduced-motion: reduce){.plans{transition:none}}"))

    with it("should keep every selector as written, so the theme the component sets on the page still reaches the tokens"):
        expect(self.stylesheet).to(contain(':root{--ink:#000}'))
        expect(self.stylesheet).to(contain('[data-theme="dark"]{--ink:#fff}'))
        expect(self.stylesheet).not_to(contain(".canvas-screen"))

    with it("should measure a length in the window's width by the frame's width"):
        expect(self.stylesheet).to(contain(".sheet{width:100cqw}"))

    with it("should measure every window-width length by the frame, whichever viewport the unit names"):
        expect(self.stylesheet).to(contain(".drawer{width:50cqw;min-width:20cqw;max-width:90cqw;inline-size:10cqmin;block-size:5cqmax}"))

    with it("should ask a negated width query of the frame as a negated container query"):
        expect(self.stylesheet).to(contain("@container canvas-screen not (min-width: 600px){.wide{display:none}}"))

    with it("should keep a width query's screen media type, asking the width of the frame inside it"):
        expect(self.stylesheet).to(contain("@media screen{@container canvas-screen (max-width: 400px){.narrow{padding:0}}}"))

    with it("should keep a width query for print as the media query it is"):
        expect(self.stylesheet).to(contain("@media print and (max-width: 400px){.paper{margin:0}}"))

    with it("should ask the component's own style blocks' width media queries of the frame too"):
        expect(self.component).to(contain("<style>.flow{padding:8px}@container canvas-screen (max-width: 600px){.flow{padding:0}}</style>"))


PAGE = """<!doctype html><html><head><link rel="stylesheet" href="ds/bundle.css"></head>
<body><x-dc><dc-import name="PanelView" session="{{session}}" hint-size="100%,200px"></dc-import>
<dc-import name='PaneView' pane="{{pane}}"></dc-import></x-dc></body></html>
"""
PANEL_VIEW = """<x-dc><helmet><link rel="stylesheet" href="../ds/bundle.css"><style>.panel{width:100vw}</style></helmet>
<dc-import name="ChipView" hint-size="80px,20px"></dc-import></x-dc>
"""


def _ported_page(example) -> None:
    """Give example a ported page of its own, in a folder of its own: the page, the views it imports from the folder
    named for it and from its own folder, and the design system's stylesheet they link."""
    example.root = Path(SPEC_FOLDERS.made(prefix="screen-views-"))
    example.page = write(example.root, "ux/GuidancePage.dc.html", PAGE)
    write(example.root, "ux/ds/bundle.css", ":root{}")
    write(example.root, "ux/guidance-page/PanelView.dc.html", PANEL_VIEW)
    write(example.root, "ux/guidance-page/ChipView.dc.html", "<x-dc><span>chip</span></x-dc>")
    write(example.root, "ux/PaneView.dc.html", '<x-dc><dc-import name="ChipView"></dc-import></x-dc>')
    example.project = example.root / "ux" / "design-canvas" / "version-1" / "project"
    example.files = ScreenFiles(component=example.page, needs={"ds": example.root / "ux" / "ds"})


# A copy writes the page, its views and their stylesheet, 65-78 ms of file writes on Windows, so the contexts whose
# examples only read what one copy wrote make it once, in a before.all; a context that changes a view first has its own.
with description("the views a ported page mounts through dc-import, copied into a canvas version") as self:
    with context("copied with the page beside the screens"):
        with before.all:
            _ported_page(self)
            self.written = self.files.copy_into(self.project, "screens/GuidancePage.dc.html")

        with after.all:
            shutil.rmtree(self.root, ignore_errors=True)

        with it("should copy each view the page imports from the folder named for the page beside the screens, under the name it is imported by"):
            expect((self.project / "screens" / "PanelView.dc.html").is_file()).to(be_true)

        with it("should copy a view the page imports from the page's own folder when the page's folder holds none of that name"):
            expect((self.project / "screens" / "PaneView.dc.html").is_file()).to(be_true)

        with it("should copy each view a copied view imports, as deep as they go"):
            expect((self.project / "screens" / "ChipView.dc.html").read_text(encoding="utf-8")).to(equal("<x-dc><span>chip</span></x-dc>"))

        with it("should repoint a view's links to the files copied at the copies, from where the view now sits"):
            view = (self.project / "screens" / "PanelView.dc.html").read_text(encoding="utf-8")
            expect(view).to(contain('<link rel="stylesheet" href="../ds/bundle.css">'))

        with it("should lay a view's own style blocks out by the screen's frame"):
            view = (self.project / "screens" / "PanelView.dc.html").read_text(encoding="utf-8")
            expect(view).to(contain(".panel{width:100cqw}"))

        with it("should name each view the page imports among the files it wrote"):
            expect(self.project / "screens" / "PanelView.dc.html" in self.written).to(be_true)

        with it("should name each view a copied view imports among the files it wrote"):
            expect(self.project / "screens" / "ChipView.dc.html" in self.written).to(be_true)

    with context("asked where its copies come from"):
        with before.all:
            _ported_page(self)
            self.sources = self.files.sources("screens/GuidancePage.dc.html")

        with after.all:
            shutil.rmtree(self.root, ignore_errors=True)

        with it("should name a view from the folder named for the page by the path its copy takes beside the page"):
            expect(self.sources["screens/PanelView.dc.html"]).to(equal(self.root / "ux" / "guidance-page" / "PanelView.dc.html"))

        with it("should name a view from the page's own folder by the path its copy takes beside the page"):
            expect(self.sources["screens/PaneView.dc.html"]).to(equal(self.root / "ux" / "PaneView.dc.html"))

        with it("should name a view a copied view imports by the path its copy takes beside the page"):
            expect(self.sources["screens/ChipView.dc.html"]).to(equal(self.root / "ux" / "guidance-page" / "ChipView.dc.html"))

    with context("when a view imports a sibling of its own folder that the folder named for the page holds too"):
        with before.each:
            _ported_page(self)

        with after.each:
            shutil.rmtree(self.root, ignore_errors=True)

        with it("should copy the sibling from the importing view's own folder"):
            write(self.root, "ux/PaneView.dc.html", '<x-dc><dc-import name="BadgeView"></dc-import></x-dc>')
            write(self.root, "ux/BadgeView.dc.html", "<x-dc>sibling</x-dc>")
            write(self.root, "ux/guidance-page/BadgeView.dc.html", "<x-dc>other</x-dc>")
            expect(self.files.sources("screens/GuidancePage.dc.html")["screens/BadgeView.dc.html"]).to(equal(self.root / "ux" / "BadgeView.dc.html"))

    with context("when two views import one name that leads each to a file of its own"):
        with before.each:
            _ported_page(self)

        with after.each:
            shutil.rmtree(self.root, ignore_errors=True)

        with it("should stop, naming both files, since both would be copied to one place"):
            write(self.root, "ux/PaneView.dc.html", '<x-dc><dc-import name="BadgeView"></dc-import></x-dc>')
            write(self.root, "ux/BadgeView.dc.html", "<x-dc>sibling</x-dc>")
            write(self.root, "ux/guidance-page/PanelView.dc.html", '<x-dc><dc-import name="BadgeView"></dc-import></x-dc>')
            write(self.root, "ux/guidance-page/BadgeView.dc.html", "<x-dc>other</x-dc>")
            expect(lambda: self.files.sources("screens/GuidancePage.dc.html")).to(
                raise_error(ScreenViewRefused, contain(str(self.root / "ux" / "BadgeView.dc.html"))))

    with context("when a view imports another file under the page's own name"):
        with before.each:
            _ported_page(self)

        with after.each:
            shutil.rmtree(self.root, ignore_errors=True)

        with it("should stop, naming the page, since its copy would take the page's place"):
            write(self.root, "ux/guidance-page/ChipView.dc.html", '<x-dc><dc-import name="GuidancePage"></dc-import></x-dc>')
            write(self.root, "ux/guidance-page/GuidancePage.dc.html", "<x-dc>impostor</x-dc>")
            expect(lambda: self.files.copy_into(self.project, "screens/GuidancePage.dc.html")).to(
                raise_error(ScreenViewRefused, contain("GuidancePage")))

    with context("when views import each other in a cycle, back to the page"):
        with before.all:
            _ported_page(self)
            write(self.root, "ux/guidance-page/ChipView.dc.html", '<x-dc><dc-import name="PanelView"></dc-import><dc-import name="GuidancePage"></dc-import></x-dc>')
            self.files.copy_into(self.project, "screens/GuidancePage.dc.html")

        with after.all:
            shutil.rmtree(self.root, ignore_errors=True)

        with it("should copy each view in the cycle once"):
            expect(sorted(path.name for path in (self.project / "screens").glob("*.dc.html"))).to(
                equal(["ChipView.dc.html", "GuidancePage.dc.html", "PaneView.dc.html", "PanelView.dc.html"]))

        with it("should keep the page's own copy, not copy it again as a view"):
            expect((self.project / "screens" / "GuidancePage.dc.html").read_text(encoding="utf-8")).to(contain('<link rel="stylesheet" href="../ds/bundle.css">'))

    with context("when an import names a path rather than a view"):
        with before.each:
            _ported_page(self)

        with after.each:
            shutil.rmtree(self.root, ignore_errors=True)

        with it("should stop, naming the import, since its copy would leave the screens folder"):
            write(self.root, "ux/guidance-page/ChipView.dc.html", '<x-dc><dc-import name="../Secret"></dc-import></x-dc>')
            write(self.root, "Secret.dc.html", "<x-dc></x-dc>")
            expect(lambda: self.files.copy_into(self.project, "screens/GuidancePage.dc.html")).to(
                raise_error(ScreenViewRefused, contain("../Secret")))

    with context("when the page imports a view neither folder holds"):
        with before.each:
            _ported_page(self)

        with after.each:
            shutil.rmtree(self.root, ignore_errors=True)

        with it("should stop, naming the view and where it was looked for"):
            write(self.root, "ux/GuidancePage.dc.html", PAGE.replace("PanelView", "MissingView"))
            expect(lambda: self.files.copy_into(self.project, "screens/GuidancePage.dc.html")).to(
                raise_error(ScreenViewMissing, contain("MissingView")))

    with context("when a copied view imports a view no folder holds"):
        with before.each:
            _ported_page(self)

        with after.each:
            shutil.rmtree(self.root, ignore_errors=True)

        with it("should stop, naming the view and the view that imports it"):
            write(self.root, "ux/guidance-page/ChipView.dc.html", '<x-dc><dc-import name="GoneView"></dc-import></x-dc>')
            expect(lambda: self.files.copy_into(self.project, "screens/GuidancePage.dc.html")).to(
                raise_error(ScreenViewMissing, contain(f"{self.root / 'ux' / 'guidance-page' / 'ChipView.dc.html'} mounts the view GoneView")))
