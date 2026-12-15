"""Sketch channel — the describe tree of a BDD sketch, in the heading notation of `templates/bdd-sketch.md`."""

from __future__ import annotations

import re

from cdd_guidance.practices.sketch_document.sketch_outline import SketchOutline
from cdd_guidance.practices.source_code import CallGraph, parse_arrow_line
from cdd_guidance.practices.bdd.model.bdd_model import BddModel
from cdd_guidance.practices.bdd.model.block_links import ALIGNS_WITH, SPECIFIES, links_written
from cdd_guidance.practices.bdd.model.nodes import Context, Description, Observation
from harness.guidance.guidance import SketchLens
from harness.guidance.practice_formats import Written

_FENCE = "```"
# A heading of the notation: its marks, then its name.
_HEADING = re.compile(r"^(#+)\s+(.*?)\s*$")
# `###` opens a subject, one level under the section's `##` heading; each state nested in it adds one `#`.
_SUBJECT_DEPTH = 3


class SketchBddModel(BddModel):
    """Reads the BDD section of a sketch, headings for subjects and states above fenced observations, and writes a
    describe tree in that notation."""

    # The BDD section of a sketch, opened by either of its headings; the practice holds this lens.
    lens = SketchLens(("bdd:", "behavior driven development:"))

    def parse(self, text: str, file: str = "") -> BddModel:
        """The describe tree of the sketch's BDD section, each node at the line of text that writes it (``numbered_read``)."""
        return self.numbered_read(text, 1)

    def numbered_read(self, text: str, numbered_from: int) -> BddModel:
        """The describe tree of the sketch's BDD section, each node at the line of its file that writes it, text's first
        line numbered numbered_from: a subject one heading level under the section's heading. A sketch with no BDD
        section is a section of its own when it opens no other practice's, its subjects at its shallowest heading."""
        lines = text.splitlines()
        self.descriptions = []
        opening = next(((number, depth) for number, depth, title in _headings(lines) if self.lens.opens(title)), None)
        if opening is not None:
            number, depth = opening
            end = next((other - 1 for other, other_depth, _ in _headings(lines) if other > number and other_depth <= depth), len(lines))
            return self.tree_read(lines, depth + 1, number + 1, end, numbered_from)
        if not SketchOutline(text).body_for(self.lens).strip():
            return self
        depths = [depth for _, depth, _ in _headings(lines)]
        return self.tree_read(lines, min(depths) if depths else _SUBJECT_DEPTH, 1, len(lines), numbered_from)

    def tree_read(self, lines: list[str], subject_depth: int, first: int, last: int, numbered_from: int = 1) -> BddModel:
        """The describe tree lines first to last write, a subject at each heading of subject_depth and a state one
        level deeper for each level under it, each node at the line of its file that writes it, lines' first numbered
        numbered_from (*_HeadingReader*)."""
        _HeadingReader(self, subject_depth).read(lines, first, last, numbered_from)
        return self

    def render(self, canonical: BddModel, written: Written = Written()) -> str:
        """The spec as the BDD section of a sketch: the fidelity it holds, the section's heading, then each subject. Refused
        for a finished spec, whose test bodies a sketch loses."""
        canonical.refuse_losing_bodies()
        realized = any(self._is_realized(node) for node in canonical.behavior_nodes() if isinstance(node, Observation))
        blocks = [f"Fidelity: {'realization' if realized else 'behavior'}", f"## {self.lens.titles[-1]}"]
        for description in canonical.descriptions:
            blocks.extend(self.heading_blocks(description, _SUBJECT_DEPTH))
        return "\n\n".join(blocks) + "\n"

    def heading_blocks(self, block: Description | Context, depth: int) -> list[str]:
        """The block's heading, its observations in fences, then each state nested in it one heading deeper. A heading
        holds its own observations above its nested headings, since whatever follows a heading belongs to it."""
        blocks = [f"{'#' * depth} {block.name}", *links_written(block), *self._fences(list(block.observations))]
        for nested in block.contexts:
            blocks.extend(self.heading_blocks(nested, depth + 1))
        return blocks

    def _fences(self, observations: list[Observation]) -> list[str]:
        """One fence for each observation that carries a realization, its call lines above it; observations that carry
        none share a fence with their neighbours."""
        fences: list[list[str]] = []
        shared: list[str] | None = None
        for observation in observations:
            if self._is_realized(observation):
                fences.append(self._realized_lines(observation, "")[1:-1])
                shared = None
                continue
            if shared is None:
                shared = []
                fences.append(shared)
            shared.extend(self.observation_lines(observation))
        return ["\n".join([_FENCE, *lines, _FENCE]) for lines in fences]

    def _realized_lines(self, observation: Observation, pad: str) -> list[str]:
        """The fenced block of an observation that carries a realization: its surface lines, its call graph, its name."""
        graph_lines = observation.call_graph.block().splitlines() if observation.call_graph else []
        return [
            f"{pad}```",
            *(f"{pad}-> {surface}" for surface in observation.surface_lines),
            *(f"{pad}{graph_line}" for graph_line in graph_lines),
            *(f"{pad}{line}" for line in self.observation_lines(observation)),
            f"{pad}```",
        ]

    def observation_lines(self, observation: Observation) -> list[str]:
        """The line that names observation, with its links on the lines under it."""
        return [f"it {observation.name}", *(f"  {line}" for line in links_written(observation))]

    def _is_realized(self, observation: Observation) -> bool:
        return bool(observation.surface_lines or observation.call_graph)


