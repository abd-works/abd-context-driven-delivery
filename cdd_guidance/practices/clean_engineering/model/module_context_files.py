"""The module card (`.context/module-context.md`) of a code folder, and the facts its text gives the graph."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Dict, List
from harness.graph.file_lines import text_at

_MODULES_HEADING = re.compile(r"^\s*#{1,6}\s+Modules\b", re.MULTILINE | re.IGNORECASE)
_SIX_DASHES = re.compile(r"^------\s*$", re.MULTILINE)
_SOURCES = re.compile(r"^\s*\*\*Sources\s*/\s*context:\*\*", re.MULTILINE | re.IGNORECASE)
_LIVE_INSTANCE = re.compile(r"Live instance:", re.IGNORECASE)
_MODEL_BLOCKS = (
    (_SIX_DASHES, "typed `------` member dump"),
    (_SOURCES, "**Sources / context** that lists this folder's own files"),
    (_LIVE_INSTANCE, "'Live instance:' name inventory"),
)
# The name of a folder's module card, in its `.context`.
CARD_NAME = "module-context.md"
# The heading a module card opens with, its words naming the module: `# src/ordering`.
_CARD_HEADING = re.compile(r"(?m)^#[ \t]+(.+?)[ \t]*$")
# A stereotype a card's heading gives its module after its name: `<<Bounded Context>>`.
_MARK = re.compile(r"<<\s*([^>]+?)\s*>>")
# `- **Seam (terms):** Cart, Order`: the public names other modules use.
_SEAM = re.compile(r"\*\*Seam(?:\s*\(terms\))?:\*\*", re.IGNORECASE)
# A `## Constraint` heading, or a `**Constraint:**` line: what callers must or must not do.
_CONSTRAINT = re.compile(r"^\s*#{1,6}\s+Constraints?\b|\*\*Constraints?:\*\*", re.MULTILINE | re.IGNORECASE)
# `*is a type of*`: an inheritance line a modules-fidelity card writes in prose.
_IS_A = re.compile(r"\*is a type of\*", re.I)
# `## Child : Parent`: a heading that writes a class with its base.
_CHILD_PARENT = re.compile(r"^\s*#{1,6}\s+\S.+\s+:\s+\S", re.MULTILINE)
# A section heading a public source file's documentation gives its internal design.
_INTERNAL_MARKDOWN = re.compile(r"^##\s+Internal\b", re.MULTILINE | re.IGNORECASE)
# An HTML comment, such as the guidance a card copied from the template keeps: it is no part of what the card says.
_COMMENT = re.compile(r"<!--.*?-->", re.DOTALL)


def listed_terms(raw: str) -> List[str]:
    """The terms a bullet lists, separated by commas or semicolons, without their backticks and bold; none for
    `*(none)*`."""
    text = re.sub(r"^\*\(?none\)?\*$", "", raw.strip(), flags=re.IGNORECASE).strip()
    if text.lower() in {"*(none)*", "(none)", "none", "-"}:
        return []
    found = (re.sub(r"^\*\*?|\*\*?$", "", part.strip().strip("`").strip()).strip() for part in re.split(r"[,;]", text))
    return [term for term in found if term]


class ModuleMeta:
    """<<Value Object>> The Purpose, Seam, Dependencies and Constraint bullets of a modules-fidelity block, and the prose
    left beside them."""

    PURPOSE = re.compile(r"^-?\s*\*\*Purpose:\*\*\s*(.+)$", re.IGNORECASE)
    SEAM = re.compile(r"^-?\s*\*\*Seam(?:\s*\(terms\))?:\*\*\s*(.+)$", re.IGNORECASE)
    DEPENDENCIES = re.compile(r"^-?\s*\*\*Dependencies(?:\s*\(one-way\))?:\*\*\s*(.+)$", re.IGNORECASE)
    CONSTRAINT = re.compile(r"^-?\s*\*\*Constraints?:\*\*\s*(.+)$", re.IGNORECASE)
    # Lines that frame the bullets and say nothing of the module: a build order, a nested module's or the block's heading.
    _FRAMING = re.compile(r"^-?\s*\*\*Build order:\*\*|^###\s+Module\s+|^##\s+Modules fidelity", re.IGNORECASE)

    def __init__(self, text: str) -> None:
        self.purpose = ""
        # What the Seam bullet says, word for word, and the terms it lists.
        self.seam = ""
        self.seam_terms: List[str] = []
        self.dependencies: List[str] = []
        self.constraint = ""
        leftover: List[str] = []
        for line in text.splitlines():
            if not self._take_bullet(line.strip()):
                leftover.append(line)
        self.leftover = "\n".join(leftover).strip()
        # The prose beside a Purpose bullet is the card's language; with no bullet the prose is the purpose itself.
        self.language = self.leftover if self.purpose else ""
        # A nested "### Module `path`" block often puts its purpose only in its prose.
        prose = [line.strip() for line in self.leftover.splitlines() if line.strip() and not line.strip().startswith("- **")]
        self.purpose = self.purpose or (prose[0] if prose else "")

    @classmethod
    def writes_fact(cls, line: str) -> bool:
        """True for a line that is one of the bullets, or frames them."""
        return any(pattern.match(line.strip()) for pattern in (cls.PURPOSE, cls.SEAM, cls.DEPENDENCIES, cls.CONSTRAINT, cls._FRAMING))

    def _take_bullet(self, stripped: str) -> bool:
        """Keep the bullet this line is; true when the line is a bullet or framing, false for prose."""
        purpose, seam, dependencies, constraint = (
            pattern.match(stripped) for pattern in (self.PURPOSE, self.SEAM, self.DEPENDENCIES, self.CONSTRAINT)
        )
        if purpose:
            self.purpose = purpose.group(1).strip()
        elif seam:
            self.seam = seam.group(1).strip()
            self.seam_terms = listed_terms(self.seam)
        elif dependencies:
            self.dependencies = listed_terms(dependencies.group(1))
        elif constraint:
            self.constraint = constraint.group(1).strip()
        return bool(purpose or seam or dependencies or constraint or self._FRAMING.match(stripped))


class ModuleContext:
    """The module card of one code folder. It reads its card once, the first time it is asked, and answers every
    question about the card from that text, or from text when given, the card as an edit leaves it."""

    def __init__(self, folder: Path, text: str | None = None) -> None:
        self.folder = folder
        # The folder's module card: `module-context.md` in its `.context`.
        self.path = folder / ".context" / CARD_NAME
        self._text: str | None = None if text is None else _COMMENT.sub("", text)

    def exists(self) -> bool:
        return self.path.is_file()

    def read(self) -> str:
        """The card's text, without the comments it carries, which say how to write a card and are not what this one
        says; empty when the folder has no card."""
        if self._text is None:
            self._text = _COMMENT.sub("", text_at(self.path)) if self.exists() else ""
        return self._text

    @property
    def name(self) -> str:
        """The module's name as its card writes it: the last part of the path its `#` heading names, such as `ordering`
        for `# src/ordering`; empty for a card with no such heading. A person who changes it on the card by
        hand leaves the folder its name, so the two can differ until ``module.rename`` gives both one."""
        heading = _CARD_HEADING.search(self.read())
        return _MARK.sub("", heading.group(1)).strip().strip("`").rstrip("/").rsplit("/", 1)[-1].strip() if heading else ""

    @property
    def stereotypes(self) -> List[str]:
        """The stereotypes its card's `#` heading gives the module after its name, such as `Bounded Context` for
        `# src/ordering <<Bounded Context>>`; none for a card that gives none."""
        heading = _CARD_HEADING.search(self.read())
        return [each.strip() for each in _MARK.findall(heading.group(1))] if heading else []

    @property
    def line_count(self) -> int:
        """How many lines the card is written on, which is the module's place in the markdown format."""
        return len(text_at(self.path).splitlines()) if self.exists() else 0

    def bullets(self) -> ModuleMeta:
        """What the card's Purpose, Seam, and Dependencies bullets say."""
        return ModuleMeta(self.read())

    def has_modules_heading(self) -> bool:
        """True when the card has a `Modules` heading; the opening lines of each card already say what it is."""
        return bool(_MODULES_HEADING.search(self.read()))

    def names_seam(self) -> bool:
        """True when the card names the module's seam, `**Seam (terms):**`."""
        return bool(_SEAM.search(self.read()))

    def names_constraint(self) -> bool:
        """True when the card says what callers must or must not do: a `Constraint` heading or line."""
        return bool(_CONSTRAINT.search(self.read()))

    def says_is_a_type_of(self) -> bool:
        """True when the card writes inheritance in prose, `*is a type of*`."""
        return bool(_IS_A.search(self.read()))

    def writes_child_parent_headings(self) -> bool:
        """True when a heading of the card writes a class with its base, `## Child : Parent`."""
        return bool(_CHILD_PARENT.search(self.read()))

    def model_blocks(self) -> List[str]:
        """Model-fidelity detail written into a modules-fidelity card, one description per kind found."""
        content = self.read()
        return [
            f"Module '{self.folder.name}' module-context has {detail}"
            for pattern, detail in _MODEL_BLOCKS
            if pattern.search(content)
        ]

    def folder_facts(self) -> Dict[str, object]:
        """The facts the folder's context files give the graph, each read from the card once: whether it has a module
        card and a bounded context, and what its card says, the seam terms and dependencies it names among them."""
        bullets = self.bullets()
        return {
            "has_module_context": self.exists(),
            "card_purpose": bullets.purpose,
            "card_seam_terms": bullets.seam_terms,
            "card_dependencies": bullets.dependencies,
            "stereotypes": self.stereotypes,
            "has_bounded_context": (self.folder / ".context" / "bounded-context.md").is_file(),
            "modules_heading": self.has_modules_heading(),
            "names_seam": self.names_seam(),
            "names_constraint": self.names_constraint(),
            "model_blocks": self.model_blocks(),
            "is_a_in_context": self.says_is_a_type_of(),
            "child_parent_in_context": self.writes_child_parent_headings(),
        }


def internal_notes_in(documentation: str) -> str:
    """Whether a source file's doc strings and comments carry internal design notes: 'heading' for an internal-design
    section heading, 'mixed' for internal notes inline, else ''."""
    if _INTERNAL_MARKDOWN.search(documentation):
        return "heading"
    return "mixed" if "## Internal" in documentation or "_ holds " in documentation else ""


class PublicSources:
    """<<Value Object>> The public source files of a folder, each by the internal design notes its documentation
    carries (``internal_notes_in``)."""

    def __init__(self, notes: List[str]) -> None:
        self._notes = notes

    @property
    def count(self) -> int:
        return len(self._notes)

    def internal_notes(self) -> str:
        """The notes the folder's files carry: 'heading' when one writes a heading, 'mixed' when one writes them inline,
        else ''."""
        return next((kind for kind in ("heading", "mixed") if kind in self._notes), "")
