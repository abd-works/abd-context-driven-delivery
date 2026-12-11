"""The options of a ported component's enum props, written by the render (``EnumProps``): each value the screens drawn
with it hand that prop, and the keys of each table of the component that scripts its values, so the list in the
component's data-props never goes stale when a scenario names a new act (card 1c5dc90f214d)."""

import json
import re
import sys
from pathlib import Path

from expects import equal, expect
from mamba import context, description, it

_REPO = Path(__file__).resolve().parents[5]
if str(_REPO) not in sys.path:
    sys.path.insert(0, str(_REPO))

from cdd_guidance.practices.ux.model.claude_design.enum_props import EnumProps  # noqa: E402


def _component(props: dict, script: str = "") -> str:
    return (f"<x-dc></x-dc>\n<script type=\"text/x-dc\" data-dc-script data-props='{json.dumps(props)}'>\n{script}\n"
            "class Component extends DCLogic {}\n</script>\n")


def _props(text: str) -> dict:
    return json.loads(re.search(r"data-props='([^']*)'", text).group(1).replace("&#39;", "'").replace("&amp;", "&"))


_TABLES = """const ACTS = {
  // the When of a scenario
  'open-board': s => s,
  close_board: s => s,
};
const STEP_ACTIONS = {"widen-board": [["reset"]], "open-board": []};"""


with description("the enum props of a ported component"):
    with context("declaring an enum whose values no table scripts"):
        with it("should list each value the screens hand it beside those it declares, sorted, once each"):
            text = _component({"scenario": {"editor": None}, "act": {"editor": "enum", "options": ["open-board"]}})
            filled = EnumProps(text).filled([{"act": "widen-board"}, {"act": "open-board"}, {"page": "plans"}, None])
            expect(_props(filled)["act"]).to(equal({"editor": "enum", "options": ["open-board", "widen-board"]}))

        with it("should leave every other prop as it is"):
            text = _component({"scenario": {"editor": None}, "act": {"editor": "enum", "options": []}})
            expect(_props(EnumProps(text).filled([{"act": "x"}]))["scenario"]).to(equal({"editor": None}))

    with context("declaring an enum scripted in tables of the component"):
        with it("should list the tables' keys and the values the screens hand it, dropping a declared value neither holds"):
            text = _component({"act": {"editor": "enum", "options": ["gone-act"], "scripted_in": ["ACTS", "STEP_ACTIONS"]}}, _TABLES)
            filled = EnumProps(text).filled([{"act": "named-only-in-ux-json"}])
            expect(_props(filled)["act"]["options"]).to(equal(["close_board", "named-only-in-ux-json", "open-board", "widen-board"]))

        with it("should keep naming the tables"):
            text = _component({"act": {"editor": "enum", "options": [], "scripted_in": ["ACTS"]}}, _TABLES)
            expect(_props(EnumProps(text).filled([]))["act"]["scripted_in"]).to(equal(["ACTS"]))

    with context("declaring no enum"):
        with it("should leave the component's text as it is"):
            text = _component({"scenario": {"editor": None}})
            expect(EnumProps(text).filled([{"act": "x"}])).to(equal(text))

    with context("declaring no props"):
        with it("should leave the component's text as it is"):
            expect(EnumProps("<x-dc></x-dc>").filled([{"act": "x"}])).to(equal("<x-dc></x-dc>"))

    with context("whose value holds a quote the attribute is written in"):
        with it("should write it so the attribute still reads"):
            text = _component({"act": {"editor": "enum", "options": []}})
            expect(_props(EnumProps(text).filled([{"act": "the Person's act"}]))["act"]["options"]).to(equal(["the Person's act"]))
