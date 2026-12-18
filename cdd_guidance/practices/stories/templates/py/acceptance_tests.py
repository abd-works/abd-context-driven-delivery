# ---
# fidelity: [implementation]
# artifact: [story-acceptance-tests]
# format: py
# ---
#
# Acceptance tests template (Python) — refer to cdd_guidance/references/language-tools.md for tooling.
#
# A story test is its scenarios file in code with every step's body filled in: each Given seeds state through its
# real owner, each When calls the domain operation it tests, the same one the MCP tool calls, and each Then asserts
# what that operation answered. A Python story test calls the Python domain directly: the cdd server only hands each
# tool call to one domain operation, so a story test is one file for each story, never a shared file replayed at a
# domain tier and a server tier. The files this fidelity writes, one shape each below:
#
# ```
# story_tests/{epic}/{sub-epic}/
#   {story}/{story_snake}_story.test.py          # one story test for each story (FILE 1)
# {module}/{concept}_examples.py                 # named examples and their seeds, beside the code they build (FILE 2)
#
# # Machinery — copy once per tests tree if missing:
#   practices/stories/templates/py/story_test.py → tests/story_test.py
# ```
#
# What several story tests share sits in an ordinary module they import by its package path, such as the examples
# module beside the code it builds, because a story folder's name holds hyphens, which no Python import can name. A
# check that needs the real cdd server is no story test: it is the tool spec beside the toolset, a *_heavy_spec.py when
# it starts the server.

# FILE 1: story_tests/{epic}/{sub-epic}/{story}/{story_snake}_story.test.py
from expects import equal, expect

from story_test import given, scenario, story, then, when
from {module}.{concept}_examples import STORED_{EXAMPLE}, seed_{example}
from {module}.{family_slug} import {ClassName}Repository, {DomainRefusal}

with story("{Story Verb–Noun}"):
    with scenario("{actor} {does the main flow}"):
        with given("{the state the scenario starts from}"):
            self.repository = seed_{example}({ClassName}Repository())
        with when("{actor} {does the action}"):
            self.answer = self.repository.load(STORED_{EXAMPLE}.identity).{operation}(STORED_{EXAMPLE}.value)
        with then("{the outcome a person can check}"):
            expect(self.answer.{property}).to(equal(STORED_{EXAMPLE}.expected))

    with scenario("{actor} {does the action} {in the edge or error case}"):
        with given("{the state of that case}"):
            self.repository = seed_{example}({ClassName}Repository())
        with when("{actor} {does the action}"):
            self.refusal = {DomainRefusal}.raised_by(lambda: self.repository.load(STORED_{EXAMPLE}.identity).{operation}(None))
        with then("{the refusal names what was refused}"):
            expect(self.refusal.value).to(equal(None))


# FILE 2: {module}/{concept}_examples.py — one named example for each example the scenarios name.
STORED_{EXAMPLE} = {ClassName}Example(identity="{id}", value="{value}", expected="{expected}")


def seed_{example}(repository: {ClassName}Repository) -> {ClassName}Repository:
    """Seed state at its real owner: the repository, or the external system's test adapter beneath it."""
    repository.create(STORED_{EXAMPLE}.identity, STORED_{EXAMPLE}.value)
    return repository
