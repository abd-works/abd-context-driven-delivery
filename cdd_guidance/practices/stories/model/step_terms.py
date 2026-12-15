"""StepTerms. The words of a step with the marks they carry: the domain terms it links to a model's headings and the
actor it names in bold, each written or taken out without typing the step again."""

from __future__ import annotations

import re

from harness.graph.node_links import LinkText

_BOLD = re.compile(r"\*\*(.+?)\*\*")
# What a term is not looked for in: a link, words in code marks, such as a file's name, and the column of its row an
# outline's step names, ``<kind>`` or ``{kind}``.
_MARKED = re.compile(r"\+\+\[[^\]]*\]\([^)]*\)\+\+|\[[^\]]*\]\([^)]*\)|`[^`]*`|<[^<>]*>|\{[^{}]*\}")


class TermNotInStep(ValueError):
    """An edit of a step names a term or an actor its words do not say, or a link they do not hold."""


class StepTerms:
    """*StepTerms* are the words of a step, as its line writes them; each edit answers the words it leaves."""

    def __init__(self, words: str) -> None:
        self.words = words

    def with_actor(self, actor: str) -> str:
        """Its words naming actor: in place of the bold term it names one by, else with actor in bold where the words say
        it first; with no actor in bold when actor is empty."""
        found = _BOLD.search(self.words)
        if found is not None:
            named = f"**{actor}**" if actor else found.group(1)
            return f"{self.words[:found.start()]}{named}{self.words[found.end():]}"
        if not actor:
            return self.words
        at = self._said_at(actor)
        if at is None:
            raise TermNotInStep(f"its words name no actor in bold and do not say {actor}: say it in the step first (step.rename)")
        last = at + len(actor)
        return f"{self.words[:at]}**{self.words[at:last]}**{self.words[last:]}"

    def linked(self, term: str, target: str) -> str:
        """Its words with term, where they say it first outside a link (``_said_at``), underlined and linked to target; as they are when
        they link target already."""
        if f"]({target})" in self.words:
            return self.words
        at = self._said_at(term)
        if at is None:
            raise TermNotInStep(f"its words do not say {term} outside a link, code marks and a column's name: give the words they say, as [words](#path)")
        first, last = at, at + len(term)
        said = self.words[first:last]
        # The marks already around the term underline it; the link is written with its own.
        if self.words[first - 2:first] == "++" and self.words[last:last + 2] == "++":
            first, last = first - 2, last + 2
        return f"{self.words[:first]}++[{said}]({target})++{self.words[last:]}"

    def unlinked(self, target: str) -> str:
        """Its words with each link to target taken off the words it links."""
        link = re.compile(rf"(?P<marks>\+\+)?\[(?P<words>[^\]]+)\]\({re.escape(target)}\)(?(marks)\+\+)")
        if link.search(self.words) is None:
            raise TermNotInStep(f"its words hold no link to {target}")
        return link.sub(lambda found: found.group("words"), self.words)

    def relinked(self, old: str, new: str, named: LinkText) -> str:
        """Its words with the link to old leading to new, under the words named gives it when it gives any."""
        link = re.compile(rf"\[(?P<words>[^\]]+)\]\({re.escape(old)}\)")
        if link.search(self.words) is None:
            raise TermNotInStep(f"its words hold no link to {old}")
        return link.sub(lambda found: f"[{named.words or found.group('words')}]({new})", self.words)

    def _said_at(self, term: str) -> int | None:
        """Where its words first say term, as a whole word, outside a link, code marks and the name of a column; none when they
        do not."""
        within = [found.span() for found in _MARKED.finditer(self.words)]
        said = re.compile(rf"(?<!\w){re.escape(term)}(?!\w)", re.IGNORECASE)
        return next((found.start() for found in said.finditer(self.words) if not any(first <= found.start() < last for first, last in within)), None)
