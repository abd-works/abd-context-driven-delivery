"""What of a script is no code, told from its code as a person reads it (card 593fe059c14b): a quote or a bracket in a
regular expression, or a template string inside another, never hides the class written below it."""

from pathlib import Path

from expects import equal, expect
from mamba import context, description, it

from cdd_guidance.practices.clean_engineering.model.code_names import CodeNames, unclosed_bracket
from cdd_guidance.practices.clean_engineering.model.parameter_list import CodeText
from cdd_guidance.practices.clean_engineering.model.typescript.typescript_class_model import TypeScriptCleanEngineeringModel
from cdd_guidance.practices.source_code.script_prose import ScriptProse

# Each line as a person writes it, and its code alone, every character of its prose a space.
_REGULAR_EXPRESSIONS = {
    "quotes in a set": ("""a = /["'`]/g; b""", "a =         ; b"),
    "a bracket and an escaped slash": (r"const a = /\/\{[^/{]+/; b", "const a =             ; b"),
    "after return": ("""return /['"]/.test(a); b""", "return       .test(a); b"),
    "after a comment": ("a(/* it's */ /'/); b", "a(              ); b"),
    "first of the text": ("/'/.test(a); b", "   .test(a); b"),
}
_DIVISIONS = {
    "of names": ("x = a / b / c; s = 'q'; b", "x = a / b / c; s =    ; b"),
    "of what brackets hold": ("x = (a) / 2; s = '/'; b", "x = (a) / 2; s =    ; b"),
    "after a comment": ("x = y /* c */ / z; s = 'a'; b", "x = y         / z; s =    ; b"),
    "the end of a tag": ("<p>it's</p>", "<p>it's</p>"),
}
_TEMPLATES = {
    "in the code another holds": ("`a ${ f(`in ${x} \"`) } b`; c", "      f(      x    )     ; c"),
    "with brackets in the code it holds": ("`${ {a: 1}.a }`; c", "    {a: 1}.a   ; c"),
    "with a regular expression in the code it holds": ("`${a.replace(/[`}]/g, '')}`; c", "   a.replace(       ,   )  ; c"),
    "that nothing ends": ("`it \nb", "`it \nb"),
}
# The same in a script that writes elements.
_ELEMENTS = {
    "in an element": ("return <h1 id='a'>Ledger</h1>; b", "return <h1 id=   >      </h1>; b"),
    "with a quote in them": ("x = (<p>it's {a.b} and /c</p>); d", "x = (<p>     {a.b}       </p>); d"),
    "in an element inside another, and in the code one holds": ("<>One {all.map(l => <b key={l.k}>Two {'x'}</b>)} Three<Br /></>", "<>    {all.map(l => <b key={l.k}>    {   }</b>)}      <Br /></>"),
    "over lines": ("a = <p>\n  One\n</p>; b", "a = <p>\n     \n</p>; b"),
}
_NO_ELEMENTS = {
    "a type's parameters": ("const f = <T,>(a: T) => a; const g = <T extends A>(a: T) => a; b", ) * 2,
    "a comparison": ("if (a <b && c> d) { e(); }",) * 2,
    "a type an object holds": ("x = new Map<string, Ledger>(); type F = <T>(a: T) => T; b",) * 2,
}
_PAGE = """export class Escaped {
  of(text: string): string {
    return text.replace(/[`{"]/g, "") + `<p ${this.held ? `class="${text}"` : ""}>`;
  }
}

/** Keeps the lines. */
export class PageLines {
  count = 0;
}
"""


def _told(written: dict[str, tuple[str, str]], suffix: str = "") -> tuple[dict[str, str], dict[str, str]]:
    return {said: ScriptProse(text, suffix).blanked for said, (text, _code) in written.items()}, {said: code for said, (_text, code) in written.items()}


with description("a script's prose") as self:
    with it("should hold a regular expression, whatever it matches"):
        told, code = _told(_REGULAR_EXPRESSIONS)
        expect(told).to(equal(code))

    with it("should hold no division"):
        told, code = _told(_DIVISIONS)
        expect(told).to(equal(code))

    with it("should hold the words of a template string, and not the code it holds"):
        told, code = _told(_TEMPLATES)
        expect(told).to(equal(code))

    with it("should hold the words between the tags of a script that writes elements"):
        told, code = _told(_ELEMENTS, ".tsx")
        expect(told).to(equal(code))

    with it("should hold no code that only looks like an element"):
        told, code = _told(_NO_ELEMENTS, ".tsx")
        expect(told).to(equal(code))

    with it("should be taken out by its kind, every line kept"):
        expect(ScriptProse("a; // it's\nb = 'it // is';").without("comment")).to(equal("a;        \nb = 'it // is';"))

    with context("that holds quotes and brackets above a class"):
        with it("should hide the class from no reader of the code"):
            model = TypeScriptCleanEngineeringModel().parse(_PAGE)
            expect([[each.name for each in model.modules[0].classes], "class PageLines {" in CodeText(_PAGE).code, "class PageLines {" in CodeNames(_PAGE.splitlines(keepends=True), "page.ts", Path()).code, unclosed_bracket(_PAGE.splitlines())]).to(equal([["Escaped", "PageLines"], True, True, 0]))
