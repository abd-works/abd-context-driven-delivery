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
    with scenario("Refuse a diagram's link into a .git folder"):
        with given("*story-map.drawio* holds a link to *.git/config*, inside the .git folder of the repository the session works in"):
            raise NotImplementedError
        with when("the Person presses that link in the draw.io editor"):
            raise NotImplementedError
        with then("the tab says the link names a file inside a .git folder"):
            raise NotImplementedError
        with and_("the Files app does not open, so nothing of that file is shown"):
            raise NotImplementedError
    with scenario("Refuse a diagram's link through a folder link that leads outside the session's folders"):
        with given("the folder *notes*, in the folder the session works in, is a link to a folder outside every folder the session works in, which holds *win.ini*"):
            raise NotImplementedError
        with and_("*story-map.drawio* holds a link to *notes/win.ini*"):
            raise NotImplementedError
        with when("the Person presses that link in the draw.io editor"):
            raise NotImplementedError
        with then("the tab says the link names a file outside the session's roots, judged where the folder link leads"):
            raise NotImplementedError
        with and_("the Files app does not open, so nothing of that file is shown"):
            raise NotImplementedError
    with scenario("Refuse to open a diagram outside the session's folders in the draw.io editor"):
        with given("a request to the Files server asks for the draw.io editor on *C:/Users/Public/plan.drawio*, outside every folder the session works in"):
            raise NotImplementedError
        with when("the Files server answers it"):
            raise NotImplementedError
        with then("it is refused, saying *C:/Users/Public/plan.drawio* is outside the session's roots"):
            raise NotImplementedError
        with and_("the draw.io viewer is not started"):
            raise NotImplementedError
    with scenario("Refuse a diagram the draw.io viewer is asked for outside a session's folders or inside .git"):
        # examples: example-1, example-2, example-3, example-4
        # outline-examples: {"example-1": {"request": "open", "diagram": "C:/Users/Public/plan.drawio", "refusal": "is in no folder a session works in"}, "example-2": {"request": "save", "diagram": "C:/Users/Public/plan.drawio", "refusal": "is in no folder a session works in"}, "example-3": {"request": "open", "diagram": ".git/plan.drawio", "refusal": "is inside a .git folder"}, "example-4": {"request": "save", "diagram": ".git/plan.drawio", "refusal": "is inside a .git folder"}}
        with given("the draw.io viewer serves the project the session works in"):
            raise NotImplementedError
        with when("a request asks it to <request> *<diagram>*"):
            raise NotImplementedError
        with then("it is refused, saying *<diagram>* <refusal>"):
            raise NotImplementedError
        with and_("the diagram is neither read nor written"):
            raise NotImplementedError
