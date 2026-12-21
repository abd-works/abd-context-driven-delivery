from __future__ import annotations

from story_test import and_, background, but_, given, scenario, story, then, when
import subprocess
from pathlib import Path
from unittest.mock import patch
from expects import equal, expect
from space.kanban.board_tools_examples import ProjectTools, session_file_of

# Epic: Explore Files and Folders
# Orders: 0.10.0.2


def revealed(project: ProjectTools, path: str) -> tuple[object, list[list[str]]]:
    """What session.reveal_file of the files session answers for path, or its refusal, with each command it started."""
    project.ticket("files")
    with patch.object(subprocess, "Popen") as started:
        try:
            answer = project.call("session.reveal_file", session=session_file_of("files"), path=path)
        except Exception as refused:  # noqa: BLE001 - the step reads what the refusal says
            answer = refused
    return answer, [list(call.args[0]) for call in started.call_args_list]


# Story: List Files
# Actor: File Explorer
with story("List Files"):
    with scenario("Open a folder in the system's file browser"):
        with given("the Files app shows its files in their folders"):
            self.project = ProjectTools()
            (self.project.root / ".context").mkdir()
            (self.project.root / ".context" / "story-map.md").write_text("# Story Map\n", encoding="utf-8")
        with when("the Person right-clicks the *.context* folder and chooses to open it"):
            self.answer, self.started = revealed(self.project, ".context")
        with then("the system's file browser opens on *.context*"):
            expect(self.answer).to(equal({"name": ".context", "path": ".context", "is_folder": True, "size": 0}))
            expect([Path(command[-1]).resolve() for command in self.started]).to(equal([(self.project.root / ".context").resolve()]))
            self.project.close()
