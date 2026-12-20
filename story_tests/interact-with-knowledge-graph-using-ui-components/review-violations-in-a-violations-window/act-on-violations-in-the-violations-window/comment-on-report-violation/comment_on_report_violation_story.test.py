from __future__ import annotations

import json
from expects import contain, equal, expect, raise_error
from space.kanban.session_board_examples import (
    CHECKOUT_CHAT,
    CHECKOUT_FLOW,
    ENTITY_ROOT_FILE,
    STORY_MAP,
    STORY_MAP_FILE,
    STORY_MAP_REPORT,
    STORY_MAP_TEXT,
    ReportSeed,
    saved_graph,
    saved_practice,
    seed_checkout_flow_held_on_violations,
    seed_checkout_flow_open,
    seed_commenting_chat,
)

from space.kanban.board_project_examples import open_board_project
from story_test import and_, background, but_, given, pending, scenario, story, then, when


REPORTS = f".sessions/{CHECKOUT_FLOW.name}/validation-reports"


ACCEPTED_FILE = ".context/violations-accepted.json"


# The one hit of checkout-flow's story map report, as the report panel shows it and sends it back to accept it.
STORY_MAP_HIT = {"rule": "verb-noun-format", "message": "Name the story with a verb", "location": STORY_MAP_FILE, "line": 6, "node_id": "node-1"}


# A later validate of the story map that finds the same rule on the same node, saying something else.
REWORDED_REPORT = ReportSeed(
    "stories-story-map-20261101T120000",
    graph=saved_graph(saved_practice("stories", "node-1", STORY_MAP_FILE, 6, ("verb-noun-format", "Name the story with a verb and a noun"))),
)


# The story map's report with no graph hit and the judgment the validating agent adds: one rule failed on line 7.
JUDGED_FINDING = {"rule": "do-not-invent-requirements", "message": "`Confirm Order`: no source names this story.", "location": STORY_MAP_FILE, "line": 7, "node_id": ""}


JUDGED_REPORT = ReportSeed(
    STORY_MAP_REPORT,
    text="# Graph rule validation\n\n## Judgment — `.context/story-map.md`\n\n### `do-not-invent-requirements` — Fail\n- story-map.md:7 `Confirm Order`: no source names this story.\n",
    graph=saved_graph(saved_practice("stories", "node-1", STORY_MAP_FILE, 6)),
)


UNREADABLE_ACCEPTED = "{ accepted: ["


def accepted_in(project) -> list[dict]:
    """Each acceptance the project's violations-accepted.json keeps."""
    return json.loads((project.root / ACCEPTED_FILE).read_text(encoding="utf-8"))["accepted"]


def story_map_report(world) -> dict:
    """checkout-flow's story_map report as the report panel reads it."""
    return world.data_of(world.Ticket.load(CHECKOUT_FLOW.name).work.progress_of(STORY_MAP).report())


def listed_in(report: dict, kind: str = "rules") -> list[tuple[str, int]]:
    """Each rule of report's open rules, or of its accepted ones, with how many violations it lists."""
    return [(rule["rule"]["slug"], len(rule["violations"])) for rule in report[kind]]


def seed_story_map_hit_accepted(world) -> None:
    """checkout-flow held on its story map's one violation, which the Person accepted on the report."""
    seed_checkout_flow_held_on_violations(world.project)
    world.Ticket.load(CHECKOUT_FLOW.name).work.progress_of(STORY_MAP).accept_violation(**STORY_MAP_HIT)


RENAME_COMMENT = "Rename it to Place Order"


SUBMIT_COMMENT = "Call it Submit Order"


def story_map_hit(world) -> dict:
    """The story map's one violation, as the report the board opens lists it: its practice, the path of its node, and
    what a comment on it is about."""
    return story_map_report(world)["rules"][0]["violations"][0]


def comment_on_story_map_hit(world, text: str) -> dict:
    """The Person's comment on the story map's one violation, on the violation's node, kept among checkout-chat's
    comments, as the board adds it."""
    hit = story_map_hit(world)
    subject = hit["comment_subject"]
    world.Comments.load(CHECKOUT_CHAT).add(practice=hit["practice"], path=hit["node_path"], text=text, subject=subject["anchor"], about=subject["about"])
    return subject


def comments_on(world, anchor: str) -> list[dict]:
    return world.data_of(world.Comments.load(CHECKOUT_CHAT).about(subject=anchor))


def fills_to(world, chat: str) -> list[str]:
    """The fills sent to chat, oldest first."""
    newest_first = world.data_of(world.Chat.load(chat).messages())
    return [message["text"] for message in reversed(newest_first) if message["kind"] == "fill"]


# The comment subject of a violation on a folder is pinned by space/kanban/report_prompts_spec.py 'a comment subject of a
# violation on a folder'; this scenario's steps have no Python code yet.
NOT_WRITTEN_YET = "No Python steps yet; report_prompts_spec.py pins the folder violation's comment subject."

# Epic: Act On Violations In The Violations Window
# Orders: 0.10.1.1.3

