"""Mamba run on the Python CDD runs on. Mamba 0.11.3, its last release, reads a string in a spec's syntax tree as
``ast.Constant.s``, an alias Python 3.14 removed in favour of ``.value``, so on 3.14 every spec file fails to load
(``AttributeError: 'Constant' object has no attribute 's'``). ``scripts/test.ps1`` runs Mamba through this module, and
``story_test`` takes the alias back before it loads Mamba, so the specs run on 3.12 and 3.14 alike."""

from __future__ import annotations

import ast


class _StringConstantKind(type):
    """What ``isinstance(node, ast.Str)`` asked before 3.14: is the node a constant holding a string."""

    def __instancecheck__(cls, node: object) -> bool:
        return isinstance(node, ast.Constant) and isinstance(node.value, str)


class _Str(metaclass=_StringConstantKind):
    """``ast.Str`` as Python before 3.14 had it: making one makes an ``ast.Constant`` holding the string."""

    def __new__(cls, s: str, **fields: object) -> ast.Constant:  # type: ignore[misc]
        return ast.Constant(value=s, **fields)


def restore_constant_s() -> None:
    """Give ``ast`` back what Mamba reads that Python 3.14 removed: ``Constant.s``, the alias of its ``value``, and
    ``ast.Str``, which Mamba both builds string nodes with and checks nodes against. Nothing where the Python has them."""
    if not hasattr(ast.Constant, "s"):
        ast.Constant.s = property(lambda node: node.value, lambda node, value: setattr(node, "value", value))  # type: ignore[attr-defined]
    if not hasattr(ast, "Str"):
        ast.Str = _Str  # type: ignore[attr-defined]


def main() -> None:
    """Run Mamba's own command line, with the alias it reads in place."""
    restore_constant_s()
    from mamba.cli import main as mamba_main

    mamba_main()


if __name__ == "__main__":
    main()
