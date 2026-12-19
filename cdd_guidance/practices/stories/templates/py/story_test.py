# ---
# fidelity: [specification, engineering]
# artifact: [story-scenarios]
# format: py
# ---
#
# Given / When / Then on Mamba — copy to tests/story_test.py once per tests/ tree.
#
# ```
# file: tests/story_test.py
# ```
#
# Stubs for `with story / background / scenario / given / when / then / and_ / but_` blocks, and `pending(reason)`, which
# written in a scenario, or in one of its Givens or Whens, reports it pending and runs none of its steps; written in a
# Then, it reports that Then and every Then after it pending, as steps after one not built are not reached.
# StoryNodeTransformer (below) compiles them into Mamba example groups at load time.
#
# A background's givens run before each scenario's own: written around scenarios, before those in its block; written beside
# them, before every scenario of its story; written among a scenario's steps, before the givens after it. Those of
# `background.all` run once, before the story's first scenario.
#
# A story test tree's shared fixtures go in a `story_fixtures.py` in the story file's folder or any folder above it, as
# pytest's conftest.py does. Each one that defines `around_scenario()`, returning a context manager, has it entered
# before every scenario's givens and left after its last then, so what a scenario opens, such as a throwaway project, is
# closed when that scenario ends rather than kept until the process ends.

from __future__ import annotations

import ast
import contextlib
import hashlib
import importlib.util
import os
import re
import sys
import types
from pathlib import Path
from typing import Iterator

from harness.process.mamba_on_this_python import restore_constant_s

restore_constant_s()

from mamba import nodetransformers  # noqa: E402  Mamba reads the alias restore_constant_s gives back
from mamba.example_collector import ExampleCollector

# Stubs — replaced by AST transform when Mamba loads the spec (same as mamba.description / mamba.it).
def story(_name: str) -> None:
    pass


class _Background:
    all = None
    each = None


background = _Background()


def scenario(_name: str) -> None:
    pass


def given(_name: str) -> None:
    pass


def pending(_reason: str) -> None:
    """Written first in a scenario, ``pending("Waits for card 997752a83274: ...")``: the scenario runs none of its steps
    and is reported pending, as Mamba's ``_it`` is, so a scenario whose code waits on other work stays in the story test
    under its own words without failing the file, and the reason says what it waits for. Written in a Given or a When,
    it does the same, since every Then stands on them; written in a Then, that Then and each Then after it are reported
    pending and the Thens before it run."""


def when(_name: str) -> None:
    pass


def then(_name: str) -> None:
    pass


def and_(_name: str) -> None:
    pass


def but_(_name: str) -> None:
    pass


FIXTURES_FILE = "story_fixtures.py"


class ScenarioFixtures:
    """The shared fixtures entered around each scenario of a run: every ``story_fixtures.py`` in the story file's folder
    or a folder above it, outermost first, that defines ``around_scenario()``. Each scenario enters them before its first
    given and leaves them after its last then, so what the fixtures close, such as the projects a scenario opened, is
    closed when it ends."""

    def __init__(self) -> None:
        self._modules: dict[Path, types.ModuleType] = {}
        self._entered: list[contextlib.ExitStack] = []

    def enter(self, story_file: str) -> None:
        """Enter the fixtures of the folders above story_file, for the scenario about to run."""
        entered = contextlib.ExitStack()
        self._entered.append(entered)
        for module in self._fixtures_above(Path(story_file).resolve().parent):
            around = getattr(module, "around_scenario", None)
            if around is not None:
                entered.enter_context(around())

    def leave(self) -> None:
        """Leave the fixtures the scenario that ran entered, last entered first."""
        if self._entered:
            self._entered.pop().close()

    def _fixtures_above(self, folder: Path) -> list[types.ModuleType]:
        files = [above / FIXTURES_FILE for above in (folder, *folder.parents) if (above / FIXTURES_FILE).is_file()]
        return [self._loaded(file) for file in reversed(files)]

    def _loaded(self, file: Path) -> types.ModuleType:
        if file not in self._modules:
            name = "story_fixtures_" + hashlib.sha1(str(file).encode("utf-8")).hexdigest()[:12]
            spec = importlib.util.spec_from_file_location(name, file)
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            self._modules[file] = module
        return self._modules[file]


# The fixtures of this run, entered by the hooks StoryNodeTransformer gives every scenario.
SCENARIO_FIXTURES = ScenarioFixtures()

