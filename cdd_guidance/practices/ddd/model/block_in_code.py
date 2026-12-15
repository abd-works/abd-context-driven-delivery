"""The class a building block a tool adds to an aggregate, or moves to it, is declared as in the code that declares the
aggregate's other classes, so the domain model never holds a block its code lacks: the tactics fidelity's format is the
code (cards 8cfd345b1482, aca5a0f9c732)."""

from __future__ import annotations

import ast
from collections import Counter
from pathlib import Path
from typing import TYPE_CHECKING

from cdd_guidance.practices.clean_engineering.model.base_class_model import Module, OoadClass
from cdd_guidance.practices.clean_engineering.model import joined_module_path
from cdd_guidance.practices.clean_engineering.model.class_move import ClassMove
from cdd_guidance.practices.clean_engineering.model.class_stereotypes import MODULE_LINE
from cdd_guidance.practices.clean_engineering.model.code_lines import CodeText
from cdd_guidance.practices.clean_engineering.model.python.python_imports import PythonImports, ReadImports
from cdd_guidance.practices.clean_engineering.model.type_imports import TypeImports
from cdd_guidance.practices.ddd.model.aggregate_parts import AggregateRuleBroken
from harness.graph.location import Location
from harness.markdown.format import Format

if TYPE_CHECKING:
    from cdd_guidance.practices.ddd.model.building_blocks import DomainClass
    from harness.graph.file_texts import FileTexts
    from harness.graph.graph import Node

# The building blocks a tool adds whose class the card writes whole, so code declares them beside the aggregate's
# classes as they are added: what a factory creates and what a specification judges are its members' types, and what an
# event carries its fields. An event with no card, which carries nothing yet, is declared once it does.
DECLARED_BESIDE_THE_AGGREGATE = ("Factory", "Specification", "DomainEvent")
# What a comment line opens with in the languages that declare a block.
_COMMENT_MARKS = ("#", "//")


class BlockInCode:
    """*BlockInCode* is a new building block of an aggregate as the code that declares the aggregate's classes declares
    it: its class, after the last of the classes that file declares of the aggregate, as the code's language writes a
    class, its stereotypes its decorators and the aggregate's place its doc comment."""

    def __init__(self, aggregate: Node, code: str) -> None:
        self._aggregate = aggregate
        # The code file, by its path from the project.
        self.code = code

    def declared(self, card: DomainClass, place: list[str]) -> None:
        """Declare card, the new block's card, as a class of the code just after the last class of the aggregate there,
        place the labels of the aggregate's contexts and its own name, and have the knowledge graph read the code
        again, as it reads a file a class was put in, so the block is joined to its class as a read of both files
        joins them. Each type the class names that the file does not have is imported, as for a member added
        (*TypeImports*), and each decorator as the file imports those of its other classes (``_decorator_imports``)."""
        last = self._last_class()
        format = Format.from_extension(Path(self.code).suffix).name
        written = OoadClass.from_graph_node(last, last.practice, self.code)._written_by(format)
        texts = written.persisted_on.file_texts
        lines = written.declaration_lines(texts, Location(self.code, last.source.start_line, self._end_with_comments(texts, last.source)))
        imports = TypeImports(written, format, lines.place)
        declared = self.class_lines(card, place, last.practice.formats.adapter_class(format))
        if any(line.startswith("export ") for line in lines.text):
            # Other files import the classes beside it, so they can import this one too.
            declared = [f"export {line}" if line.startswith(("class ", "abstract class ")) else line for line in declared]
        told, needed = imports.told([f"class {card.name}:", "    pass"], declared, False)
        marks = self._decorator_imports(card, told, texts) if format == "python" else []
        lines.put_after(told)
        imports.put_in(ReadImports([*needed.lines, *marks], needed.type_lines))
        texts.write_held()
        root = Path(self._aggregate.practice.reading.in_graph.source_root)
        document = self._aggregate.practice.reading.document_place(self._aggregate).file
        written.persisted_on.reads.refresh([str(root / self.code), str(root / document)], apart=False, checks=False)

    def _decorator_imports(self, card: DomainClass, lines: list[str], texts: FileTexts) -> list[str]:
        """The import of each decorator of lines, those of card's new Python class, that the code does not have, from
        the module it imports the decorators of its other classes from; none when it imports none of those, as code
        whose decorators are still to be given. Refused when that module, a file of the project, has no such decorator,
        since the code would not load (*AggregateRuleBroken*)."""
        root = Path(self._aggregate.practice.reading.in_graph.source_root)
        held = [line.rstrip("\r\n") for line in texts.of(root / self.code)]
        missing = [name for line in lines if line.startswith("@") and not PythonImports(held, self.code).has(name := line[1:])]
        module = _module_of_decorators("\n".join(held)) if missing else ""
        if not module:
            return []
        file = _file_of(root, self.code, module)
        given = PythonImports(file.read_text(encoding="utf-8").splitlines(), str(file)) if file is not None else None
        for name in missing:
            if given is not None and not given.has(name):
                raise AggregateRuleBroken(f"declaring {card.name} in {self.code}", f"its class is marked @{name}, and {file.relative_to(root).as_posix()}, which gives {self.code} the decorators of its other classes, has none of that name; write it there first")
        return [f"from {module} import {name}" for name in missing]

    def _last_class(self) -> Node:
        """The class the code declares last of the aggregate's blocks, each joined to its class by `isA`; refused when
        it declares none (*AggregateRuleBroken*), since the new block's class then has no place in it."""
        index = self._aggregate.practice.reading.in_graph.edge_index
        declared = [edge.child for part in index.direct_children(self._aggregate) for edge in index.leaving(part) if edge.kind == "isA" and edge.child.source is not None and edge.child.source.file == self.code]
        if not declared:
            raise AggregateRuleBroken(f"declaring a class of {self._aggregate.path}", f"{self.code} declares no class of {self._aggregate.path} to declare it after")
        return max(declared, key=lambda each: each.source.end_line)

    def _end_with_comments(self, texts: FileTexts, span: Location) -> int:
        """The last line of the comments written just under the class at span, which are its own; the class's last line
        when none is, or when they stand just over what comes next, whose comments they are then."""
        lines = texts.of(Path(self._aggregate.practice.reading.in_graph.source_root) / self.code)
        end = span.end_line
        while end < len(lines) and lines[end].strip().startswith(_COMMENT_MARKS):
            end += 1
        return end if end == len(lines) or not lines[end].strip() else span.end_line

    @staticmethod
    def class_lines(card: DomainClass, place: list[str], adapter: type) -> list[str]:
        """card as adapter, the code's language's model, writes its class (``render_class``), in a module at place:
        the blank lines that part it from the class above first."""
        model = adapter()
        module = model.load_module(Module(joined_module_path(place), 1))
        return model.render_class(card.write_into(module, place), [], model)

    def checked(self) -> BlockInCode:
        """This block's place in the code, once the code is found to declare a class of the aggregate to put it after,
        before any line is written (*AggregateRuleBroken*)."""
        self._last_class()
        return self


