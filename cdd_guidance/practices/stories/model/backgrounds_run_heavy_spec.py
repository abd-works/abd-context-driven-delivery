"""Heavy mamba spec: the step library CDD gives a TypeScript and a JavaScript story tree, run for real by Vitest on a
background its node tools wrote beside a story's scenarios and among a scenario's steps, and on one written around its
scenarios, as story tests written by hand have it (card 74c5be121f19). Before, every background the tools wrote failed
its story test: "No test found in suite Background"."""

import json
import re
import subprocess
from pathlib import Path

from expects import equal, expect
from mamba import before, description, it

from harness.agent_tools.agent_tools import ToolsetReference
from harness.installation.repository_toolsets import RepositoryToolsets

RepositoryToolsets(Path(__file__).resolve().parents[4]).ensure_import_path()

import cdd_guidance.practices  # noqa: E402,F401 - registers the practices with the practice catalogue
from cdd_guidance.practices.stories.model.javascript.javascript_story_map import JavaScriptStoryMap  # noqa: E402
from cdd_guidance.practices.stories.model.typescript.typescript_story_map import TypeScriptStoryMap  # noqa: E402
from harness.installation.data_class import data_of  # noqa: E402
from harness.mcp.mcp_server import ProjectToolsets  # noqa: E402
from harness.release.test_runs import main_checkout  # noqa: E402
from space.session.spec_support.throwaway_project import ThrowawayProject  # noqa: E402

_REPOSITORY = Path(__file__).resolve().parents[4]
# An app the repository installs with Vitest, which runs the throwaway project's story tests.
_APP_MODULES = "space/kanban/app/node_modules"
_NODES = "cdd_guidance.practices.stories.model.story_map"
_TOOLSETS = (f"{_NODES}:StoryMap", f"{_NODES}:Story", f"{_NODES}:Scenario", "space.session.practices.practice_session_output:FidelitySessionOutput", "space.session.sessions:Sessions")
_SESSION = ".sessions/shop/session.json"
_FOLDER = "story_tests/sell-books/fill-cart"
_SCENARIOS = f"{_FOLDER}/fill_cart_story.test.md"
_STORY = "sell-books/fill-cart/add-book-to-cart"
_LANGUAGES = {"typescript": (TypeScriptStoryMap, "ts", ""), "javascript": (JavaScriptStoryMap, "js", ".js")}

# Each step writes its name in ran, kept in a file of its own once every scenario ran.
_HEAD = """import {{ scenario, story }} from "{library}";
import {{ writeFileSync }} from "node:fs";
import {{ afterAll }} from "vitest";

const ran = [];
afterAll(() => writeFileSync("{kept}", JSON.stringify(ran)));

"""
_STORY_TEST = _HEAD + """story("Add Book To Cart", () => {{
  scenario("Add one book", ({{ given, when, then }}) => {{
    given("an empty Cart", () => {{
      ran.push("an empty Cart");
    }});
    when("the Customer adds a Book", () => {{
      ran.push("adds a Book");
    }});
    then("the Cart holds it", () => {{
      ran.push("holds it");
    }}).and("the Cart has a total", () => {{
      ran.push("has a total");
    }});
  }});

  scenario("Open the Cart", ({{ when, then }}) => {{
    when("the Customer opens the Cart", () => {{
      ran.push("opens the Cart");
    }});
    then("the Cart is empty", () => {{
      ran.push("is empty");
    }});
  }});
}});
"""
_AROUND = _HEAD.replace("{{ scenario, story }}", "{{ background, scenario, story }}") + """const step = (words) => [words, () => {{ ran.push(words); }}];

story("Pay For Cart", () => {{
  background(({{ given }}) => {{
    given(...step("a till"));
    scenario("Pay by card", ({{ when, then }}) => {{
      when(...step("pays by card"));
      then(...step("paid by card"));
    }});
  }});
  background("all", ({{ given }}) => {{
    given(...step("a safe"));
    scenario("Pay by coin", ({{ then }}) => {{
      then(...step("paid by coin"));
    }});
    scenario("Pay by note", ({{ then }}) => {{
      then(...step("paid by note"));
    }});
  }});
  scenario("Leave", ({{ then }}) => {{
    then(...step("left"));
  }});
}});
"""
_FILES = {
    _SESSION: json.dumps({"name": "shop"}),
    ".context/story-map.md": "# Story Map\n\n# (E) Sell Books\n\n## (E) Fill Cart\n\n### (S) Customer --> Add Book To Cart\n",
    _SCENARIOS: """# Sub-epic: Fill Cart

## Story: Add Book To Cart

#### Scenario: Add one book

*Given* an empty Cart
*When* the Customer adds a Book
*Then* the Cart holds it
  *And* the Cart has a total

#### Scenario: Open the Cart

*When* the Customer opens the Cart
*Then* the Cart is empty
""",
}


