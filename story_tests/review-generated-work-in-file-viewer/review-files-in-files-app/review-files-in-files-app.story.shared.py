"""Review Files In Files App: the shared scenarios the Python tiers replay.

Scenarios: story_tests/review-generated-work-in-file-viewer/review-files-in-files-app/review_files_in_files_app_story.test.md.
Realizations: .context/review-work-in-board-files-scenario-realization.md, written for the board's files
panel when these scenarios lived there; the session operations they name are the ones the Files app calls.
Map: .context/story-map.md, (E) Review Generated Work In File Viewer. Moved here from
space/kanban/review-files-in-viewer.story.shared.py on 2026-11-14, when the Files app became the one place files are viewed.

Steps reach the session only through the namespace a tier hands them (`world.Ticket`, `world.Chat`), so the domain spec
and the cdd tools spec replay the same steps. A file is named from the project, as the Files app names it.

Covered by the Files app's own specs (`harness/files_app/app/files/*.spec.ts`), not here, because only the page shows them: the source
view drawing Python, a comment marker beside a line, opening a comment from its marker, a toast, the practice toggles,
and the page showing a file again once its comment is processed. The Thens below check what the session answers for
each: the file's text and language, the comments and their state, and the chat's queue.
"""

from __future__ import annotations


from expects import contain, equal, expect

from space.kanban.session_board_examples import (
    CHECKOUT_CHAT,
    CHECKOUT_FLOW_IN_SRC_CHECKOUT,
    CHECKOUT_FLOW_WITHOUT_DDD,
    seed_connected_chat,
)
from space.kanban.story_test import SharedStories

shared_stories = SharedStories("Review Files In Files App")

CHECKOUT_FLOW = CHECKOUT_FLOW_IN_SRC_CHECKOUT
# Interaction: the words a person changes a comment to.
@shared_stories.scenario("Toggle Practice In Files App", "Turn a practice on to show its files")  # id:st-zhhv0i id:sc-slzbdm
def _(s):
    @s.given("the Files app shows the DDD toggle as an outline")
    def _(world):
        world.project.seed_session(CHECKOUT_FLOW_WITHOUT_DDD)
        world.selection = world.data_of(world.Ticket.load(CHECKOUT_FLOW.name).session.guidance_selection())

    @s.when("the Person turns DDD on")
    def _(world):
        world.Ticket.load(CHECKOUT_FLOW.name).session.toggle_guidance(part="practice", name="ddd")

    @s.then("checkout-flow's session works on DDD, saved in its session.json")
    def _(world):
        saved = world.data_of(world.Ticket.load(CHECKOUT_FLOW.name).session.guidance_selection())
        expect([practice["key"] for practice in saved["practices"] if practice["is_selected"]]).to(contain("stories", "ddd"))


@shared_stories.scenario("Toggle Practice In Files App", "Turn a practice off to hide its files")  # id:st-zhhv0i id:sc-j2d5kv
def _(s):
    @s.given("the Files app shows the Stories toggle filled")
    def _(world):
        world.project.seed_session(CHECKOUT_FLOW_WITHOUT_DDD)
        world.selection = world.data_of(world.Ticket.load(CHECKOUT_FLOW.name).session.guidance_selection())

    @s.when("the Person turns Stories off")
    def _(world):
        world.Ticket.load(CHECKOUT_FLOW.name).session.toggle_guidance(part="practice", name="stories")

    @s.then("checkout-flow's session no longer works on Stories")
    def _(world):
        saved = world.data_of(world.Ticket.load(CHECKOUT_FLOW.name).session.guidance_selection())
        expect([practice["key"] for practice in saved["practices"] if practice["is_selected"]]).not_to(contain("stories"))


# --- Keep Chat Bar Practices In Sync ------------------------------------------------------------------------------


@shared_stories.scenario("Keep Chat Bar Practices In Sync", "Show a practice turned on in the Files app on the chat bar")  # id:st-tm21rz id:sc-c1x3dq
def _(s):
    @s.given("the Files app was opened from checkout-chat, which has checked in")
    def _(world):
        world.project.seed_session(CHECKOUT_FLOW_WITHOUT_DDD)
        seed_connected_chat(world)
        world.drawn = world.data_of(world.Ticket.load(CHECKOUT_FLOW.name).session.guidance_selection())

    @s.when("the Person turns DDD on in the Files app")
    def _(world):
        world.Ticket.load(CHECKOUT_FLOW.name).session.toggle_guidance(part="practice", name="ddd")

    @s.then("checkout-chat's chat bar, waiting on session.guidance_selection_after, shows ddd-bounded-context's dot")
    def _(world):
        heard = world.data_of(world.Ticket.load(CHECKOUT_FLOW.name).session.guidance_selection_after(version=world.drawn["version"]))
        expect(("ddd-bounded-context" in world.drawn["fidelities"], "ddd-bounded-context" in heard["fidelities"])).to(equal((False, True)))

    @s.then("no refresh message is sent to checkout-chat")
    def _(world):
        sent = world.data_of(world.Chat.load(CHECKOUT_CHAT).messages())
        expect([message["kind"] for message in sent]).not_to(contain("refresh"))


# --- View Files In Rich Viewer ------------------------------------------------------------------------------------
