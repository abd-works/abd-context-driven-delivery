"""Spec support: each practice's templates read through its own graph rules, and each checked rule's example pair.

A template is what an author copies, so a template its own fidelity's rule fails teaches the shape the rule rejects,
and every file written from it is then reported. *TemplateCheck* places each template where its fidelity declares its
files, beside the practice's other markdown templates, reads the folder as a live load reads a working copy, and
answers what the graph rules report on it. *RuleExamples* answers, for one practice, which checked graph rules have no
failing and repaired example in the practice's ``rules/rule_examples.py`` (``EXAMPLE_PAIRS``), and which pairs fail.
"""

from __future__ import annotations

import importlib
import re
from typing import TYPE_CHECKING, Callable

from harness.annotations.name import Name
from harness.graph.rule_fixture import RuleFixture
from harness.graph.saved_graph import SavedGraph
from harness.markdown.format import Format
from harness.markdown.markdown import Markdown, MarkdownScope

if TYPE_CHECKING:
    from harness.guidance.guidance import FidelityGuidance, PracticeGuidance

# The name every named part of a declared path takes in a template's fixture, such as a module's folder, but those below.
_EXAMPLE_NAME = "example-cart"
# The names the story map template gives its first epic, sub-epic and story, which the parts of a story file's declared
# path take, so a scenarios file or story test placed by them sits at that story's path on the template's map, as a
# story file is joined to its story by its folders alone. Each part is written in kebab case, and in snake case where
# the part's name asks for it (``{story_snake}``).
_STORY_PARTS = {"epic": "Epic Verb–Noun", "sub-epic": "First Sub-Epic Verb–Noun", "sub_epic": "First Sub-Epic Verb–Noun",
                "story": "Story Verb–Noun"}
_DECLARED_PART = re.compile(r"\{([^{}/]+)\}")
# A line of a template that writes several files, naming the path of the file the lines after it write.
_FILE_MARK = re.compile(r"^(?://|#) FILE \d+: (\S+)", re.M)
# The format groups whose templates are text a practice's graph reading reads.
_READ_GROUPS = ("markdown", "code")
_MARKDOWN = "markdown"
# The fact a node read at a folder keeps for the file in that folder its text comes from, such as Clean Engineering's
# Module and its module card: the node is read from that file though it sits at the folder.
_DESCRIBED_IN = "described_in"
# The fact a story keeps for each file and line its heading is written at, such as its story test in code.
_HEADED_IN = "headed_in"
# A marker for a value the practice's code holds, named with a dot: ``{{child_band.sub_epic}}``.
_VALUE_MARKER = re.compile(r"\{\{\w+\.[\w.]+\}\}")
# How templates write a placeholder: ``{{Name}}``, `` `<name>` `` and ``{Name}``, each holding words on one line.
_PLACEHOLDERS = (
    re.compile(r"\{\{([^{}\n]+)\}\}"),
    re.compile(r"`<([^<>`\n]+)>`"),
    re.compile(r"\{([A-Za-z][^{}\n:;=\"'()]*)\}"),
)


