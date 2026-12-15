"""BDD spec for BrandTokens - the brand's named colours the guidance page's views draw with, written from the theme's
tokens file and the practices' own colours, and the canvas source files drawn only in the brand's colours."""

import re
import sys
from pathlib import Path

from expects import be_empty, contain, equal, expect, have_key
from mamba import after, before, context, description, it

_REPO = Path(__file__).resolve().parents[5]
if str(_REPO) not in sys.path:
    sys.path.insert(0, str(_REPO))

import cdd_guidance.practices  # noqa: F401  (registers the practices with PRACTICE_CATALOGUE)
from cdd_guidance.practices.ux.model.claude_design import look
from cdd_guidance.practices.ux.model.claude_design.brand_tokens import BrandTokens
from cdd_guidance.practices.ux.rules.canvas_source_rules import colours_in
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_UX = _REPO / "harness" / ".context" / "ux"
_TOKENS_FILE = _REPO / "cdd_guidance" / "practices" / "ux" / "specifications" / "abd-works" / "abd-works-brand.css"
_VIEWS = sorted((_UX / "guidance-page").glob("*.dc.html"))
_CANVAS_FILES = [_UX / "GuidancePage.dc.html", *_VIEWS, _REPO / "cdd_guidance" / "practices" / "ux" / "model" / "claude_design" / "explorer.dc.html"]
_STYLESHEET = """
:root { --bg: #F6F5F3; --text: #111113; --accent-soft: #F2A07A; --spacing-sm: 8px; }
html[data-theme="engineering"] { --bg: #0B0B0B; --text: #E8E8ED; }
"""
_HEX = re.compile(r"#[0-9A-Fa-f]{6}\b")
# The story canvas's production code, look.py left out, since it is where the brand's colours are named.
_CANVAS_CODE = sorted(path for path in Path(look.__file__).parent.glob("*.py") if not path.name.endswith("_spec.py") and path.name != "look.py")


def _script(path: Path) -> str:
    text = path.read_text(encoding="utf-8")
    start = text.rfind("<script type=\"text/x-dc\" data-dc-script")
    return text[text.index(">", start) + 1: text.rindex("</script>")]


def _code(path: Path) -> str:
    """The file's code, its comment lines left out, where a colour may be quoted to explain a token."""
    return "\n".join(line for line in path.read_text(encoding="utf-8").splitlines() if not line.lstrip().startswith("#"))


def _brand_colours() -> set:
    practices = BrandTokens.from_theme(_TOKENS_FILE).practices
    return set(colours_in(_TOKENS_FILE.read_text(encoding="utf-8"))) | set(colours_in(" ".join(practices.values())))


with description("the brand's named colours a view of the guidance page draws with"):
    with before.each:
        self.tokens = BrandTokens(_STYLESHEET, {"Stories": "#6bcb77", "CE": "#4FC3F7", "TDD": ""})

    with it("should name each colour variable of the tokens file in camel case"):
        expect(self.tokens.colours).to(have_key("accentSoft"))

    with it("should hold the engineering theme's value of a variable over the default one"):
        expect(self.tokens.colours["text"]).to(equal("#E8E8ED"))

    with it("should keep the default theme's value under light where the engineering theme changes it"):
        expect(self.tokens.light["text"]).to(equal("#111113"))

    with it("should name no variable whose value is no colour"):
        expect(self.tokens.colours).not_to(have_key("spacingSm"))

    with it("should hold each practice's own colour by the name the page gives it"):
        expect(self.tokens.practices).to(equal({"Stories": "#6BCB77", "Clean Engineering": "#4FC3F7"}))

    with it("should write its line over the tokens line a script holds"):
        expect(self.tokens.written_into("a\nconst BRAND = {};\nb")).to(equal(f"a\n{self.tokens.line()}\nb"))

    with it("should hold the colour of each practice CDD ships when made from the theme's tokens file"):
        expect(BrandTokens.from_theme(_TOKENS_FILE).practices).to(have_key("Clean Engineering"))

    with context("with a view, and a folder holding another, copied into a canvas version"):
        with before.each:
            self.folder = SPEC_FOLDERS.temporary()
            project = Path(self.folder.name)
            self.view = project / "screens" / "GuidancePage.dc.html"
            self.nested = project / "screens" / "guidance-page" / "PaneView.dc.html"
            self.plain = project / "screens" / "guidance-page" / "Plain.dc.html"
            for path, text in ((self.view, "<script>\nconst BRAND = {};\n</script>"), (self.nested, "const BRAND = {\"bg\": \"#000000\"};"),
                               (self.plain, "<p>no tokens</p>")):
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(text, encoding="utf-8")
            self.written = self.tokens.write_into([self.view, project / "screens" / "guidance-page"])

        with after.each:
            self.folder.cleanup()

        with it("should write its line into a copied view"):
            expect(self.view.read_text(encoding="utf-8")).to(contain(self.tokens.line()))

        with it("should write its line into each view of a copied folder"):
            expect(self.nested.read_text(encoding="utf-8")).to(equal(self.tokens.line()))

        with it("should leave a copied file whose script holds no tokens line as it was"):
            expect(self.plain.read_text(encoding="utf-8")).to(equal("<p>no tokens</p>"))

        with it("should answer the files it wrote"):
            expect(sorted(self.written)).to(equal(sorted([self.view, self.nested])))


with description("the canvas source files of the guidance page"):
    with before.each:
        self.line = BrandTokens.from_theme(_TOKENS_FILE).line()

    with it("should give every view the tokens line the theme's tokens and the practices' colours write"):
        stale = [path.name for path in _VIEWS if self.line not in _script(path)]
        expect(stale).to(be_empty)

    with it("should draw every colour of a view's script through its tokens"):
        written = {path.name: _HEX.findall(_script(path).replace(self.line, "")) for path in _VIEWS}
        expect({name: found for name, found in written.items() if found}).to(be_empty)

    with it("should draw the page, its views and the story explorer only in the brand's colours"):
        brand = _brand_colours()
        stray = {path.name: [colour for colour in colours_in(path.read_text(encoding="utf-8")) if colour not in brand] for path in _CANVAS_FILES}
        expect({name: found for name, found in stray.items() if found}).to(be_empty)

    with it("should name in the story canvas's look only the brand's colours"):
        named = {name: value for name, value in vars(look).items() if name.isupper() and isinstance(value, str) and value.startswith("#")}
        expect({name: value for name, value in named.items() if value.lstrip("#").upper() not in _brand_colours()}).to(be_empty)

    with it("should write a colour in the story canvas's code only through the look's names"):
        written = {path.name: _HEX.findall(_code(path)) for path in _CANVAS_CODE}
        expect({name: found for name, found in written.items() if found}).to(be_empty)

    with it("should hold neither the old blue nor the old amber among the brand's colours"):
        expect(_brand_colours() & {"4D96FF", "FFB547"}).to(be_empty)
