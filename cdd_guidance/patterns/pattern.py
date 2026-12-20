"""Pattern: what every stack pattern CDD ships is, the guidance and rules for one kind of solution laid over the
practices."""

from __future__ import annotations

from functools import cached_property
from pathlib import Path

from harness.annotations.class_folder import class_folder
from harness.graph.pattern_overlays import GraphOverlay
from harness.guidance.guidance import PracticeGuidance


class Pattern(PracticeGuidance):
    """A pattern's guidance, written in TypeScript unless the pattern names another language (``default_format``),
    named by the folder it is defined in (``pattern``), the name a graph applies it by, and the overlay it gives the
    graph (``graph_overlay``): the rules it adds to each practice, with no nodes of its own unless the pattern reads
    some. A class that only holds what several patterns share names itself no pattern (``pattern = ""``)."""

    pattern = ""
    builds_on: tuple[str, ...] = ()
    """The patterns it builds on, by name, such as ``("cdd_tool",)`` for the CDD guidance pattern: a graph applies each
    before it, so its schema's ``is:`` names one of their node types by its key (``is: cddDomainClass``) and its reading
    refines the nodes theirs typed."""
    default_format = "typescript"

    def __init_subclass__(cls, **kwargs) -> None:
        super().__init_subclass__(**kwargs)
        if "pattern" not in cls.__dict__:
            cls.pattern = class_folder(cls).name

    @property
    def worked_practice_keys(self) -> tuple[str, ...]:
        """The practices it is laid over: each folder under its ``practices/``, where its graph overlay keeps the rules
        it adds to that practice."""
        practices = Path(self.module_dir) / "practices"
        if not practices.is_dir():
            return ()
        return tuple(sorted(child.name for child in practices.iterdir() if child.is_dir() and not child.name.startswith((".", "_"))))

    @cached_property
    def graph_overlay(self) -> GraphOverlay:
        """What this pattern gives the knowledge graph on top of the practices: the rules it adds to each practice, and
        no nodes. Made once and kept."""
        return GraphOverlay(self)
