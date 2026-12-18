from __future__ import annotations

import subprocess
from pathlib import Path
from unittest.mock import patch

from expects import be_none, contain, equal, expect

from space.kanban.board_tools_examples import ProjectTools, session_file_of
from space.session.spec_support.outside_folder import OutsideFolder
from story_test import and_, given, scenario, story, then, when

# Epic: Open Files In Files App
# Orders: 0.12.0.6
# The Python tier proves what the session answers through the cdd tool session.reveal_file on a throwaway project, the
# system's file browser faked where the session starts it (subprocess.Popen). The menu the page draws, its wording for
# each system and the chat told when the browser does not open (Show a file in the system's file browser, Say so when
# the file browser does not open) are the page's: panel/apps/guidance_panel/shared/files/file-menu.spec.ts and
# files-routes.spec.ts.


def revealed(project: ProjectTools, path: str) -> tuple[object, list[list[str]]]:
    """What session.reveal_file of the files session answers for path, or its refusal, with each command it started."""
    project.ticket("files")
    with patch.object(subprocess, "Popen") as started:
        try:
            answer = project.call("session.reveal_file", session=session_file_of("files"), path=path)
        except Exception as refused:  # noqa: BLE001 - the step reads what the refusal says
            answer = refused
    return answer, [list(call.args[0]) for call in started.call_args_list]


# Story: Open File In File Browser
# Actor: Person
# | Requested (the person, 2026-11-15): "add right click to file and folder -> open in explorer (windows) or whatever mac is based on os".
with story("Open File In File Browser"):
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
    with scenario("Refuse to show a file outside the session's folders"):
        with given("a request to the Files server names *C:/Windows/win.ini*, outside every folder the session works in"):
            self.project = ProjectTools()
            # The example's C:/Windows/win.ini: a file beside the project, outside every folder its session works in.
            self.outside = (self.project.root.parent / "Windows" / "win.ini").as_posix()
        with when("it asks to show that file in the system's file browser"):
            self.answer, self.started = revealed(self.project, self.outside)
        with then("it is refused, saying *C:/Windows/win.ini* is outside the session's roots"):
            expect(str(self.answer)).to(contain(f"{self.outside} is outside the session's roots"))
        with and_("no file browser starts"):
            expect(self.started).to(equal([]))
            self.project.close()
    with scenario("Refuse to show a file a link leads to outside the session's folders"):
        with given("the folder *notes*, in the folder the session works in, is a link to a folder outside every folder the session works in, which holds *win.ini*"):
            self.project = ProjectTools()
            self.outside = OutsideFolder()
            self.outside.link_from(self.project.root / "notes")
        with and_("a request to the Files server names *notes/win.ini*"):
            self.named = "notes/win.ini"
        with when("it asks to show that file in the system's file browser"):
            self.answer, self.started = revealed(self.project, self.named)
        with then("it is refused, saying *notes/win.ini* is outside the session's roots, judged where the link leads"):
            expect(str(self.answer)).to(contain("notes/win.ini is outside the session's roots"))
        with and_("no file browser starts"):
            expect(self.started).to(equal([]))
            self.project.close()
            self.outside.close()
    with scenario("Refuse to show a path inside a .git folder"):
        with given("a request to the Files server names *.git/config*, inside the .git folder of the repository the session works in"):
            self.project = ProjectTools()
            (self.project.root / ".git").mkdir(exist_ok=True)
            (self.project.root / ".git" / "config").write_text("[core]\n", encoding="utf-8")
        with when("it asks to show that file in the system's file browser"):
            self.answer, self.started = revealed(self.project, ".git/config")
        with then("it is refused, saying *.git/config* is inside a .git folder"):
            expect(str(self.answer)).to(contain(".git/config is inside a .git folder"))
        with and_("no file browser starts"):
            expect(self.started).to(equal([]))
            self.project.close()
