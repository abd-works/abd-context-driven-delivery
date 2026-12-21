"""ActionGuidance: the prose a document adds to one action at one fidelity of one practice, such as how the CDD tool
overlay wants Clean Engineering's model generated. It is kept in the document's ``## Action guidance`` section, one
``###`` block each, whose ```yaml fence names the practice, the fidelity and the action, read by the same parser a
fidelity's settings are read from its block with (``PARSED_TEXTS.of(body).yaml_fields``); the prose after the fence is
what the action appends to its instructions (cdd_overlay.md, Action guidance)."""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

from harness.markdown.markdown import PARSED_TEXTS, MarkdownText

if TYPE_CHECKING:
    from harness.agent_tools.agent_tools import AgentToolSet
    from harness.guidance.guidance import FidelityGuidance

# The section of a document that holds its action guidance blocks.
ACTION_GUIDANCE_HEADING = "Action guidance"


@dataclass(frozen=True)
class ActionGuidance:
    """One block of a document's Action guidance section: its heading, the practice and fidelity it applies at, the
    actions it applies to, and its prose."""

    heading: str
    practice: str
    fidelity: str
    actions: tuple[str, ...]
    text: str

    @classmethod
    def from_block(cls, heading: str, body: str) -> ActionGuidance:
        """The block a ``### heading`` of the section declares: where it applies from its ```yaml fence, where action
        is one name or a list of them, and its prose from the rest of body."""
        parsed = PARSED_TEXTS.of(body)
        fields = parsed.yaml_fields
        return cls(heading, str(fields.get("practice") or ""), str(fields.get("fidelity") or ""), _names(fields.get("action")), parsed.without_yaml)

    def applies_to(self, fidelity: FidelityGuidance, action: AgentToolSet) -> bool:
        """Whether action, working at fidelity, follows this block: the fidelity is the one it names, of the practice it
        names, and the action is one of those it names."""
        practice = fidelity.practice_guidance
        return practice is not None and practice.key == self.practice and fidelity.name == self.fidelity and action.slug in self.actions

    @property
    def instructions(self) -> str:
        """The block as the agent reads it: its heading, then its prose."""
        return f"### {self.heading}\n\n{self.text}".strip()


class ActionGuidanceBlocks:
    """The blocks of one document's Action guidance section, in the order written; none for a document without one."""

    def __init__(self, document: MarkdownText) -> None:
        self._blocks = [ActionGuidance.from_block(heading, body) for heading, body in document.child_blocks(ACTION_GUIDANCE_HEADING)]

    def __iter__(self) -> Iterator[ActionGuidance]:
        return iter(self._blocks)

    def applying_to(self, fidelity: FidelityGuidance, action: AgentToolSet) -> list[ActionGuidance]:
        """The blocks action follows while it works at fidelity (``ActionGuidance.applies_to``), in the order written."""
        return [block for block in self._blocks if block.applies_to(fidelity, action)]


def _names(named: Any) -> tuple[str, ...]:
    """The action names a fence gives: one name, or a list of them."""
    if not named:
        return ()
    return tuple(str(name) for name in named) if isinstance(named, list) else (str(named),)
