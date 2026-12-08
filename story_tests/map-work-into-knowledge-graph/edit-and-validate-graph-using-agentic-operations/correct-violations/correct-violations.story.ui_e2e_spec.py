"""Correct Violations in a real browser, on the Files app served for real (files_app_browser.FilesStack).

Scenarios: correct_violations_story.test.md beside this file.

Moved on 2026-12-07 from review-generated-work-in-file-viewer/review-graph-violations-in-files-app/review-graph-violations-in-files-app.story.ui_e2e_spec.py, whose notes follow.

Review Graph Violations In Files App in a real browser: the Violations switch, a broken rule opening its lines, and the
graph view's Fix this one, Fix rule and Fix all filling the prompt of the chat that opened the page, on the Files app
served for real (files_app_browser.FilesStack), walked by hand in the Files app first. No Claude chat runs here: the
fill the chat takes as it checks in is what its chat bar would put in its prompt.

Scenarios: review_graph_violations_in_files_app_story.test.md. The Python tiers replay the rest from
review-graph-violations-in-files-app.story.shared.py."""

import sys, urllib.parse
from pathlib import Path

sys.path.insert(0, str(next(folder for folder in Path(__file__).resolve().parents if folder.name == "story_tests")))

from concurrent.futures import ThreadPoolExecutor
from expects import equal, expect
from mamba import after, before, context, description, it
from files_app_browser import (
    GRAPH_READ_MILLISECONDS,
    all_session_files,
    REVIEW_MAP,
    SHOWN_MILLISECONDS,
    STORY_REVIEW,
    FilesStack,
    graph_view,
    open_branches,
)
from harness.mcp.spec_support import SpecChat


FIDELITIES = "stories-story-map"


# Seed: the chat that opened the Files app, checked in with the cdd server as its chat bar checks in.
REVIEW_CHAT = "review-chat"


STORY_NAME_RULE = "story-name-captures-system-mechanic"


def opened_from_chat(stack: FilesStack):
    """The Files app on story-review's story map files, opened by review-chat."""
    page = stack.browser.new_page(viewport={"width": 1600, "height": 900})
    named = {"files": STORY_REVIEW, "fidelity": FIDELITIES, "project": str(stack.project), "chat": REVIEW_CHAT}
    page.goto(f"http://127.0.0.1:{stack.port}/?{urllib.parse.urlencode(named)}")
    return page


def filled(stack: FilesStack) -> list[str]:
    """The fills review-chat takes as it checks in, as its chat bar does every second. The browser holds this thread's
    event loop, so the chat calls the cdd server from a thread of its own."""
    chat = SpecChat(stack.cdd, stack.project, REVIEW_CHAT)
    with ThreadPoolExecutor(1) as pool:
        taken = pool.submit(chat.answer, "chat.check_in", chat=REVIEW_CHAT, is_busy=False, name="Review", folder=str(stack.project)).result()
    return [command["text"] for command in taken if command["kind"] == "fill"]


def fixed(within, test_id: str) -> None:
    """Press the Fix button test_id within a part of the page and wait for it to say it was sent to the chat."""
    within.get_by_test_id(test_id).click()
    within.get_by_test_id(f"{test_id}-outcome").and_(within.locator(".is-sent")).wait_for(timeout=GRAPH_READ_MILLISECONDS)


def markdown_shown(page) -> None:
    """The markdown chip pressed on beside the chosen code, so the story map's markdown is listed. A session that has
    it on already keeps it, since pressing a chip always flips it."""
    markdown = page.locator('.format-toggle[title^="markdown:"]')
    markdown.wait_for(timeout=SHOWN_MILLISECONDS)
    if markdown.get_attribute("aria-pressed") != "true":
        markdown.click()
    page.locator('.format-toggle[title^="markdown:"][aria-pressed="true"]').wait_for(timeout=SHOWN_MILLISECONDS)


