"""The brand's named colours a ported component's script draws with: written by the render into each copied view and
page from the theme's tokens file and the practices' own colours, so the views share one set of named tokens rather
than each keeping its own copy of the brand's hex."""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Mapping

from cdd_guidance.practices.ux.model.claude_design.script_line import ScriptLine
from harness.guidance.practice_catalogue import PRACTICE_CATALOGUE

# A colour variable of the tokens file, `--accent-soft: #F2A07A;`: its name and its hex. A variable whose value is no
# hex colour, such as a spacing or an rgba(), names no colour a script draws with.
_COLOUR_VARIABLE = re.compile(r"--([a-z][a-z-]*)\s*:\s*(#[0-9A-Fa-f]{6})\s*;")
# The line of a component's script that holds the tokens, as the render writes it.
_TOKENS_LINE = re.compile(r"^const BRAND = .*;$", re.M)
# The page's own name for each practice, as its panes and the guidance panel name them, by the short name the practice
# declares (PracticeGuidance.SHORT_NAME) where the two differ.
_PAGE_NAMES = {"CE": "Clean Engineering"}


class BrandTokens(ScriptLine):
    """The tokens one component's script draws with: each colour variable of the theme's tokens file by its name in
    camel case, the engineering theme's value over the default one, since the canvas is drawn in the engineering
    (dark) theme; under ``light``, the default theme's value of each variable the engineering theme changes, such as
    the white of its surface; and each practice's own colour under ``practices``, by the name the page gives it."""

    def __init__(self, stylesheet: str, practice_colours: Mapping[str, str]) -> None:
        declared = [(self._camel(name), value.upper()) for name, value in _COLOUR_VARIABLE.findall(stylesheet)]
        self.colours = dict(declared)
        first = {}
        for name, value in declared:
            first.setdefault(name, value)
        self.light = {name: value for name, value in first.items() if value != self.colours[name]}
        self.practices = {_PAGE_NAMES.get(name, name): colour.upper() for name, colour in practice_colours.items() if colour}

    @classmethod
    def from_theme(cls, stylesheet: Path) -> "BrandTokens":
        """The tokens of the theme's tokens file at stylesheet, and the colour of each practice and supplement CDD
        ships, by its short name."""
        shipped = (*PRACTICE_CATALOGUE.practice_classes, *PRACTICE_CATALOGUE.supplement_classes)
        return cls(stylesheet.read_text(encoding="utf-8"), {practice.SHORT_NAME: practice.COLOUR for practice in shipped})

    def line(self) -> str:
        """The script line that holds the tokens: ``const BRAND = {...};``."""
        return "const BRAND = " + json.dumps({**self.colours, "light": self.light, "practices": self.practices}, ensure_ascii=False) + ";"

    def written_into(self, text: str) -> str:
        """text with its tokens line written from these tokens; text as it is when its script holds no tokens line."""
        return _TOKENS_LINE.sub(lambda _: self.line(), text, count=1)

    @staticmethod
    def _camel(name: str) -> str:
        head, *rest = name.split("-")
        return head + "".join(part.capitalize() for part in rest)
