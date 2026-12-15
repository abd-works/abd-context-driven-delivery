"""StoryTestTrial. The program that tries whether a project's copy of ``story_test.py`` runs the Backgrounds of a story
test: ``python -c <this text> <copy>``, with the story test's shape on its input, its Backgrounds' givens numbered
(``given_tried(3)``), prints the number of each given the copy leaves out of what it runs; or, where the copy stops on that shape, the error
(``answer_said``).

The copy is a project's own code, which a person may have changed and which may import more of the project, so it is
loaded in a process of its own and never in the CDD server's. It imports nothing of CDD's, since it runs with only the
project on its path."""

from __future__ import annotations

import ast
import importlib.util
import json
import sys

# The call each given of a Background holds in the shape of a story test, its number in its brackets.
TRIED = "given_tried"
# What opens the line the trial answers on, among any the copy prints as it loads.
ANSWERED = "cdd-story-test-trial: "
_TRANSFORMER = "TransformToSpecsNodeTransformer"


def tried(copy: str, shape: str) -> dict:
    """What copy makes of shape: ``left_out``, the number of each given no function it makes calls, in order; or
    ``stopped_by``, the error it raises, as an older copy does on a Background in a scenario."""
    written = ast.parse(shape)
    numbers = _tried(written)
    runs = _transformer_of(copy)()
    try:
        made = runs.visit(written)
    except Exception as error:  # noqa: BLE001 - the trial's answer says it
        return {"stopped_by": f"{type(error).__name__}: {error}"}
    run = {number for each in ast.walk(made) if isinstance(each, ast.FunctionDef) for number in _tried(each)}
    return {"left_out": [number for number in numbers if number not in run]}


def answer_said(answer: dict) -> str:
    """answer, as ``tried`` gives it, on a line of its own that opens with ``ANSWERED``, since the copy may print as it
    loads, and may leave its last line open."""
    return f"\n{ANSWERED}{json.dumps(answer)}\n"


def _tried(tree: ast.AST) -> list[int]:
    return [call.args[0].value for call in ast.walk(tree) if isinstance(call, ast.Call) and isinstance(call.func, ast.Name) and call.func.id == TRIED]


def _transformer_of(copy: str) -> type:
    """The class copy turns a story test into Mamba's examples with: the last it defines from Mamba's own."""
    spec = importlib.util.spec_from_file_location("story_test_tried", copy)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    try:
        spec.loader.exec_module(module)
    finally:
        del sys.modules[spec.name]
    made = [each for each in vars(module).values() if isinstance(each, type) and each.__module__ == spec.name and any(base.__name__ == _TRANSFORMER for base in each.__mro__[1:])]
    if not made:
        raise LookupError(f"it holds no class made from Mamba's {_TRANSFORMER}, which is what runs a story test")
    return made[-1]


if __name__ == "__main__":
    print(answer_said(tried(sys.argv[1], sys.stdin.read())))