class TemplateCheck:
    """One practice's templates through its own graph rules, each read where its fidelity declares its files."""

    def __init__(self, practice: PracticeGuidance) -> None:
        self._practice = practice

    def findings(self) -> dict[str, list[str]]:
        """What the practice's graph rules report on each template that fails one, by ``fidelity format``: each as its
        rule and what it said. A template no rule reports on is left out."""
        read = {name: self._read(fidelity, format) for name, fidelity, format in self._templates()}
        return {name: found for name, (nodes, found) in read.items() if found}

    def unread(self) -> list[str]:
        """The templates the practice reads no node from, by ``fidelity format``: no rule ran on them, so they are
        neither passed nor failed."""
        return [name for name, fidelity, format in self._templates() if not self._read(fidelity, format)[0]]

    def unfilled_markers(self) -> list[str]:
        """The markers for a value the practice's code holds (``{{child_band.sub_epic}}``) that its document or a
        template still carries once read: a marker whose name the practice hands no value for, such as a misspelt one,
        which an author would be handed as written."""
        read = [self._practice.document.text, *(self._raw(fidelity, format) for _name, fidelity, format in self._templates())]
        return sorted({marker for text in read for marker in _VALUE_MARKER.findall(text)})

    def checked(self) -> list[str]:
        """Every template there is to check, by ``fidelity format``."""
        return [name for name, _fidelity, _format in self._templates()]

    def _templates(self) -> list[tuple[str, FidelityGuidance, Format]]:
        """Each fidelity's template in each format it declares a file of, that has text."""
        found = []
        for fidelity in self._practice.fidelities:
            for label in fidelity.outputs:
                format = Format(label)
                if format.is_offered and format.group in _READ_GROUPS and self._placed(fidelity, format) and self._text(fidelity, format).strip():
                    found.append((f"{fidelity.slug} {format.name}", fidelity, format))
        return found

    def _read(self, fidelity: FidelityGuidance, format: Format) -> tuple[int, list[str]]:
        """How many nodes the practice reads from the template, and what its rules report on it: on a node read from it,
        or on a story it heads that stands on the story map's line (``headed_in``), such as a story test's imports
        reported on its story. A rule that runs over
        the whole working copy, such as one asking whether anything uses a class, judges how the files of a whole design
        use one another; a template read in a folder of its own is one file of a design, whose classes nothing else is
        written to use, so what such a rule finds there says nothing about the template and is left out."""
        beside = {
            self._placed(other, Format(_MARKDOWN)): self._text(other, Format(_MARKDOWN))
            for other in self._practice.fidelities
            if other is not fidelity and self._placed(other, Format(_MARKDOWN)) and self._text(other, Format(_MARKDOWN)).strip()
        }
        read = [self._read_alone(beside, own, text) for own, text in self._files(fidelity, format).items()]
        return sum(nodes for nodes, _found in read), sorted(found for _nodes, each in read for found in each)

    def _read_alone(self, beside: dict[str, str], own: str, text: str) -> tuple[int, list[str]]:
        """How many nodes the practice reads from own, one file a template writes, read beside the practice's other
        markdown templates, and what its rules report on it."""
        fixture = RuleFixture(type(self._practice), {**beside, own: text})
        saved = SavedGraph.from_graph(fixture.practice.reading.graph).practices[self._practice.key]
        nodes = [node for node in saved.nodes if own in (node.file, node.facts.get(_DESCRIBED_IN))]
        at = {own, *(node.file for node in nodes)}
        headed = {node.node_id for node in saved.nodes if any(file == own for file, _line in node.facts.get(_HEADED_IN) or [])}
        found = [f"{violation.rule}: {violation.message}" for violation in saved.violations
                 if (violation.location in at or violation.node_id in headed) and not violation.runs_over_all]
        return len(nodes), found

    def _files(self, fidelity: FidelityGuidance, format: Format) -> dict[str, str]:
        """The template as the files an author writes from it, each at its path: a template that writes several files
        marks each with its path on a line of its own (``// FILE 2: story_tests/{epic}/{sub-epic}/{sub_epic_slug}.story.shared.ts``),
        and each is placed at that path, the lines above the first going with it; any other template is one file,
        placed where its fidelity declares its files. Each file is read on its own, in the tier its own name gives it:
        such a template offers ways to write a story, a story test of its own or a sub-epic's shared scenarios replayed
        by each tier, which an author picks among, so read together they would write each story twice."""
        raw = self._raw(fidelity, format)
        marks = list(_FILE_MARK.finditer(raw))
        if not marks:
            return {self._placed(fidelity, format): self._filled(raw)}
        files: dict[str, str] = {}
        for index, mark in enumerate(marks):
            start = 0 if index == 0 else mark.start()
            end = marks[index + 1].start() if index + 1 < len(marks) else len(raw)
            path = _DECLARED_PART.sub(self._part_name, mark.group(1))
            files[path] = files.get(path, "") + self._filled(raw[start:end])
        return files

    def _text(self, fidelity: FidelityGuidance, format: Format) -> str:
        """The fidelity's template in format with its placeholders filled in; nothing when it has none in that format."""
        return self._filled(self._raw(fidelity, format))

    def _raw(self, fidelity: FidelityGuidance, format: Format) -> str:
        """The fidelity's template in format, as an author is handed it; nothing when it has none in that format."""
        located = Markdown.from_label(fidelity, "templates", MarkdownScope.of(fidelity).at(format.name))
        path = located.location.path
        return located.extract() if path is not None and path.suffix == format.extension else ""

    def _filled(self, template: str) -> str:
        """template with each placeholder written as the words it holds, as an author fills it in: ``{{Root}}``,
        ``{DomainEntity}`` and `` `<ConceptA>` `` become ``Root``, ``DomainEntity`` and ``ConceptA``. A placeholder's
        own braces are no name a reader can resolve, so left in they fail rules the filled file would pass."""
        for placeholder in _PLACEHOLDERS:
            template = placeholder.sub(lambda found: found.group(1), template)
        return template

    def _placed(self, fidelity: FidelityGuidance, format: Format) -> str:
        """Where the fidelity declares its file in format, each named part filled with the example's name; nothing for
        a format it declares no single file of."""
        declared = fidelity.outputs.get(format.name)
        first = declared if isinstance(declared, str) else (declared[0] if declared else "")
        if not first or first.endswith("/"):
            return ""
        return _DECLARED_PART.sub(self._part_name, first).replace("**/", "").replace("*", _EXAMPLE_NAME.replace("-", "_"))

    def _part_name(self, part: re.Match) -> str:
        """The folder or file name a named part of a declared path takes: the story map template's name for a story
        file's epic, sub-epic or story (``{sub_epic_slug}`` is the sub-epic's), else the example's name, in snake case
        when the part's name says snake."""
        named = part.group(1)
        words = next((name for key, name in _STORY_PARTS.items() if named == key or named.startswith(f"{key}_")), _EXAMPLE_NAME)
        return Name(words).snake if "snake" in named else Name(words).kebab


class RuleExamples:
    """One practice's checked graph rules against the example pairs its ``rules/rule_examples.py`` holds
    (``EXAMPLE_PAIRS``: each rule's slug with what proves the rule flags its failing example and passes its repaired
    one)."""

    def __init__(self, practice_key: str) -> None:
        package = f"cdd_guidance.practices.{practice_key}.rules"
        self._rules: dict[str, object] = dict(importlib.import_module(package).BY_SLUG)
        self._pairs: dict[str, Callable[[], None]] = dict(getattr(importlib.import_module(f"{package}.rule_examples"), "EXAMPLE_PAIRS"))

    def without_a_pair(self) -> list[str]:
        """The checked rules that have no failing and repaired example."""
        return sorted(slug for slug in self._rules if slug not in self._pairs)

    def failing_pairs(self) -> list[str]:
        """Each pair that does not hold, with why: the rule passed its failing example, or flagged its repaired one."""
        failed = []
        for slug, proves in sorted(self._pairs.items()):
            try:
                proves()
            except AssertionError as failure:
                failed.append(f"{slug}: {failure}")
        return failed