class BlockClassMove:
    """*BlockClassMove* is a building block's class moved with its card to the code that declares the classes of another
    aggregate, since a read joins a block to its aggregate by the folder of its code: the class as it stands, its
    `Module:` line naming the aggregate it joins, and each import of it written again (*ClassMove*). declared is the
    class the code declares the block as; code the file it goes to."""

    def __init__(self, declared: Node, code: str) -> None:
        self._declared = OoadClass.from_graph_node(declared, declared.practice)
        self._move = ClassMove(self._declared, code)

    @property
    def files(self) -> list[str]:
        """Each code file the move may write (``ClassMove.files``)."""
        return self._move.files

    def checked(self) -> BlockClassMove:
        """This move, once nothing refuses the class's before a line is written (*ClassNotMovable*)."""
        self._move.checked()
        return self

    def made(self, left: list[str], joined: list[str]) -> None:
        """Write the move, the labels of the aggregate the block left and of the one it joined, each outermost first,
        naming the place its doc comment says it is kept in; the knowledge graph then holds each code file as it
        reads now."""
        self._module_line_written(left, joined)
        self._move.made()

    def _module_line_written(self, left: list[str], joined: list[str]) -> None:
        """Write joined in place of left on the line of the class's doc comment that names its modules, when it has
        one."""
        place = self._declared._graph_node.source
        root = Path(self._declared._graph_node.practice.reading.in_graph.source_root)
        code = CodeText(self._declared.persisted_on.file_texts, root, place.file, self._declared._written_by(self._declared.lines_format))
        lines = list(code.of(root / place.file))
        named, names = (f"{MODULE_LINE} {joined_module_path(each)}" for each in (left, joined))
        at = next((at for at in range(place.start_line - 1, place.end_line) if named in lines[at]), None)
        if at is None:
            return
        lines[at] = lines[at].replace(named, names)
        code.write(root / place.file, lines)


def _module_of_decorators(text: str) -> str:
    """The module text, Python code, imports most of the decorators of its classes from, as it writes it; empty when it
    imports none."""
    tree = ast.parse(text)
    marks = {mark.id for each in ast.walk(tree) if isinstance(each, ast.ClassDef) for mark in each.decorator_list if isinstance(mark, ast.Name)}
    modules = Counter("." * each.level + (each.module or "") for each in tree.body if isinstance(each, ast.ImportFrom) for alias in each.names if (alias.asname or alias.name) in marks)
    return modules.most_common(1)[0][0] if modules else ""


def _file_of(root: Path, code: str, module: str) -> Path | None:
    """The file of the project at root that code, a file of it, imports as module; none for a library's."""
    level = len(module) - len(module.lstrip("."))
    folder = (root / code).parents[level - 1] if level else root
    path = folder.joinpath(*[part for part in module.lstrip(".").split(".") if part])
    return next((file for file in (path.with_name(f"{path.name}.py"), path / "__init__.py") if file.is_file()), None)