def _headings(lines: list[str]) -> list[tuple[int, int, str]]:
    """Each heading lines write outside a fence: its line number, its depth and its title."""
    found, fenced = [], False
    for number, raw in enumerate(lines, start=1):
        if raw.strip().startswith(_FENCE):
            fenced = not fenced
            continue
        heading = None if fenced else _HEADING.match(raw)
        if heading is not None:
            found.append((number, len(heading.group(1)), heading.group(2)))
    return found


class _HeadingReader:
    """Reads a describe tree written in the heading notation, line by line, each node at the line that writes it: a
    describe at a heading of the subject depth, a context one level under the block above it for each level deeper, and
    each `it` at its line, with the call lines above it in its fence and the arrow lines under it. A block ends at the
    last line it holds before the next heading as deep or shallower, a comment such as a spec's not held."""

    def __init__(self, spec: BddModel, subject_depth: int) -> None:
        self.spec = spec
        self._subject_depth = subject_depth
        # The blocks open at the line read, the subject first and its innermost state last.
        self._open: list[Description | Context] = []
        self._fence: list[tuple[int, str]] | None = None
        self._pending_surface: list[str] = []

    def read(self, lines: list[str], first: int, last: int, numbered_from: int) -> None:
        """Read lines first to last, each counted from 1, at the line of its file numbered_from places it at."""
        for number in range(first, last + 1):
            self._read_line(number + numbered_from - 1, lines[number - 1])

    def _read_line(self, number: int, raw: str) -> None:
        stripped = raw.strip()
        if stripped.startswith(_FENCE):
            self._held(number)
            if self._fence is None:
                self._fence = []
            else:
                self._close_fence()
            return
        if self._fence is not None:
            self._held(number)
            self._fence.append((number, raw))
            return
        if not stripped or stripped.startswith(("<!--", "//")):
            return
        heading = _HEADING.match(stripped)
        if heading is not None:
            self._read_heading(number, len(heading.group(1)), heading.group(2))
            return
        self._held(number)
        link = ALIGNS_WITH.read_on(stripped) if self._open and isinstance(self._open[-1], Description) else ""
        if link:
            self._open[-1].class_links.append(link)
        elif stripped.startswith("->"):
            self._read_surface(stripped)
        elif stripped.startswith("it "):
            self._observed(number, stripped[3:].strip())

    def _read_heading(self, number: int, depth: int, name: str) -> None:
        """A heading of the subject depth opens a describe; a deeper one a context in the block a level above it."""
        level = depth - self._subject_depth
        if level < 0:
            return
        self._open = self._open[:level]
        if level and not self._open:
            return
        self._pending_surface = []
        block = self._open[-1].add_child("context", name) if level else self.spec.add_child("description", name)
        block.line = block.end_line = number
        block.heading_depth = depth
        self._open.append(block)
        self._held(number)

    def _held(self, number: int) -> None:
        """Line number is held by every block open at it."""
        for block in self._open:
            block.end_line = number

    def _observed(self, number: int, name: str) -> Observation | None:
        owner = self._open[-1] if self._open else None
        if owner is None:
            return None
        observation = owner.add_child("it", name)
        observation.line = observation.end_line = number
        observation.surface_lines, self._pending_surface = self._pending_surface, []
        return observation

    def _close_fence(self) -> None:
        """Each `it` in the fence takes the call lines above it as its realization, each at its depth under the fence's
        own margin, and the lines indented under it as its surface lines."""
        written = [(number, raw) for number, raw in self._fence or [] if raw.strip() and not raw.strip().startswith("//")]
        self._fence = None
        if not self._open or not written:
            return
        margin = min(_level(raw) for _, raw in written)
        call_graph, observation, observed_at = CallGraph(), None, 0
        for number, raw in written:
            stripped, level = raw.strip(), _level(raw) - margin
            if stripped.startswith("it "):
                observation, observed_at = self._observed(number, stripped[3:].strip()), level
                observation.call_graph, call_graph = call_graph, CallGraph()
            elif observation is not None and SPECIFIES.read_on(stripped):
                observation.scenario_links.append(SPECIFIES.read_on(stripped))
                observation.end_line = number
            elif observation is not None and level > observed_at:
                arrow = parse_arrow_line(stripped)
                observation.surface_lines.append(arrow[1] if arrow else stripped)
            else:
                observation = None
                call_graph.add_line(stripped, level)

    def _read_surface(self, stripped: str) -> None:
        """A surface line belongs to the `it` above it in the innermost block; before any, it waits for the next one."""
        owner = self._open[-1] if self._open else None
        observation = owner.observations[-1] if owner is not None and owner.observations else None
        arrow = parse_arrow_line(stripped)
        if observation is None:
            self._pending_surface.append(stripped[2:].strip())
            return
        observation.surface_lines.append(arrow[1] if arrow else stripped)


def _level(raw: str) -> int:
    """Two spaces of indent per level."""
    return (len(raw) - len(raw.lstrip(" "))) // 2
