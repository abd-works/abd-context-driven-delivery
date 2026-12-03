"""A story test's steps as a viewer shows them: what each step invokes and observes opens in place, as a callout, under
the line of the step that names it, as the edge to it keeps that line (``named_on``), titled as the class it belongs to
names it. The session decides both, so a page draws each callout where it is sent."""

from __future__ import annotations

from typing import Literal

from harness.graph.explorer import NodeSource
from harness.installation.data_class import data_field

StepCalloutKind = Literal["call", "example"]


class StepCallout:
    """What a step of a story test invokes (a call) or observes (an example), opened in place under the line of the step
    whose code names it, titled by the class it belongs to and its name, or its name alone for a module's function."""

    def __init__(self, kind: StepCalloutKind, line: int, target: NodeSource) -> None:
        self._kind = kind
        self._line = line
        self._target = target

    @property
    @data_field
    def kind(self) -> StepCalloutKind:
        return self._kind

    @property
    @data_field
    def line(self) -> int:
        """The line, counted from 1, of the step's code that names what it reaches; the step's own line when no code
        of the step names it."""
        return self._line

    @property
    @data_field
    def title(self) -> str:
        """The name a viewer gives the callout, such as Ticket.delete."""
        owner = self._target.owner
        return f"{owner}.{self._target.node.name}" if owner else self._target.node.name

    @property
    @data_field
    def target(self) -> NodeSource:
        """What the step reaches, with its text and file."""
        return self._target


class FileStep:
    """A step of a story test in the file that reaches code or examples: the line it starts on, and a callout for each
    function and operation it invokes and each example it observes, so a story test's callouts sit on the step whose
    relationships they are."""

    def __init__(self, line: int, callouts: list[StepCallout]) -> None:
        self._line = line
        self._callouts = callouts

    @property
    @data_field
    def line(self) -> int:
        """The line, counted from 1, the step starts on: its decorator or its call."""
        return self._line

    @property
    @data_field
    def callouts(self) -> list[StepCallout]:
        """What the step invokes, then what it observes, each on the line of the step that names it."""
        return list(self._callouts)