# Story: Comment On Report Violation
# Actor: Person
with story("Comment On Report Violation"):
    with scenario("Comment on a violation and send it to the chat"):
        with given("checkout-flow's story_map report lists verb-noun-format at .context/story-map.md line 6, on the story node-1, saying Name the story with a verb"):
            open_board_project(self)
            seed_checkout_flow_held_on_violations(self.project)
        with and_("a chat is connected"):
            seed_commenting_chat(self)
            self.Ticket.load(CHECKOUT_FLOW.name).assign_chat(chat=CHECKOUT_CHAT)
        with when("the Person comments Rename it to Place Order on that violation and sends it"):
            # FidelityProgress.report()
            #   -> ReportRule.violation_prompts
            #     -> ViolationPrompts.comment_subject
            #   <- the violation's CommentSubject: stories-story-map violation verb-noun-format on node-1: Name the story with a verb, and what it is
            # Board page: right-click the violation, CommentableView -> Add comment -> CommentComposerView, Enter
            #   -> TicketComments.composingOn(subject).addAndSend('Rename it to Place Order')
            #     -> Comments.load(the ticket's chat).add(violation.practice, violation.node_path, 'Rename it to Place Order', subject.anchor, subject.about)
            #     -> Comment.load(the ticket's chat, subject.anchor).send()
            #         -> SubjectComment.prompt
            #         -> Chat.mailbox.queue('fill', the comment's prompt and session=.sessions/checkout-flow/session.json)
            self.subject = comment_on_story_map_hit(self, RENAME_COMMENT)
            self.Comment.load(CHECKOUT_CHAT, self.subject["anchor"]).send()
        with then("the chat's prompt is filled with one message, for the person to edit and send, holding the comment Rename it to Place Order"):
            fills = fills_to(self, CHECKOUT_CHAT)
            expect((len(fills), RENAME_COMMENT in fills[0])).to(equal((1, True)))
        with and_("the message names the verb-noun-format rule and what it asks for, the stories-story-map fidelity, checkout-flow's story_map report, the error at .context/story-map.md:6 with the content that failed, and checkout-flow's session"):
            sent = fills_to(self, CHECKOUT_CHAT)[0]
            expect(sent).to(contain("verb-noun-format", STORY_MAP, STORY_MAP_REPORT, f"{STORY_MAP_FILE}:6: Name the story with a verb", "> 6 |", f"session=.sessions/{CHECKOUT_FLOW.name}/session.json"))
        with and_("the violation shows the comment as sent"):
            expect([comment["state"] for comment in comments_on(self, self.subject["anchor"])]).to(equal(["sent"]))
    with scenario("Keep a comment on a violation without sending it"):
        with given("checkout-flow's story_map report lists verb-noun-format at .context/story-map.md line 6"):
            open_board_project(self)
            seed_checkout_flow_held_on_violations(self.project)
            seed_commenting_chat(self)
        with when("the Person comments Rename it to Place Order on that violation and only adds it"):
            # Board page: right-click the violation, CommentableView -> Add comment -> CommentComposerView, Add
            #   -> TicketComments.composingOn(subject).add('Rename it to Place Order')
            #     -> Comments.load(the ticket's chat).add(violation.practice, violation.node_path, 'Rename it to Place Order', subject.anchor, subject.about)
            self.subject = comment_on_story_map_hit(self, RENAME_COMMENT)
        with then("checkout-flow's session keeps the comment on that violation, not sent"):
            kept = [(comment["text"], comment["state"]) for comment in comments_on(self, self.subject["anchor"])]
            expect(kept).to(equal([(RENAME_COMMENT, "not_sent")]))
        with and_("the chat receives nothing"):
            expect(fills_to(self, CHECKOUT_CHAT)).to(equal([]))
    with scenario("Comment again on the same violation"):
        with given("the Person commented Rename it to Place Order on verb-noun-format at .context/story-map.md line 6, not sent"):
            open_board_project(self)
            seed_checkout_flow_held_on_violations(self.project)
            seed_commenting_chat(self)
            self.subject = comment_on_story_map_hit(self, RENAME_COMMENT)
        with when("the Person comments Call it Submit Order on that violation"):
            # Comments.add(violation.practice, violation.node_path, 'Call it Submit Order', subject.anchor, subject.about)
            #   <- every comment, the one on the same node and subject replaced
            comment_on_story_map_hit(self, SUBMIT_COMMENT)
        with then("checkout-flow's session keeps one comment on that violation, saying Call it Submit Order"):
            expect([comment["text"] for comment in comments_on(self, self.subject["anchor"])]).to(equal([SUBMIT_COMMENT]))
    with scenario("Comment on a violation of a folder"):
        pending(NOT_WRITTEN_YET)
        with given("checkout-flow's clean-engineering-code report lists limit-module-file-lines on the folder cdd_guidance/practices/ux, at no line of a file"):
            raise NotImplementedError
        with and_("a chat is connected"):
            raise NotImplementedError
        with when("the Person comments Install lizard first on that violation and sends it"):
            # ViolationPrompts.comment_subject
            #   <- clean-engineering-code violation limit-module-file-lines on cdd_guidance/practices/ux: lizard is not installed, with no line and no source
            # Comments.add(violation.practice, violation.node_path, 'Install lizard first', subject.anchor, subject.about)
            # Comment.load(the ticket's chat, subject.anchor).send()
            raise NotImplementedError
        with then("the chat's prompt is filled with one message holding the comment Install lizard first, the limit-module-file-lines rule, and the violation on cdd_guidance/practices/ux"):
            raise NotImplementedError
