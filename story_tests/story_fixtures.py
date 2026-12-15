"""The fixtures every story test under story_tests shares, which the story_test runner enters around each scenario
(``cdd_guidance/practices/stories/templates/py/story_test.py``)."""

from __future__ import annotations

from contextlib import AbstractContextManager, ExitStack

from space.session.spec_support.spec_folders import SPEC_FOLDERS
from space.session.spec_support.throwaway_project import OPEN_PROJECTS


def around_scenario() -> AbstractContextManager[None]:
    """Close the throwaway projects a scenario opened once it ends, which lets go of their sessions and ends their
    graphs' kept workers, so a run keeps at most one scenario's workers at a time rather than one for every scenario
    until the process ends (card 4eeb9d1d1fcc), and remove the folders it made through SPEC_FOLDERS."""
    scenario = ExitStack()
    scenario.enter_context(SPEC_FOLDERS.removing_those_made())
    scenario.enter_context(OPEN_PROJECTS.closing_those_opened())
    return scenario
