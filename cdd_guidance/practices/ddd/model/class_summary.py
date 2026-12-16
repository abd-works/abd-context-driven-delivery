"""ClassSummary — what a domain class's card says it is, read for the rules it states.

A class's summary is the description under its card's heading: a short story, then one bullet per responsibility, each
named in bold, and last the invariants of the whole class. The business rule that governs a responsibility is one
sentence in italics on the next line of its bullet, set in so it stays part of the bullet:

    - **Answers whether a [Plan](#plan) qualifies.**
      *A plan qualifies when the voucher's Discount covers every plan, or names that plan.*

    *A voucher always brings exactly one Discount.*

These lines are the class's invariants, written once, in the summary: the graph reads each rule under the
responsibility it governs (*Responsibility*), or under the class for one of the whole class, and DDD's node tools write
them here. A card that still lists its invariants under **Invariants** is read with them as rules of the whole class,
and written with them at the summary's end (``with_class_rules``)."""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from harness.annotations.name import Name

from cdd_guidance.practices.clean_engineering.model.ooad_node import OoadNode

# A responsibility bullet, its name in bold: `- **Answers whether a [Plan](#plan) qualifies.** The Voucher ...`.
_RESPONSIBILITY = re.compile(r"^[-*]\s+\*\*(?P<name>.+?)\*\*")
# A line in italics, one asterisk or underscore each side and none doubled: `*A cart holds at most one voucher.*`.
_ITALIC = re.compile(r"^(?:\*(?!\*)(?P<star>.*?\S)\*|_(?!_)(?P<under>.*?\S)_)$")
_LINK = re.compile(r"\[([^\]]*)\]\([^)]*\)")
# How far a rule line is set in under its bullet, so it stays part of the bullet: a soft line break.
RULE_INDENT = "  "


class ClassRuleNotFound(ValueError):
    """A rule asked for by a path the class's summary states none at, or given to a responsibility it has not; the
    refusal names what the summary holds."""

    def __init__(self, asked: str, held: list[str]) -> None:
        super().__init__(f"{asked} is not in the class's summary; it holds {', '.join(held) or 'none'}")
        self.asked = asked
        self.held = held


class ClassRuleNotWritten(ValueError):
    """A rule that cannot be written in the summary: empty, or one the place it is given to states already."""

    def __init__(self, text: str, why: str) -> None:
        super().__init__(f"{text!r} is no new rule: {why}")
        self.text = text


def plain_words(written: str) -> str:
    """written with each link reduced to its words and the stop or colon that closes a bold name taken off:
    `Answers whether a Plan qualifies` for `Answers whether a [Plan](#plan) qualifies.`"""
    return _LINK.sub(r"\1", written).strip().rstrip(".:").strip()


def italic_text(line: str) -> str | None:
    """The sentence a line writes in italics, none for any other line."""
    read = _ITALIC.match(line.strip())
    return (read["star"] or read["under"]).strip() if read is not None else None


class Responsibility(OoadNode):
    """One responsibility a class's summary names in bold, holding the business rules written under its bullet, each an
    *Invariant* node under it. It is named by its bold words, links reduced to their words, so its path is the class's
    and then those words: `ordering/voucher/voucher/answers-whether-a-plan-qualifies`."""

    _semantic_type_name = "Responsibility"

    def __init__(self, name: str, sequential_order: int = 0) -> None:
        super().__init__(name, sequential_order)

    def clone(self) -> "Responsibility":
        return type(self)(self.name, self.sequential_order)

    def update_self(self, source: OoadNode) -> None:
        assert isinstance(source, Responsibility)
        self.name = source.name
        self.sequential_order = source.sequential_order


@dataclass
class SummaryBullet:
    """A responsibility bullet as the summary writes it: its name, the lines it spans and the rules under it."""

    name: str
    start: int
    end: int
    rules: list[str] = field(default_factory=list)
    rule_lines: list[int] = field(default_factory=list)

    @property
    def local_name(self) -> str:
        return Name(self.name).kebab