def _node_modules() -> Path:
    main = main_checkout(_REPOSITORY)
    checkouts = [_REPOSITORY, *([main] if main is not None else [])]
    return next(checkout / _APP_MODULES for checkout in checkouts if (checkout / _APP_MODULES / "vitest").is_dir())


class RunStoryTests:
    """A bookshop whose TypeScript and JavaScript story tests the node tools gave backgrounds, run once by Vitest."""

    def __init__(self) -> None:
        self.root = ThrowawayProject().root
        (self.root / ".git").mkdir()
        for file, text in {**_FILES, **self._story_tests()}.items():
            target = self.root / file
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(text, encoding="utf-8")
        self._give_backgrounds()
        for _library, extension, _ in _LANGUAGES.values():
            self._fill_givens(self.root / f"{_FOLDER}/add-book-to-cart/add_book_to_cart_story.test.{extension}")
        vitest = _node_modules() / "vitest" / "vitest.mjs"
        run = subprocess.run(["node", str(vitest), "run", "--root", str(self.root), "--globals", "--no-color"], cwd=self.root, capture_output=True, text=True, encoding="utf-8")
        self.said = run.stdout + run.stderr

    def _story_tests(self) -> dict[str, str]:
        files = {}
        for language, (story_map, extension, suffix) in _LANGUAGES.items():
            files[f"story_tests/story-test.{extension}"] = story_map.seed_file.read_text(encoding="utf-8")
            files[f"{_FOLDER}/add-book-to-cart/add_book_to_cart_story.test.{extension}"] = _STORY_TEST.format(library=f"../../../story-test{suffix}", kept=f"beside-{language}.json")
            files[f"around/pay_for_cart.test.{extension}"] = _AROUND.format(library=f"../story_tests/story-test{suffix}", kept=f"around-{language}.json")
        return files

    def _give_backgrounds(self) -> None:
        server = ProjectToolsets(project=self.root)
        server.start([ToolsetReference.parsed(text) for text in _TOOLSETS])

        def call(tool: str, **arguments) -> None:
            json.dumps(server.invoke(tool, arguments), default=data_of)

        call("sessions.switch", name="shop", create=True)
        for language in _LANGUAGES:
            call("fidelity-session-output.choose_format", session=_SESSION, practice="stories", fidelity="acceptance_tests", format=language, is_chosen=True)
        call("story.new_background", file=_SCENARIOS, read_path=_STORY, name="background", givens=["Given a stocked Shop", "And an open till"])
        call("scenario.new_background", file=_SCENARIOS, read_path=f"{_STORY}/open-the-cart", name="background", givens=["Given a quiet morning"])

    def _fill_givens(self, story_test: Path) -> None:
        """Write in the body of each given the tools wrote what the steps beside it do."""
        written = re.compile(r'''(\('([^']*)', \(\) => \{\n\s*)throw new Error\("not implemented"\);''')
        story_test.write_text(written.sub(r'\1ran.push("\2");', story_test.read_text(encoding="utf-8")), encoding="utf-8")

    def ran(self, kept: str) -> list[str]:
        """The steps the story test that kept them ran, in order; what Vitest said when it ran none."""
        file = self.root / f"{kept}.json"
        return json.loads(file.read_text(encoding="utf-8")) if file.is_file() else [self.said]

    def ran_in_each(self, kept: str) -> list[list[str]]:
        """What the story test called kept ran in TypeScript, then in JavaScript."""
        return [self.ran(f"{kept}-{language}") for language in _LANGUAGES]


_SHARED = ["a stocked Shop", "an open till"]
_ONE_BOOK = [*_SHARED, "an empty Cart", "adds a Book", "holds it", "has a total"]
_OPENED = [*_SHARED, "a quiet morning", "opens the Cart", "is empty"]

with description("a background written into TypeScript and JavaScript story tests through its tools, run by Vitest (card 74c5be121f19)"):
    with before.all:
        self.tests = RunStoryTests()

    with it("should run its givens once before each scenario of its story, before the scenario's own"):
        expect([ran[: len(_ONE_BOOK)] for ran in self.tests.ran_in_each("beside")]).to(equal([_ONE_BOOK] * 2))

    with it("should run the givens of a scenario's own background for that scenario alone"):
        expect([ran[len(_ONE_BOOK) :] for ran in self.tests.ran_in_each("beside")]).to(equal([_OPENED] * 2))

    with it("should still run a background written around its scenarios, for those alone"):
        expect([[ran[:3], ran[-1:]] for ran in self.tests.ran_in_each("around")]).to(equal([[["a till", "pays by card", "paid by card"], ["left"]]] * 2))

    with it("should run the givens of a background scoped to all once for its scenarios"):
        expect([ran[3:-1] for ran in self.tests.ran_in_each("around")]).to(equal([["a safe", "paid by coin", "paid by note"]] * 2))
