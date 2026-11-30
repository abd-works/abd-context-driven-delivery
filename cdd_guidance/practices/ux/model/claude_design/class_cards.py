"""The class cards the story explorer's steps open: each domain term a scenario file links to its class in a model file
(``++[cart](../domain/domain-model.md#cart-entity)++``), with the section under that heading in the model file, which
the explorer shows in a class box docked below the story explorer when a reader clicks the term in a step. A card holds
the class's language and its model apart, and the other classes of its model file it names, so a reader opens an
associated class from inside the box as from a step."""

from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, Iterable, List, Optional

from cdd_guidance.practices.stories.model.markdown.links import DomainTermLinks
from cdd_guidance.practices.stories.model.markdown.markup import MarkdownStep, plain_words
from cdd_guidance.practices.stories.model.story_map import Step
from harness.markdown.markdown import MarkdownText, heading_anchor

# A model file a term's link can name a class in: domain-model.md, class-model.md, or any other *-model.md.
MODEL_FILE_SUFFIX = "-model.md"
# How a card shows a markdown rule (---) between a class's intro and its members.
RULE_MARK = "– – –"
_RULE = re.compile(r"^\s*-{3,}\s*$")
# A public member line, which opens a class's model when no rule does.
_MEMBER = re.compile(r"^\s*\+\s")
_HEADING_MARKS = re.compile(r"^\s*#+\s*")
# The line that opens a section of a model gathered by concept, at the start of a line: `// Lines`.
_CONCEPT_MARK = "//"
_TAB_AS_SPACES = "    "


@dataclass(frozen=True)
class ClassCard:
    """A class as its model file writes it: its heading, with « » around its stereotypes; its language, the lines under
    the heading above the first rule (its definition and the terms it owns); and its model, the rule and every line
    after it, up to the next heading as high or higher. A section with no rule starts its model at its first member
    line (``+ add(line)``), and one with neither is all language."""

    title: str
    language: str
    model: str
    links: Dict[str, str] = field(default_factory=dict)

    @classmethod
    def from_section(cls, lines: list[str]) -> "ClassCard":
        """The card of a section's lines, its heading first, as a reader says them (``plain_words``: no bold, italic or
        link marks): each rule shown as a short dashed line, tabs as spaces."""
        title = plain_words(_HEADING_MARKS.sub("", lines[0])).strip().replace("<<", "«").replace(">>", "»")
        body = lines[1:]
        rule = next((index for index, line in enumerate(body) if _RULE.match(line)), None)
        if rule is None:
            rule = next((index for index, line in enumerate(body) if _MEMBER.match(line)), len(body))
        language, model = body[:rule], body[rule:]
        return cls(title, _shown(language), _shown(model))

    @property
    def name(self) -> str:
        """The class's name: its title without its stereotypes."""
        return self.title.split("«", 1)[0].strip()

    def linking(self, others: Dict[str, "ClassCard"]) -> "ClassCard":
        """This card with the other classes of its model file it names as whole words, in any case, each spelling it
        writes with the key of that class's card, so the explorer draws them as terms that open their boxes."""
        names = {card.name.casefold(): key for key, card in others.items() if card.name and card.name != self.name}
        if not names:
            return self
        pattern = re.compile(r"(?<!\w)(" + "|".join(re.escape(name) for name in sorted(names, key=len, reverse=True)) + r")(?!\w)", re.IGNORECASE)
        found = {match.group(1): names[match.group(1).casefold()] for match in pattern.finditer(f"{self.language}\n{self.model}")}
        return ClassCard(self.title, self.language, self.model, found)

    @property
    def sections(self) -> List[Dict[str, object]]:
        """Its model as the box folds it: one section for each concept its `// concept` lines name, each member in it
        (``x``) with the lines set in under it (``d``); members before any concept, or in a model that names none, sit
        in a section with no name. The rules between properties and operations are left out."""
        sections: List[Dict[str, object]] = []
        for line in self.model.split("\n"):
            if not line.strip() or line.strip() == RULE_MARK:
                continue
            if line.startswith(_CONCEPT_MARK):
                sections.append({"n": line[len(_CONCEPT_MARK):].strip(), "m": []})
            elif line[:1].isspace() and sections and sections[-1]["m"]:
                _set_in(sections[-1]["m"][-1], line)
            else:
                _open_section(sections)["m"].append({"x": line, "d": ""})
        return sections

    def shown(self) -> Dict[str, object]:
        """The card as the explorer's data holds it."""
        return {"title": self.title, "language": self.language, "sections": self.sections, "links": dict(self.links)}