# What a scenario's before_all runs first and its after_all runs, as StoryNodeTransformer writes them in.
_ENTER_FIXTURES = "import story_test as _story_test_runner\n_story_test_runner.SCENARIO_FIXTURES.enter(__file__)\n"
_LEAVE_FIXTURES = "import story_test as _story_test_runner\n_story_test_runner.SCENARIO_FIXTURES.leave()\n"


def _slug(value: str) -> str:
    slug = re.sub(r"[^0-9a-z]+", "_", value.strip().lower()).strip("_")
    return slug or "step"


class StoryNodeTransformer(nodetransformers.TransformToSpecsNodeTransformer):
    STORY = frozenset({"story"})
    STRUCTURE = frozenset({"background", "scenario"})
    STEPS = frozenset({"given", "when", "then", "and_", "but_"})
    # And and But continue the step kind before them; in a Background every step is a Given.
    CONTINUATIONS = frozenset({"and_", "but_"})

    def visit_With(self, node: ast.With) -> ast.AST:
        name = self._get_name(node)
        if name in self.STORY:
            return self._transform_story(node)
        if name in self.STRUCTURE or name in self.STEPS:
            return node
        node = super(StoryNodeTransformer, self).generic_visit(node)  # type: ignore[attr-defined]
        return super().visit_With(node)

    def _background_scope(self, node: ast.With) -> str:
        context_expr = self._context_expr_for(node)
        if isinstance(context_expr, ast.Attribute) and isinstance(
            context_expr.value, ast.Name
        ):
            if context_expr.value.id == "background" and context_expr.attr in (
                "all",
                "each",
            ):
                return context_expr.attr
        return "each"

    def _is_background_with(self, node: ast.With) -> bool:
        return self._get_name(node) == "background"

    def visit_Module(self, node: ast.Module) -> ast.Module:
        node = super().visit_Module(node)
        beside = self._givens_beside(node.body)
        expanded: list[ast.stmt] = []
        for stmt in node.body:
            if isinstance(stmt, ast.With) and self._is_background_with(stmt):
                _story_givens, scenarios = self._expand_background(stmt, beside)
                expanded.extend(scenarios)
                continue
            if isinstance(stmt, ast.With) and self._get_name(stmt) == "scenario":
                expanded.append(self._transform_scenario(stmt, beside))
                continue
            expanded.append(stmt)
        # Mamba puts its own import at the top, and Python refuses anything before `from __future__`.
        expanded.sort(key=lambda stmt: not (isinstance(stmt, ast.ImportFrom) and stmt.module == "__future__"))
        node.body = expanded
        return node

    def _transform_story(self, node: ast.With) -> ast.ClassDef:
        context_expr = self._context_expr_for(node)
        story_name = self._human_readable_context_expr(context_expr)
        body: list[ast.stmt] = []
        story_givens: list[list[ast.stmt]] = []
        beside = self._givens_beside(node.body)

        for stmt in node.body:
            if isinstance(stmt, ast.With) and self._is_background_with(stmt):
                bg_story_givens, scenarios = self._expand_background(stmt, beside)
                story_givens.extend(bg_story_givens)
                body.extend(scenarios)
            elif isinstance(stmt, ast.With) and self._get_name(stmt) == "scenario":
                body.append(self._transform_scenario(stmt, beside))
            else:
                transformed = self.visit(stmt)
                if isinstance(transformed, ast.stmt):
                    body.append(transformed)

        if story_givens:
            self._inject_node = node
            body = self._inject_story_givens(body, story_givens)

        return ast.copy_location(
            ast.ClassDef(
                name=self._prefix_with_sequence(f"Story_{_slug(story_name)}"),
                bases=[],
                keywords=[],
                body=body,
                decorator_list=[
                    self._set_attribute("_example_group", True),
                    self._set_attribute("_example_name", story_name),
                    self._set_attribute("_tags", []),
                    self._set_attribute("_pending", False),
                    self._set_attribute("_shared", False),
                ],
            ),
            node,
        )

    def _expand_background(
        self, node: ast.With, before: list[list[ast.stmt]] | None = None
    ) -> tuple[list[list[ast.stmt]], list[ast.ClassDef]]:
        """The givens of the background node that run once for its story, and the scenarios inside its block, each
        starting from before, the givens shared by what the block is in, then from the block's own."""
        own = self._givens_of(node)
        once = self._background_scope(node) == "all"
        shared = [*(before or []), *([] if once else own), *self._givens_beside(node.body)]
        story_givens = list(own) if once else []
        scenarios: list[ast.ClassDef] = []

        for stmt in node.body:
            if not isinstance(stmt, ast.With):
                continue
            step = self._get_name(stmt)
            if step == "background":
                inner_givens, inner_scenarios = self._expand_background(stmt, shared)
                story_givens.extend(inner_givens)
                scenarios.extend(inner_scenarios)
            elif step == "scenario":
                scenarios.append(self._transform_scenario(stmt, shared))
        return story_givens, scenarios

    def _givens_of(self, node: ast.With) -> list[list[ast.stmt]]:
        """The body of each given of the background node, in order."""
        return [stmt.body for stmt in node.body if isinstance(stmt, ast.With) and self._get_name(stmt) in ("given", *self.CONTINUATIONS)]

    def _givens_beside(self, body: list[ast.stmt]) -> list[list[ast.stmt]]:
        """The givens every scenario of body starts from: those of each background written beside the scenarios there,
        holding none of its own, which a Background the CDD tools write is, unless it runs once (``background.all``)."""
        backgrounds = [stmt for stmt in body if isinstance(stmt, ast.With) and self._is_background_with(stmt)]
        beside = [each for each in backgrounds if self._background_scope(each) == "each" and not self._holds_scenarios(each)]
        return [given for each in beside for given in self._givens_of(each)]

    def _holds_scenarios(self, node: ast.With) -> bool:
        return any(isinstance(stmt, ast.With) and self._get_name(stmt) in self.STRUCTURE for stmt in node.body)

    def _inject_story_givens(
        self,
        body: list[ast.stmt],
        givens: list[list[ast.stmt]],
    ) -> list[ast.stmt]:
        extra: list[ast.stmt] = [stmt for block in givens for stmt in block]
        for index, stmt in enumerate(body):
            if isinstance(stmt, ast.FunctionDef) and stmt.name == "before_all":
                merged = list(stmt.body) + extra
                body[index] = ast.copy_location(
                    ast.FunctionDef(
                        name="before_all",
                        args=stmt.args,
                        body=merged,
                        decorator_list=stmt.decorator_list,
                    ),
                    stmt,
                )
                return body

        body.insert(
            0,
            ast.copy_location(
                ast.FunctionDef(
                    name="before_all",
                    args=self._generate_argument("self"),
                    body=extra,
                    decorator_list=[],
                ),
                self._inject_node,
            ),
        )
        return body

    def _transform_scenario(
        self,
        node: ast.With,
        background_givens: list[list[ast.stmt]],
    ) -> ast.ClassDef:
        context_expr = self._context_expr_for(node)
        scenario_name = self._human_readable_context_expr(context_expr)

        scenario_givens: list[list[ast.stmt]] = []
        whens: list[list[ast.stmt]] = []
        thens: list[tuple[str, list[ast.stmt]]] = []
        last_kind: str | None = None

        for stmt in node.body:
            if not isinstance(stmt, ast.With):
                continue
            step = self._get_name(stmt)
            if step in self.CONTINUATIONS:
                step = last_kind or "when"
            if step == "background":
                # One written among a scenario's own steps runs before the givens after it, for that scenario alone.
                scenario_givens.extend(self._givens_of(stmt))
                last_kind = "given"
            elif step == "given":
                scenario_givens.append(stmt.body)
                last_kind = "given"
            elif step == "when":
                whens.append(stmt.body)
                last_kind = "when"
            elif step == "then":
                thens.append((self._human_readable_context_expr(self._context_expr_for(stmt)), stmt.body))
                last_kind = "then"

        setup_blocks = (*background_givens, *scenario_givens, *whens)
        first_pending_then = next((index for index, (_, body) in enumerate(thens) if self._calls_pending(body)), len(thens))
        is_pending = (
            self._calls_pending(node.body)
            or any(self._calls_pending(block) for block in setup_blocks)
            or first_pending_then == 0
        )
        setup_body: list[ast.stmt] = self._fixture_statements(_ENTER_FIXTURES, node)
        for block in setup_blocks:
            setup_body.extend(block)

        class_body: list[ast.stmt] = [
            self._hook("before_all", setup_body, node),
            self._hook("after_all", self._fixture_statements(_LEAVE_FIXTURES, node), node),
        ]

        for index, (label, body) in enumerate(thens):
            example_name = f"Then {label}" if index == 0 else label
            display_name = f"it Then {label}" if index == 0 else f"it {label}"
            class_body.append(
                self._make_example_function(example_name, display_name, body, node, index >= first_pending_then)
            )

        return ast.copy_location(
            ast.ClassDef(
                name=self._prefix_with_sequence(f"Scenario_{_slug(scenario_name)}"),
                bases=[],
                keywords=[],
                body=class_body,
                decorator_list=[
                    self._set_attribute("_example_group", True),
                    self._set_attribute("_example_name", scenario_name),
                    self._set_attribute("_tags", []),
                    self._set_attribute("_pending", is_pending),
                    self._set_attribute("_shared", False),
                ],
            ),
            node,
        )

    def _calls_pending(self, body: list[ast.stmt]) -> bool:
        """Whether body calls ``pending(...)`` as a statement of its own: a scenario or a step not built yet."""
        return any(
            isinstance(stmt, ast.Expr) and isinstance(stmt.value, ast.Call)
            and isinstance(stmt.value.func, ast.Name) and stmt.value.func.id == "pending"
            for stmt in body
        )

    def _hook(self, name: str, body: list[ast.stmt], node: ast.AST) -> ast.FunctionDef:
        return ast.copy_location(
            ast.FunctionDef(name=name, args=self._generate_argument("self"), body=body, decorator_list=[]),
            node,
        )

    def _fixture_statements(self, source: str, node: ast.AST) -> list[ast.stmt]:
        """The statements of source, placed at the scenario's line, so a failing fixture names the scenario."""
        statements = ast.parse(source).body
        for statement in statements:
            for part in ast.walk(statement):
                ast.copy_location(part, node)
        return statements

    def _make_example_function(
        self,
        function_name: str,
        example_name: str,
        body: list[ast.stmt],
        node: ast.AST,
        is_pending: bool,
    ) -> ast.FunctionDef:
        return ast.copy_location(
            ast.FunctionDef(
                name=self._prefix_with_sequence(function_name),
                args=self._generate_argument("self"),
                body=body,
                decorator_list=[
                    self._set_attribute("_example", True),
                    self._set_attribute("_example_name", example_name),
                    self._set_attribute("_tags", []),
                    self._set_attribute("_pending", is_pending),
                ],
            ),
            node,
        )


