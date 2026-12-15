"""Each class of CDD's practices that writes a published tool is a toolset of its own, or ``@hosted_only``, as a base
whose tools two toolsets share is. The cdd server refuses to start on one that is neither: class Grounded, which holds the
column tools of a story and a scenario, kept every restart out (card 874de10e2837)."""

import sys

from expects import contain, equal, expect
from mamba import before, description, it

import cdd_guidance.practices  # noqa: F401 - imports every practice's node classes
from cdd_guidance.practices.stories.model.story_map import Grounded, Scenario, Story
from harness.agent_tools.agent_tools import AgentToolSetAnnotation
from harness.annotations.annotation import annotation_kinds, hosted_only

COLUMN_TOOLS = ("new_column", "rename_column", "move_column", "remove_column")


def _publishing(module: object) -> list[type]:
    """The classes module defines that write a member a destination publishes, such as an ``@mcp`` tool."""
    defined = [each for each in vars(module).values() if isinstance(each, type) and each.__module__ == module.__name__]
    return [each for each in defined if any(annotation_kinds.destinations_of(member) for member in vars(each).values() if callable(member))]


def _unserved(classes: list[type]) -> list[str]:
    """Those of classes the server would be given as toolsets and refuse."""
    return [each.__qualname__ for each in classes if not AgentToolSetAnnotation.annotates(each) and not hosted_only.annotates(each)]


with description("the classes of CDD's practices that write a published tool") as self:
    with before.all:
        modules = [module for name, module in list(sys.modules.items()) if name.startswith("cdd_guidance.practices.") and module is not None]
        self.publishing = [each for module in modules for each in _publishing(module)]

    with it("should each be a toolset the server loads, or a base it is told to leave out"):
        expect(self.publishing).to(contain(Story, Scenario, Grounded))
        expect(_unserved(self.publishing)).to(equal([]))

    with it("should name one that is neither"):
        base = type("Base", (), {"new_column": vars(Grounded)["new_column"]})
        expect(_unserved([base])).to(equal(["Base"]))
