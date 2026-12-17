from __future__ import annotations

from expects import contain, equal, expect

from space.kanban.board_tools_examples import ProjectTools, session_file_of
from story_test import and_, given, scenario, story, then, when

# Epic: Open Files In Files App
# Orders: 0.12.0.5
# The Python tier proves what the session answers for a diagram's link through the cdd tool session.diagram_link on a
# throwaway project. Opening a diagram beside the file list, the viewer that does not start and another project's
# diagram are the page's and the draw.io viewer's: open-diagram-in-files-app.story.ui_e2e_spec.py beside this file, and
# space/guidance_panel/app/server/files-routes.spec.ts.

DIAGRAM = ".context/story-map.drawio"
# Interaction: the link the example's diagram holds, which reads beside the diagram as a file beside the project.
OUTSIDE_LINK = "../../Windows/win.ini"


def linked(project: ProjectTools, link: str) -> object:
    """What session.diagram_link of the files session answers for link in the story map's diagram, or its refusal."""
    project.ticket("files")
    try:
        return project.call("session.diagram_link", session=session_file_of("files"), diagram=DIAGRAM, link=link)
    except Exception as refused:  # noqa: BLE001 - the step reads what the refusal says
        return refused


# Story: Open Diagram In Files App
# Actor: Person
# | Requested (the person, 2026-11-15): the app's browser pane opens no tab of its own from a page, so a diagram opened in a new tab took the Files app's place there. It opens beside the file list instead.
with story("Open Diagram In Files App"):
    with scenario("Refuse a diagram's link to a file outside the session's folders"):
        with given("*story-map.drawio* holds a link to *../../Windows/win.ini*, a file outside every folder the session works in"):
            self.project = ProjectTools()
            (self.project.root / ".context").mkdir()
            (self.project.root / DIAGRAM).write_text(f'<mxfile><diagram><mxGraphModel><root><UserObject link="{OUTSIDE_LINK}"/></root></mxGraphModel></diagram></mxfile>', encoding="utf-8")
        with when("the Person presses that link in the draw.io editor"):
            self.answer = linked(self.project, OUTSIDE_LINK)
        with then("the tab says the link names a file outside the session's roots"):
            expect(str(self.answer)).to(contain(f"{OUTSIDE_LINK} is outside the session's roots"))
        with and_("the Files app does not open, so nothing of that file is shown"):
            expect(isinstance(self.answer, Exception)).to(equal(True))
            self.project.close()
