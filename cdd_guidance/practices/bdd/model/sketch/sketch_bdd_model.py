"""Sketch channel — the describe tree of a BDD sketch, in the heading notation of `templates/bdd-sketch.md`."""

from __future__ import annotations

import re

from cdd_guidance.practices.sketch_document.sketch_outline import SketchOutline
from cdd_guidance.practices.source_code import CallGraph, parse_arrow_line
from cdd_guidance.practices.bdd.model.bdd_model import BddModel
from cdd_guidance.practices.bdd.model.nodes import Context, Description, Observation
from harness.guidance.guidance import SketchLens
from harness.guidance.practice_formats import Written

_FENCE = "```"
_FENCE_LINE = re.compile(r"^([ \t]*)```.*$", re.MULTILINE)
# WHY: the sketch outline drops fence lines when it turns headings into indentation, and the tree's reader needs them
# to tell an observation's call lines from states. Each fence line crosses the outline as this line and is put back.
_KEPT_FENCE = "⟦fence⟧"
# `###` opens a subject, one level under the section's `##` heading; each state nested in it adds one `#`.
_SUBJECT_DEPTH = 3


class SketchBddModel(BddModel):
    """Reads the BDD section of a sketch, headings for subjects and states above fenced observations, and writes a
    describe tree in that notation."""

    # The BDD section of a sketch, opened by either of its headings; the practice holds this lens.
    lens = SketchLens(("bdd:", "behavior driven development:"))

    def parse(self, text: str, file: str = "") -> BddModel:
        outline = SketchOutline(_FENCE_LINE.sub(rf"\1{_KEPT_FENCE}", text))
        if outline.holds(self.lens):
            text = outline.body_for(self.lens).replace(_KEPT_FENCE, _FENCE)
        self.descriptions = []
        _SketchReader(self).read(text)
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
        blocks = [f"{'#' * depth} {block.name}", *self._fences(list(block.observations))]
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
            shared.append(f"it {observation.name}")
        return ["\n".join([_FENCE, *lines, _FENCE]) for lines in fences]

    def _realized_lines(self, observation: Observation, pad: str) -> list[str]:
        """The fenced block of an observation that carries a realization: its surface lines, its call graph, its name."""
        graph_lines = observation.call_graph.block().splitlines() if observation.call_graph else []
        return [
            f"{pad}```",
            *(f"{pad}-> {surface}" for surface in observation.surface_lines),
            *(f"{pad}{graph_line}" for graph_line in graph_lines),
            f"{pad}it {observation.name}",
            f"{pad}```",
        ]

    def _is_realized(self, observation: Observation) -> bool:
        return bool(observation.surface_lines or observation.call_graph)


class _SketchReader:
    """Reads one sketch's indented describe tree. It keeps what a read tracks from line to line: the contexts still
    open, the fenced realization being collected, and surface lines waiting for the observation below them."""

    def __init__(self, spec: BddModel) -> None:
        self.spec = spec
        self._description: Description | None = None
        self._open: list[tuple[int, Context]] = []
        self._fence: list[str] | None = None
        self._pending_surface: list[str] = []

    def read(self, text: str) -> None:
        for raw in text.splitlines():
            self._read_line(raw)

    def _read_line(self, raw: str) -> None:
        stripped = raw.strip()
        if stripped.startswith("```"):
            self._toggle_fence(raw)
            return
        if self._fence is not None:
            self._fence.append(raw)
            return
        if not stripped or stripped.startswith(("//", "#", "<!--", "Fidelity:")):
            return
        if stripped.startswith("->"):
            self._read_surface(stripped)
            return
        if stripped.startswith("it "):
            self._read_observation(stripped[3:].strip(), self._level(raw))
        else:
            self._pending_surface = []
            self._read_block(stripped, self._level(raw))

    def _toggle_fence(self, raw: str) -> None:
        if self._fence is not None:
            self._close_fence()
            return
        # An indented fence belongs to the node one level above it, so a fence one level under the description holds
        # the description's own observations. A fence at the margin belongs to the innermost open context.
        fence_level = self._level(raw)
        if fence_level:
            self._close_to(fence_level)
        self._fence = []

    def _close_fence(self) -> None:
        """Each `it` in the fence takes the call-graph lines above it as its realization, each at its depth under the
        fence's own margin, and the lines indented under it as its surface lines."""
        owner, lines, self._fence = self._owner(), self._fence or [], None
        written = [raw for raw in lines if raw.strip() and not raw.strip().startswith("//")]
        if owner is None or not written:
            return
        margin = min(self._level(raw) for raw in written)
        call_graph, observation, observed_at = CallGraph(), None, 0
        for raw in written:
            stripped, level = raw.strip(), self._level(raw) - margin
            if stripped.startswith("it "):
                observation, observed_at = owner.add_child("it", stripped[3:].strip()), level
                observation.call_graph, call_graph = call_graph, CallGraph()
            elif observation is not None and level > observed_at:
                arrow = parse_arrow_line(stripped)
                observation.surface_lines.append(arrow[1] if arrow else stripped)
            else:
                observation = None
                call_graph.add_line(stripped, level)

    def _read_surface(self, stripped: str) -> None:
        """A surface line belongs to the observation above it; before any observation it waits for the next one."""
        observation = self._current_observation()
        if observation is None:
            self._pending_surface.append(stripped[2:].strip())
            return
        arrow = parse_arrow_line(stripped)
        observation.surface_lines.append(arrow[1] if arrow else stripped)

    def _read_observation(self, name: str, level: int) -> Observation | None:
        # An `it` one level under a context belongs to it; one level under the description belongs to the description.
        self._close_to(level)
        owner = self._owner()
        if owner is None:
            return None
        observation = owner.add_child("it", name)
        observation.surface_lines, self._pending_surface = self._pending_surface, []
        return observation

    def _read_block(self, name: str, level: int) -> Description | Context | None:
        """A line at the margin opens a description; an indented line opens a context inside the nearest open block.
        Returns the block it opened, none for an indented line before any description."""
        if level == 0:
            self._description = self.spec.add_child("description", name)
            self._open = []
            return self._description
        if self._description is None:
            return None
        self._close_to(level)
        holder = self._open[-1][1] if self._open else self._description
        self._open.append((level, holder.add_child("context", name)))
        return self._open[-1][1]

    def _close_to(self, level: int) -> None:
        while self._open and self._open[-1][0] >= level:
            self._open.pop()

    def _owner(self) -> Context | Description | None:
        """The node the next observation belongs to: the innermost open context, else the description itself."""
        return self._open[-1][1] if self._open else self._description

    def _current_observation(self) -> Observation | None:
        owner = self._owner()
        if owner is None or not owner.observations:
            return None
        return owner.observations[-1]

    def _level(self, raw: str) -> int:
        """Two spaces of indent per level."""
        return (len(raw) - len(raw.lstrip(" "))) // 2
