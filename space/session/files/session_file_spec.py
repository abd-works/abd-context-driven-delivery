"""A session's file as the Files app shows it with its rules: each rule broken once, on the lines that hold it now, though
the session's last validate saved its graph before the file's lines moved (ember-07)."""

from expects import equal, expect
from mamba import after, before, context, description, it

from harness.installation.json_file import JsonFile
from space.kanban.graph_view_examples import STORY_MAP, session_of
from space.kanban.graph_view_rule_examples import VIOLATING_MAP_TEXT, seed_checkout_flow_with_violating_stories
from space.kanban.session_board_tiers import DomainTier

# A line a person adds under the story map's title after the last validate, moving every story a line down.
LINE_ADDED_ABOVE = VIOLATING_MAP_TEXT.replace("# Story Map\n", "# Story Map\nA line added after the validate.\n", 1)


def _broken(world) -> list[tuple]:
    """Each broken rule the file view lists, with its message and lines."""
    shown = world.data_of(session_of(world).file(path=STORY_MAP, rules=True))["violations"]
    return [(found["violation"]["rule"], found["violation"]["message"], found["range"]["start_line"]) for found in shown]


# Reading the story map's rules reads its graph, so the file is read once for both examples, which only look at it.
with description("a session's file shown with its rules") as self:
    with before.all:
        self.world = DomainTier().open()
        seed_checkout_flow_with_violating_stories(self.world)
        self.before_the_edit = _broken(self.world)

    with after.all:
        DomainTier().close(self.world)

    with context("whose lines moved since the session's last validate saved its graph"):
        with before.all:
            graph = session_of(self.world).session_graph
            JsonFile(graph.saved_file, compact=True).write(graph.as_saved().document)
            self.world.project.seed_file(STORY_MAP, LINE_ADDED_ABOVE)
            self.after_the_edit = _broken(self.world)

        with it("should list each broken rule once"):
            expect(sorted((rule, message) for rule, message, _line in self.after_the_edit)).to(equal(sorted((rule, message) for rule, message, _line in self.before_the_edit)))

        with it("should list each on the line that holds it now"):
            expect(sorted(self.after_the_edit)).to(equal(sorted((rule, message, line + 1) for rule, message, line in self.before_the_edit)))