class StoryExampleCollector(ExampleCollector):
    STORY_SUFFIXES = (".e2e.py", ".front-end.py", ".back-end.py")

    def __init__(
        self, paths: list[str], node_transformer: StoryNodeTransformer
    ) -> None:
        super().__init__(paths)
        self._node_transformer = node_transformer

    def _collect_files_containing_examples(self) -> list[str]:
        collected: list[str] = []
        for path in self.paths:
            if not os.path.exists(path):
                continue
            if os.path.isdir(path):
                collected.extend(self._collect_story_files_in_directory(path))
            elif self._is_story_file(path):
                collected.append(path)
        collected.sort()
        return collected

    def _collect_story_files_in_directory(self, directory: str) -> list[str]:
        found: list[str] = []
        for root, _dirs, files in os.walk(directory):
            for name in files:
                if self._is_story_file(name):
                    found.append(os.path.join(self._normalize_path(root), name))
        return found

    def _is_story_file(self, path: str) -> bool:
        name = os.path.basename(path)
        if name.endswith("_story.test.py"):
            return True
        return any(path.endswith(suffix) for suffix in self.STORY_SUFFIXES)


def load_story_module(path: str) -> types.ModuleType:
    collector = StoryExampleCollector([path], StoryNodeTransformer())
    modules = collector.modules()
    if not modules:
        raise RuntimeError(f"No story examples found in {path}")
    return modules[0]


def iter_story_modules(paths: list[str]) -> Iterator[types.ModuleType]:
    collector = StoryExampleCollector(paths, StoryNodeTransformer())
    yield from collector.modules()


def patch_mamba_collector() -> None:
    """Use StoryNodeTransformer for all Mamba loads in this process."""
    nodetransformers.TransformToSpecsNodeTransformer = StoryNodeTransformer  # type: ignore[misc]

    original_init = ExampleCollector.__init__

    def _init(collector, paths):  # type: ignore[no-untyped-def]
        original_init(collector, paths)
        collector._node_transformer = StoryNodeTransformer()

    ExampleCollector.__init__ = _init  # type: ignore[method-assign]

    if "story_test" not in sys.modules:
        sys.modules["story_test"] = sys.modules[__name__]


def main() -> None:
    """Run Mamba with story AST transforms enabled."""
    patch_mamba_collector()
    from mamba.cli import main as mamba_main

    mamba_main()


if __name__ == "__main__":
    main()