with description("Fix Graph Violations From Files App, in a real browser") as self:
    with before.all:
        self.stack = FilesStack()
        filled(self.stack)

    with after.all:
        self.stack.close()

    with context("Given the Files app shows story-review's violating stories in the graph view, opened from review-chat"):
        with before.all:
            self.page = opened_from_chat(self.stack)
            markdown_shown(self.page)
            graph_view(self.page)
            self.page.locator(".graph-filters-toggle").click()
            self.page.get_by_role("button", name="Violations").click()
            self.page.locator('button.graph-node[title="Practice stories"]').wait_for(timeout=GRAPH_READ_MILLISECONDS)
            open_branches(self.page, "stories", "Remove Tickets", "Retire Tickets", "Process Ticket Archive")
            story = self.page.locator('li.graph-entry:has(> .tree-row button.graph-node[title="Story Process Ticket Archive"])')
            story.get_by_role("button", name="Open rules", exact=True).first.click()
            self.rule_row = story.locator(f'.tree-row:has(button.graph-node[title^="Rule {STORY_NAME_RULE}:"])').first
            filled(self.stack)

        with after.all:
            self.page.close()

        with context("Story: Fix Graph Violations From Files App, Scenario: Fixing one violation sends it alone to the chat"):
            with it("Then review-chat is filled with the fix for Process Ticket Archive alone"):
                fixed(self.rule_row, "graph-fix-one")
                fills = filled(self.stack)
                expect([len(fills), "Node: Process Ticket Archive (Story)" in fills[0], "Handle Ticket Deletion" in fills[0]]).to(equal([1, True, False]))

        with context("Story: Fix Graph Violations From Files App, Scenario: Fixing a rule sends every violation of it"):
            with it("Then review-chat is filled with one fix for Process Ticket Archive and Handle Ticket Deletion"):
                fixed(self.rule_row, "graph-fix-rule")
                fills = filled(self.stack)
                expect([len(fills), "Node: Process Ticket Archive (Story)" in fills[0], "Node: Handle Ticket Deletion (Story)" in fills[0]]).to(equal([1, True, True]))

        with context("Story: Fix Graph Violations From Files App, Scenario: Fixing all sends every violation the graph view shows"):
            with it("Then review-chat is filled with one fix naming both stories"):
                fixed(self.page, "graph-fix-all")
                fills = filled(self.stack)
                expect([len(fills), fills[0].startswith("Fix these"), "Node: Handle Ticket Deletion (Story)" in fills[0]]).to(equal([1, True, True]))

    with context("Given the Files app shows story-review's story map with its rules in the file view, opened from review-chat"):
        with before.all:
            self.page = opened_from_chat(self.stack)
            all_session_files(self.page)
            self.page.get_by_role("button", name="List", exact=True).click()
            rules = self.page.get_by_role("button", name="Rules", exact=True)
            if rules.get_attribute("aria-pressed") != "true":
                rules.click()
            self.page.locator(f'button.file-entry[title^="{REVIEW_MAP}"]').first.click()
            self.page.get_by_role("button", name="Source", exact=True).click()
            self.page.locator(f'button.source-rule:has-text("{STORY_NAME_RULE}")').click()
            self.banner = self.page.get_by_test_id("violation-banner")
            self.banner.get_by_test_id("violation-fix-one").nth(1).wait_for(timeout=GRAPH_READ_MILLISECONDS)
            filled(self.stack)

        with after.all:
            self.page.close()

        with context("Story: Fix Graph Violations From Files App, Scenario: Fixing a rule in the file view comments on each place it breaks"):
            with it("Then review-chat is filled with one fix comment on each of Process Ticket Archive's and Handle Ticket Deletion's lines"):
                fixed(self.banner, "violation-fix-rule")
                fills = filled(self.stack)
                expect([len(fills), fills[0].count(f"Rule: {STORY_NAME_RULE}")]).to(equal([1, 2]))

        with context("Story: Fix Graph Violations From Files App, Scenario: Fixing one place in the file view sends it alone"):
            with it("Then review-chat is filled with the fix comment on Handle Ticket Deletion's line alone"):
                place = self.banner.get_by_test_id("violation-place").nth(1)
                fixed(place, "violation-fix-one")
                fills = filled(self.stack)
                expect([len(fills), fills[0].count(f"Rule: {STORY_NAME_RULE}"), "Handle Ticket Deletion" in fills[0]]).to(equal([1, 1, True]))

        with context("Story: Fix Graph Violations From Files App, Scenario: Fixing all in the file view sends every broken place"):
            with it("Then review-chat is filled with one prompt holding a fix comment for every broken place of the story map"):
                fixed(self.page.locator(".file-source-bar"), "file-fix-all")
                fills = filled(self.stack)
                expect([len(fills), fills[0].count(f"Rule: {STORY_NAME_RULE}") >= 2]).to(equal([1, True]))