def _set_in(member: Dict[str, str], line: str) -> None:
    """Add line, set in under member, to the lines member's box unfolds to."""
    member["d"] = f"{member['d']}\n{line}" if member["d"] else line


def _open_section(sections: List[Dict[str, object]]) -> Dict[str, object]:
    """The section a member line goes into: the last one, or a section with no name when none is open yet."""
    if not sections:
        sections.append({"n": "", "m": []})
    return sections[-1]


def _shown(lines: List[str]) -> str:
    return "\n".join(RULE_MARK if _RULE.match(line) else plain_words(line).replace("\t", _TAB_AS_SPACES) for line in lines).strip("\n")


class ClassCards:
    """The class card each term the steps link opens, by the key the explorer names it with (the model file from the
    folder the steps name their files from, ``#`` and the heading's anchor), and the card of every other class its model
    file writes at the same heading level, so a class a box names opens its own box. A term linked to more than one class
    opens the one it is linked to most often. Each model file is read once."""

    def __init__(self, root: Optional[Path] = None) -> None:
        """Cards read from the model files the steps link, each step's file a path from root (the project's root)."""
        self.root = Path(root or ".").resolve()
        self._linked: Dict[str, Counter] = {}
        self._cards: Dict[str, ClassCard] = {}
        self._read_models: Dict[Path, Dict[str, ClassCard]] = {}

    def read(self, steps: Iterable[Step]) -> "ClassCards":
        """Take the terms each of steps links, as the line it was read from writes them; these cards."""
        for step in steps:
            self._read_step(step)
        return self

    def terms_in(self, text: str) -> Dict[str, str]:
        """Each linked term text names as a whole word, longest term first, with the key of the card it opens."""
        if not self._linked:
            return {}
        terms = sorted(self._linked, key=len, reverse=True)
        pattern = re.compile(r"(?<!\w)(?:" + "|".join(re.escape(term) for term in terms) + r")(?!\w)")
        return {found.group(0): self._card_key_of(found.group(0)) for found in pattern.finditer(text)}

    def shown(self) -> Dict[str, Dict[str, object]]:
        """Each card a term or a card opens, by its key, once, as the explorer's data holds them."""
        return {key: self._cards[key].shown() for key in sorted(self._cards)}

    def _card_key_of(self, term: str) -> str:
        return self._linked[term].most_common(1)[0][0]

    def _read_step(self, step: Step) -> None:
        line = step.line_as_read() if isinstance(step, MarkdownStep) else None
        if not line or step.source is None or not step.source.file:
            return
        folder = (self.root / step.source.file).parent
        for term, target in DomainTermLinks(line).targets().items():
            key = self.key_for(folder, target)
            if key:
                self._linked.setdefault(term.strip(), Counter())[key] += 1

    def key_for(self, folder: Path, target: str) -> str:
        """The key of the card a link to target opens from folder, reading its model file the first time; empty when
        target names no heading of a model file."""
        path, _, anchor = target.partition("#")
        if not anchor or not path.endswith(MODEL_FILE_SUFFIX):
            return ""
        model = (folder / path).resolve()
        key = f"{self._named(model)}#{anchor}"
        if model not in self._read_models:
            self._read_models[model] = self._cards_of(model, anchor)
            self._cards.update(self._read_models[model])
        return key if key in self._cards else ""

    def _cards_of(self, model: Path, anchor: str) -> Dict[str, ClassCard]:
        """The card of every heading of model at the level of the heading anchor names, each linking the others it
        names; none when model is no file or holds no such heading."""
        if not model.is_file():
            return {}
        text = model.read_text(encoding="utf-8")
        document = MarkdownText(text)
        headings = document.headings()
        level = next((found[2] for found in headings if heading_anchor(found[3]) == anchor), None)
        if level is None:
            return {}
        lines = text.splitlines()
        cards: Dict[str, ClassCard] = {}
        for found in headings:
            if found[2] != level:
                continue
            section = document.anchored_lines(heading_anchor(found[3]))
            if section is not None:
                cards[f"{self._named(model)}#{heading_anchor(found[3])}"] = ClassCard.from_section(lines[section[0] - 1:section[1]])
        return {key: card.linking(cards) for key, card in cards.items()}

    def _named(self, model: Path) -> str:
        """model as a path from the root, or whole when it sits outside it."""
        try:
            return model.relative_to(self.root).as_posix()
        except ValueError:
            return model.as_posix()
