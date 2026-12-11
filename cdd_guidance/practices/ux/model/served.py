"""What a screen or a control serves, in the one notation every text format lists it in, and the kind of navigation a
transition is."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING, Callable, List, Tuple

if TYPE_CHECKING:
    from cdd_guidance.practices.ux.model.nodes import ServesStories
    from cdd_guidance.practices.ux.model.story_link import StoryLink


class Served:
    """The stories and scenarios one screen or control serves, as a format lists them: a line for each kind
    that has any, `Stories: Browse Books · Check Out`, under its heading, the things joined by ` · `. An old map's
    fields of steps served alone (``STEP_FIELDS_ALONE``) follow, a line for each field the node still holds, headed by
    the field's name as ux.json writes it and holding its value as JSON, `step_keys: ["[Pay › Then it is paid](#…)"]`,
    so a drawing or a board reads, keeps and writes them as ux.json does, and the UX rules report them wherever they
    are."""

    # The heading each kind is listed under, in the order the lines list them, and the kind it names.
    KINDS = (("Stories", "Story"), ("Scenarios", "Scenario"))
    # The fields an old map linked steps on their own in, which no tool writes now: a step reaches a screen only in the
    # When→Then pair an interaction carries out (``steps-reach-a-screen-through-pairs``).
    STEP_FIELDS_ALONE = ("step_keys", "step_states", "story_steps", "item_story_steps")
    # The heading an older drawing or board listed steps under, its links joined by ` · `: read as step_keys.
    OLDER_STEPS = "Steps"
    BESIDE = " · "

    def __init__(self, node: "ServesStories") -> None:
        self._node = node

    @property
    def stories(self) -> List["StoryLink"]:
        return self._node.links_of("Story")

    @property
    def scenarios(self) -> List["StoryLink"]:
        return self._node.links_of("Scenario")

    def kind_headed(self, heading: str) -> str:
        """The kind a heading lists, whatever its case: `Story` for `stories`; none for any other heading."""
        return next((kind for written, kind in self.KINDS if written.lower() == heading.strip().lower()), "")

    def serve(self, kind: str, shown: str) -> None:
        """Serve each thing of kind one line lists in shown, the things joined by ` · `."""
        for item in (item.strip() for item in shown.split(self.BESIDE)):
            if item:
                self._node.serve_as_read(kind, item)

    def as_lines(self, link_text: Callable[["StoryLink"], str]) -> List[str]:
        """A line for each kind it serves any of, `Stories: ...`, each thing written as link_text writes its link; then
        a line for each field of steps it still serves alone (``alone_lines``)."""
        listed = ((heading, [*(link_text(link) for link in self._node.links_of(kind)), *self._node.links_without_path.get(kind, [])])
                  for heading, kind in self.KINDS)
        return [*(f"{heading}: {self.BESIDE.join(items)}" for heading, items in listed if items),
                *(f"{field}: {text}" for field, text in self.alone_lines())]

    def alone_lines(self) -> List[Tuple[str, str]]:
        """Each field of steps the node still serves alone, in the order ux.json names them, with its value as JSON."""
        held = self._node.steps_served_alone
        return [(field, json.dumps(held[field], ensure_ascii=False)) for field in self.STEP_FIELDS_ALONE if held.get(field)]

    def kept_alone(self, heading: str, text: str) -> bool:
        """Keep what text holds when heading names a field of steps served alone: its value as JSON under the field's
        own name, or, under an older drawing's or board's `Steps`, its links joined by ` · ` as step_keys; whether
        heading named one. Text that is no JSON is kept as it was written, so nothing a person wrote is lost."""
        named = heading.strip()
        if named.lower() == self.OLDER_STEPS.lower():
            links = [item.strip() for item in text.split(self.BESIDE) if item.strip()]
            if links:
                self._node.steps_served_alone["step_keys"] = links
            return True
        if named not in self.STEP_FIELDS_ALONE:
            return False
        try:
            value = json.loads(text)
        except ValueError:
            value = text.strip()
        if value:
            self._node.steps_served_alone[named] = value
        return True

    def read_lines(self, lines: List[str]) -> None:
        """Serve what lines list under each kind's heading, and keep each field of steps served alone a line holds; a
        line under no such heading is no part of it."""
        for heading, kind in self.KINDS:
            start = f"{heading.lower()}:"
            line = next((line.strip() for line in lines if line.strip().lower().startswith(start)), "")
            self.serve(kind, line[len(start):])
        for line in lines:
            heading, colon, text = line.strip().partition(":")
            if colon:
                self.kept_alone(heading, text)


class NavType(str):
    """The kind of navigation a transition is, saved as the string it is written as: an action (``action``), the kind
    a transition is made with, a tab (``tab``), which a drawing draws dashed, or any other kind a sketch names, such as
    ``top nav``, which a drawing writes before the trigger."""

    ACTION: "NavType"
    TAB: "NavType"

    @property
    def is_tab(self) -> bool:
        return self == NavType.TAB

    @property
    def is_named_on_label(self) -> bool:
        """Whether a drawing names it before the trigger: every kind but an action and a tab, which its line shows."""
        return self not in (NavType.ACTION, NavType.TAB, "")

    @classmethod
    def from_drawn(cls, kept: str, dashed: bool) -> "NavType":
        """The kind a drawn transition is: the one it keeps by name, else a tab for a dashed line, else an action."""
        return cls(kept) if kept else (cls.TAB if dashed else cls.ACTION)


NavType.ACTION = NavType("action")
NavType.TAB = NavType("tab")