class ClassSummary:
    """*ClassSummary* is a class's description as its card writes it, read for the rules it states: each responsibility
    bullet with the rules on the lines under it, and the rules of the whole class at its end. Each change answers the
    description written anew, every other line as it was."""

    def __init__(self, text: str) -> None:
        self._lines = text.splitlines()
        self.bullets = self._bullets()
        self.class_rule_lines = self._class_rule_lines()

    @property
    def text(self) -> str:
        return "\n".join(self._lines).strip("\n")

    @property
    def class_rules(self) -> list[str]:
        """The rules of the whole class, in order, from the summary's end."""
        return [italic_text(self._lines[at]) or "" for at in self.class_rule_lines]

    def _bullets(self) -> list[SummaryBullet]:
        bullets: list[SummaryBullet] = []
        for at, line in enumerate(self._lines):
            named = _RESPONSIBILITY.match(line)
            if named is not None:
                bullets.append(SummaryBullet(plain_words(named["name"]), at, at))
                continue
            if bullets and bullets[-1].end == at - 1 and line[:1].isspace() and line.strip():
                bullet = bullets[-1]
                bullet.end = at
                rule = italic_text(line)
                if rule is not None:
                    bullet.rules.append(rule)
                    bullet.rule_lines.append(at)
        return bullets

    def _class_rule_lines(self) -> list[int]:
        """The lines at the summary's end, after its last bullet, that write a rule of the whole class, each in
        italics at the start of a line; blank lines between them are allowed."""
        found: list[int] = []
        last_bullet = self.bullets[-1].end if self.bullets else -1
        for at in range(len(self._lines) - 1, last_bullet, -1):
            line = self._lines[at]
            if not line.strip():
                continue
            if line[:1].isspace() or italic_text(line) is None:
                break
            found.append(at)
        return list(reversed(found))

    def bullet_named(self, local_name: str) -> SummaryBullet | None:
        """The responsibility bullet whose name, as a path names it, is local_name."""
        return next((each for each in self.bullets if each.local_name == local_name), None)

    ## changes

    def with_responsibility(self, name: str, text: str = "") -> str:
        """The description with a responsibility bullet that names name in bold, and text after it, written after the
        bullets it has and the rules under them; above the rules of the whole class when it has none yet."""
        bold = " ".join(name.split()).strip("*_ ")
        if not bold:
            raise ClassRuleNotWritten(name, "a responsibility needs words to name it")
        if self.bullet_named(Name(plain_words(bold)).kebab) is not None:
            raise ClassRuleNotWritten(name, "the summary names that responsibility already")
        line = f"- **{bold}** {' '.join(text.split())}".rstrip()
        if self.bullets:
            place = self.bullets[-1].end + 1
            return self._written([*self._lines[:place], line, *self._lines[place:]])
        place = self.class_rule_lines[0] if self.class_rule_lines else len(self._lines)
        above = list(self._lines[:place])
        while above and not above[-1].strip():
            above.pop()
        below = [*([""] if self.class_rule_lines else []), *self._lines[place:]]
        return self._written([*above, *([""] if above else []), line, *below])

    def without_responsibility(self, local_name: str) -> str:
        """The description with the responsibility bullet whose name, as a path names it, is local_name taken off, with
        the rules under it."""
        bullet = self.bullet_named(local_name)
        if bullet is None:
            raise ClassRuleNotFound(f"the responsibility {local_name!r}", [each.local_name for each in self.bullets])
        return self._written([*self._lines[:bullet.start], *self._lines[bullet.end + 1:]])

    def with_rule(self, text: str, responsibility: str = "") -> str:
        """The description with text written as a rule: in italics on the next line of the responsibility bullet whose
        path's last name is responsibility, after the rules it has; at the summary's end when none is given."""
        written = " ".join(text.split()).strip("*_ ")
        if not written:
            raise ClassRuleNotWritten(text, "it is empty")
        if not responsibility:
            return self._with_class_rule(written)
        bullet = self.bullet_named(responsibility)
        if bullet is None:
            raise ClassRuleNotFound(f"the responsibility {responsibility!r}", [each.local_name for each in self.bullets])
        if written in bullet.rules:
            raise ClassRuleNotWritten(text, f"{bullet.name} states it already")
        place = (bullet.rule_lines[-1] if bullet.rule_lines else bullet.end) + 1
        return self._written([*self._lines[:place], f"{RULE_INDENT}*{written}*", *self._lines[place:]])

    def _with_class_rule(self, written: str) -> str:
        if written in self.class_rules:
            raise ClassRuleNotWritten(written, "the class states it already")
        if self.class_rule_lines:
            place = self.class_rule_lines[-1] + 1
            return self._written([*self._lines[:place], f"*{written}*", *self._lines[place:]])
        kept = list(self._lines)
        while kept and not kept[-1].strip():
            kept.pop()
        return self._written([*kept, *([""] if kept else []), f"*{written}*"])

    def with_class_rules(self, rules: list[str]) -> str:
        """The description with each of rules the class does not state yet written at the summary's end, in order: how
        a card that listed them under **Invariants** writes them now."""
        summary = self
        for rule in rules:
            if " ".join(rule.split()) not in summary.class_rules:
                summary = ClassSummary(summary._with_class_rule(" ".join(rule.split())))
        return summary.text

    def with_rule_reworded(self, at: tuple[str, str], text: str) -> str:
        """The description with the rule at (its responsibility's local name, empty for the whole class, and its own)
        written as text, in its place."""
        line = self._rule_line(at)
        written = " ".join(text.split()).strip("*_ ")
        if not written:
            raise ClassRuleNotWritten(text, "it is empty")
        indent = self._lines[line][: len(self._lines[line]) - len(self._lines[line].lstrip())]
        return self._written([*self._lines[:line], f"{indent}*{written}*", *self._lines[line + 1:]])

    def without_rule(self, at: tuple[str, str]) -> str:
        """The description with the rule at taken off, and the blank line above it too when it was the last rule of the
        whole class."""
        line = self._rule_line(at)
        lines = [*self._lines[:line], *self._lines[line + 1:]]
        if not at[0] and self.class_rule_lines == [line]:
            while lines and not lines[-1].strip():
                lines.pop()
        return self._written(lines)

    def _rule_line(self, at: tuple[str, str]) -> int:
        """The line of the rule at, a responsibility's local name (empty for the whole class) and the rule's own."""
        owner, rule = at
        if not owner:
            held = dict(zip((Name(each).kebab for each in self.class_rules), self.class_rule_lines))
        else:
            bullet = self.bullet_named(owner)
            if bullet is None:
                raise ClassRuleNotFound(f"the responsibility {owner!r}", [each.local_name for each in self.bullets])
            held = dict(zip((Name(each).kebab for each in bullet.rules), bullet.rule_lines))
        if rule not in held:
            raise ClassRuleNotFound(f"the rule {rule!r}", list(held))
        return held[rule]

    @staticmethod
    def _written(lines: list[str]) -> str:
        return "\n".join(lines).strip("\n")
