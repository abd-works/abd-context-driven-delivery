"""One spec render for every language - the walk and the body rule; a language only spells the lines."""

from __future__ import annotations

import ast
import itertools
import re
import textwrap
from typing import Callable, Iterable, List, Optional, Tuple, Union

from cdd_guidance.practices.source_code import CallGraph
from cdd_guidance.practices.source_code import CODE_LANGUAGES, JAVASCRIPT, PYTHON, TYPESCRIPT, BraceCall, CodeBody, CodeLanguage, InsideLines, WrittenBlock
from harness.graph.graph import Graph

from cdd_guidance.practices.bdd.model.spec_reshape import SpecReshape
from harness.guidance.practice_formats import Reshaped, Written
from cdd_guidance.practices.bdd.model.bdd_model import BddModel
from cdd_guidance.practices.bdd.model.block_links import links_read, links_written
from cdd_guidance.practices.bdd.model.nodes import Context, Description, Observation
from cdd_guidance.practices.bdd.model.spec_source import SIGNATURE

_SPEC = "spec"
# The module mamba's blocks are imported from.
_MAMBA = "mamba"
_MAMBA_BLOCKS = {"description": "description", "describe": "description", "context": "context", "it": "it", "_it": "it"}
# Playwright names its blocks through `test`: `test.describe(...)`, `test.describe.serial(...)`, and `test(...)`.
_SCRIPT_BLOCK = re.compile(
    r"(?<![.\w])(?:test\.)?(describe|context|it|test)(?:\.(?:serial|parallel|only|skip|fixme))?\s*\(\s*(['\"`])((?:\\.|(?!\2).)*)\2"
)

# (first line, last line, read) for one child block; read(lead, order) builds the child's node.
ChildBlock = Tuple[int, int, Callable[[List[str], int], object]]
BehaviorBlock = Union[Description, Context, Observation]
# The block a read block is added under: the spec itself for an outermost describe.
ParentBlock = Union[BddModel, Description, Context]


# The name of the describe a nested block is read inside when it is read standing alone (``block_read``), which no
# render writes.
_HELD_ALONE = "a block read alone"


def _blank_top(lead: List[str]) -> List[str]:
    """The blank lines lead opens with: the space between a block and what is above it, which belongs to its place."""
    count = next((at for at, line in enumerate(lead) if line.strip()), len(lead))
    return lead[:count]


def _laid_out(lead: List[str], gap: Optional[List[str]]) -> List[str]:
    """lead, the lines a block was read with above it, opening with gap, the blank lines of the place it now sits in,
    in place of its own; lead as read when its place has none."""
    return lead if gap is None else gap + lead[len(_blank_top(lead)):]


class UnreadableSpec(ValueError):
    """A spec file that is not valid code. Read as an empty spec, a render over it would replace every test body."""

    def __init__(self, language: str, error: SyntaxError) -> None:
        super().__init__(f"the {language} spec does not parse (line {error.lineno}: {error.msg}); fix it before reading or rendering over it")
        self.line = error.lineno


class KeptLines:
    """The lines one language keeps for another: a body written in another language stands in a spec as comments under
    a note naming that language (``CodeBody.lines_in``), and a realization's call graph stands in an `it` as comments
    above its signature marker. Read back, the comments are the other language's body again, or the call graph, so a
    spec taken to another language and back is not wrapped in a second layer of comments."""

    def __init__(self, language: CodeLanguage, own_lines: Iterable[str] = ()) -> None:
        self._language = language
        # The lines the language writes around what it keeps: its signature markers, or its default imports.
        self._own_lines = {line.strip() for line in own_lines}
        self._notes = {
            language.comment(f"{other.name} body to translate:"): other for other in CODE_LANGUAGES if other is not language
        }

    def body(self, text: str) -> CodeBody:
        """The body text holds: the other language's when it is that body kept as comments, else this language's."""
        lines = [line.strip() for line in text.splitlines() if line.strip() and line.strip() not in self._own_lines]
        other = self._notes.get(lines[0]) if lines else None
        if other is None or not self._all_comments(lines):
            return CodeBody(text, self._language)
        return CodeBody("\n".join(self._uncommented(lines[1:])), other)

    def call_graph(self, text: str) -> Optional[CallGraph]:
        """The call graph a realization wrote as comments above the signature marker; none when the lines are a test
        body, a body kept for another language, or have no marker."""
        written = [line.strip() for line in text.splitlines() if line.strip()]
        comments = [line for line in written if line not in self._own_lines]
        if not comments or len(comments) == len(written) or comments[0] in self._notes or not self._all_comments(comments):
            return None
        return CallGraph().read("\n".join(self._uncommented(comments)))

    def _all_comments(self, lines: List[str]) -> bool:
        return all(line.startswith(self._language.line_comment) for line in lines)

    def _uncommented(self, lines: List[str]) -> List[str]:
        """Each comment line without its comment sign and the one space after it, its own indent kept."""
        sign = self._language.line_comment
        return [line[len(sign) :].removeprefix(" ") for line in lines]


class CodeBddModel(BddModel):
    """A spec written as code. Python, TypeScript and JavaScript only spell the lines."""

    language: CodeLanguage

    def __init__(self, graph: Optional[Graph] = None) -> None:
        super().__init__(graph)
        self._kept_lines = KeptLines(self.language, (self.marker_line(), self.language.comment(SIGNATURE)))
        self._kept_preamble = KeptLines(self.language, self.default_imports())

    def parse(self, text: str, file: str = "") -> "CodeBddModel":
        self.check_readable(text)
        return self.parse_code(text)

    def spec_read(self, lines: List[str], numbered_from: int = 1) -> "CodeBddModel":
        """The spec lines write, read by a model of this language made for it alone, which renders it again, lines'
        first numbered numbered_from."""
        read = type(self)().parse_code("\n".join(lines), numbered_from)
        read.read_in = read
        return read

    def check_readable(self, text: str) -> None:
        """Raise UnreadableSpec when text is not valid code in this language. A language with no syntax check accepts any text."""

    def render(self, canonical: BddModel, written: Written = Written()) -> str:
        # The previous file is read once per render and consulted for any block the canonical spec
        # did not read in this language.
        self._kept = type(self)().parse(written.previous) if written.previous else type(self)()
        spec_lines = self._written(canonical, ())
        preamble = canonical.preamble.in_language_of(self._kept.preamble, self.language)
        # WHY: imports from another language name nothing this file can load, so only this language's are kept.
        own = preamble.lines_in(self.language, "", "") if preamble.language is self.language else []
        as_read = spec_lines.inside_for(preamble) if spec_lines is not None and own else None
        # Another language's imports stay as a note under this language's, so the trip back finds them.
        lines = as_read if as_read is not None else (own or self.default_imports() + preamble.lines_in(self.language, "", ""))
        for index, description in enumerate(canonical.descriptions):
            lines = lines + self._render_block(description, (), first=False, gap=self._gap_read(canonical, index))
        if spec_lines is not None:
            return "\n".join(lines + spec_lines.closing)
        lines.extend(self.top_level_gap() + self._foreign(canonical.written and canonical.written.closing_body, ""))
        return "\n".join(lines).strip("\n") + "\n"

    def block_read(self, lines: List[str], numbered_from: int = 1) -> Optional[BehaviorBlock]:
        """The describe, context or `it` lines open with, read by this language standing alone at whatever depth its
        file nests it, each line it holds numbered at its file's line, lines' first numbered numbered_from; none when
        they open no block. A nested
        block is read inside a describe of its own, which no render writes. The block keeps this model, which renders
        it again (``block_rendered``)."""
        nested = bool(lines) and lines[0][:1].isspace()
        held = [self.block_open("description", _HELD_ALONE), *lines, *self.block_close()] if nested else list(lines)
        # The describe a nested block is read inside is written on the line before lines' first.
        self.parse_code("\n".join(held), numbered_from=numbered_from - 1 if nested else numbered_from)
        top = self.descriptions[0] if self.descriptions else None
        block = next(iter(top.children_in_order()), None) if nested and top is not None else top
        if block is None:
            return None
        block.read_in = self
        return block

    def block_rendered(self, block: Union[BddModel, BehaviorBlock]) -> List[str]:
        """block rendered as a render of its whole spec writes it: the whole spec, or a block from its heading down at
        the depth its heading was read at, the lines that lead into it left to what is above it."""
        if isinstance(block, BddModel):
            return self.render(block).splitlines()
        self._kept = type(self)()
        heading = block.written.heading[0] if block.written is not None else ""
        depth = (len(heading) - len(heading.lstrip())) // len(self.language.indent)
        lines = self._render_block(block, ("",) * depth, first=True)
        while lines and not lines[0].strip():
            lines.pop(0)
        return lines

    def _render_block(self, node: BehaviorBlock, parents: tuple, first: bool, gap: Optional[List[str]] = None) -> List[str]:
        """Written in this language under the same name: every line as read, the blank lines above it those of its
        place, gap, when its holder was read with one there; renamed since it was read in this language: every line as
        read but its heading, spelled again with its new name (``_heading``). Otherwise the generic spelling."""
        path = parents + (node.name,)
        indent, inner = self._indents(path)
        written = self._written(node, path) or self._written_before_renamed(node)
        if written is not None:
            opened, closing, closed = _laid_out(written.lead, gap) + self._heading(node, written), written.closing, written.close
        else:
            opened = self._gap(len(parents), first) + self._foreign(node.written and node.written.lead_body, indent)
            opened.append(f"{indent}{self.block_open(self._kind(node, len(parents)), node.name)}")
            closing = self._foreign(node.written and node.written.closing_body, inner)
            closed = [f"{indent}{line}" for line in self.block_close()]
        opened.extend(f"{inner}{self.language.comment(line)}" for line in links_written(node))
        if isinstance(node, Observation):
            return opened + self._render_body(node, path, written) + closed
        return opened + self._render_inside(node, path, written) + closing + closed

    def _render_body(self, observation: Observation, path: tuple, written: Optional[WrittenBlock]) -> List[str]:
        inner = self._indents(path)[1]
        kept = self._kept.node_at(path)
        body = observation.body.in_language_of(kept.body if isinstance(kept, Observation) else CodeBody(), self.language)
        as_read = written.inside_for(body) if written is not None else None
        if as_read is not None:
            return as_read
        if body.is_empty and written is not None and self._kept_lines.call_graph("\n".join(written.inside)) == observation.call_graph:
            return written.inside
        if body.language is self.language:
            return body.lines_in(self.language, inner, self.marker_line())
        scaffold = self._realization(observation) if body.is_empty else []
        return [f"{inner}{line}" for line in scaffold] + body.lines_in(self.language, inner, self.marker_line())

    def _indents(self, path: tuple) -> Tuple[str, str]:
        """The indent of the block at this path, and of the lines inside it."""
        return self.language.indent * (len(path) - 1), self.language.indent * len(path)

    def default_imports(self) -> List[str]:
        raise NotImplementedError(f"{type(self).__name__} must spell default_imports")

    def blocks_imported(self, text: str) -> str:
        """text, a spec in this language, with every name its blocks open imported, so a block a node edit added, such
        as a context, does not stop the spec loading; text as it is in a language whose blocks need no import."""
        return text

    def top_level_gap(self) -> List[str]:
        return [""]

    def block_open(self, kind: str, name: str) -> str:
        raise NotImplementedError(f"{type(self).__name__} must spell block_open")

    def block_close(self) -> List[str]:
        return []

    def empty_block(self) -> List[str]:
        return []

    def marker_line(self) -> str:
        return self.language.comment(SIGNATURE)

    def _read_block(self, node: Union[BddModel, BehaviorBlock], inside: Tuple[int, int], children: List[ChildBlock]) -> List[str]:
        """Read the lines inside one block: setup before the first child, each child with the lines above it,
        and return the lines after the last child. Every line between two children belongs to the child below it, and
        the comment and blank lines right above the first child belong to that child (``_comment_above_first``)."""
        if not isinstance(node, BddModel):
            inside = (inside[0] + links_read(node, self._lines[slice(*inside)]), inside[1])
        setup, leads, closing = InsideLines(self._lines, inside).split([(first, last) for first, last, _ in children])
        if children:
            setup, leads[0] = self._comment_above_first(setup, leads[0])
        node.setup = self._kept_lines.body("\n".join(setup))
        node.written.inside = setup
        node.read_gaps = [_blank_top(lead) for lead in leads]
        for order, ((_first, _last, read), lead) in enumerate(zip(children, leads), 1):
            read(lead, order)
        return closing

    def _gap_read(self, holder: Union[BddModel, Description, Context], index: int) -> Optional[List[str]]:
        """The blank lines holder was read with above the block at index among those it holds, when it was read in this
        language: for a block past those it was read with, put in since, those above its last, or the gap this language
        leaves when it held one block or none; none for a holder read in another format, as a spec read from markdown
        is."""
        written = holder.written
        if written is None or written.language is not self.language:
            return None
        if index < len(holder.read_gaps):
            return holder.read_gaps[index]
        if len(holder.read_gaps) > 1:
            return holder.read_gaps[-1]
        return self._gap(0 if isinstance(holder, BddModel) else 1, first=index == 0 and not self._statements(written.inside))

    def _statements(self, lines: List[str]) -> List[str]:
        """What each of lines says besides a comment, blank lines and whole comments left out."""
        said = (line.split(self.language.line_comment)[0].strip() for line in lines)
        return [line for line in said if line]

    def block_indented(self, block: BehaviorBlock, depth: int) -> None:
        """Have the lines block and every block under it were read with stand at depth levels, the indent of the place
        block was moved to, each line by as much; a line that does not open with block's own indent is inside a text
        of several lines, and stays as it is."""
        first = block.written.heading[0]
        was, now = first[: len(first) - len(first.lstrip())], self.language.indent * depth
        pending = [block]
        while pending:
            each = pending.pop()
            pending.extend(each.children_blocks())
            for part in ("lead", "heading", "inside", "closing", "close"):
                lines = getattr(each.written, part)
                setattr(each.written, part, [now + line[len(was):] if line.strip() and line.startswith(was) else line for line in lines])

    def _numbered_from(self, first: int) -> None:
        """Number every block this spec read at the lines of its file, the text it read starting at line first of the
        file: the read numbers each block from 1, the text's first line."""
        for node in self.behavior_nodes():
            node.line, node.end_line = node.line + first - 1, node.end_line + first - 1

    def _kept_for_translation(self, body: CodeBody) -> bool:
        """Whether body, as this language's file was read, is a body of another language kept there for translation, as
        comments under its note (*KeptLines* ``body``)."""
        return body.language is not None and body.language is not self.language

    def _comment_above_first(self, setup: List[str], lead: List[str]) -> Tuple[List[str], List[str]]:
        """setup, and the lines above a block's first child, with the comment lines written right above that child, and
        the blank lines above them, given to the child: a comment above a block is the block's, so it moves and is taken
        out with it. Comments the adapter reads as a body of another language kept for translation stay the setup they
        are (``_kept_for_translation``)."""
        at = len(setup)
        while at and setup[at - 1].strip().startswith(self.language.line_comment):
            at -= 1
        if at == len(setup) or self._kept_for_translation(self._kept_lines.body("\n".join(setup[at:]))):
            return setup, lead
        while at and not setup[at - 1].strip():
            at -= 1
        return setup[:at], setup[at:] + lead

    def _render_inside(self, node: Union[Description, Context], path: tuple, written: Optional[WrittenBlock]) -> List[str]:
        inner = self._indents(path)[1]
        kept = self._kept.node_at(path)
        body = node.setup.in_language_of(kept.setup if kept is not None else CodeBody(), self.language)
        as_read = written.inside_for(body) if written is not None and body.language is self.language else None
        setup = as_read if as_read is not None else body.lines_in(self.language, inner, "")
        children, statements = node.children_in_order(), self._statements(setup)
        if children and statements and statements == self.empty_block():
            # What the language writes in a block that holds nothing, such as `pass`, goes once it holds a block.
            setup = []
        lines = list(setup)
        for index, child in enumerate(children):
            lines.extend(self._render_block(child, path, first=index == 0 and not setup, gap=self._gap_read(node, index)))
        if children or statements:
            return lines
        return lines + [f"{inner}{line}" for line in self.empty_block()]

    def _written(self, node: Union[BddModel, BehaviorBlock], path: tuple) -> Optional[WrittenBlock]:
        """The node's own lines when it was read in this language, else the previous file's for the same block at the
        same place, whose lines stand at its indent."""
        name = path[-1] if path else _SPEC
        kept = self._kept.node_at(path)
        for written in (node.written, kept.written if kept is not None else None):
            if written is not None and written.is_in(self.language, name):
                return written
        return None

    def _written_before_renamed(self, node: BehaviorBlock) -> Optional[WrittenBlock]:
        """The block node was read as in this language under the name it had before a rename, which keeps every line
        but its heading; none for a block read elsewhere, under no block it opened as, or written on one line, whose
        heading holds its body."""
        written = node.written
        if written is None or written.language is not self.language or written.inline or not node.opened_as:
            return None
        return written

    def _heading(self, node: BehaviorBlock, written: WrittenBlock) -> List[str]:
        """The heading node is written with: as read while it keeps its name, else opened as the block it was read as,
        such as `with describe(...)`, under its new name, at the heading's indent."""
        if written.key == node.name:
            return written.heading
        first = written.heading[0]
        return [f"{first[:len(first) - len(first.lstrip())]}{self.block_open(node.opened_as, node.name)}"]

    def _gap(self, depth: int, first: bool) -> List[str]:
        if depth == 0:
            return self.top_level_gap()
        return [] if first else [""]

    def _foreign(self, written_part: Optional[CodeBody], indent: str) -> List[str]:
        """Lines another language wrote around a block, commented out so nothing is lost."""
        if written_part is None or written_part.language is None:
            return []
        return KeptLines(written_part.language).body(written_part.text).lines_in(self.language, indent, "")

    def _kind(self, node: BehaviorBlock, depth: int) -> str:
        if isinstance(node, Observation):
            return "it"
        return "description" if depth == 0 else "context"

    def _realization(self, observation: Observation) -> List[str]:
        """The realization call graph for an it nobody has written: surface lines, then calls, as comments."""
        graph = textwrap.dedent(observation.call_graph.block()).splitlines()
        lines = [f"-> {surface}" for surface in observation.surface_lines] + graph
        return [self.language.comment(line) for line in lines]

    def _body(self, text: str) -> CodeBody:
        marker = text.strip() in {self.marker_line(), self.language.comment(SIGNATURE)}
        return CodeBody("", self.language) if marker else self._kept_lines.body(text)

    def _read_observation(self, observation: Observation, inside: List[str]) -> Observation:
        """What an `it` holds inside: its realization's call graph when its lines are comments above the signature
        marker, else its test body; the links it opens with are its own (``links_read``)."""
        inside = inside[links_read(observation, inside):]
        observation.written.inside = inside
        text = "\n".join(inside)
        call_graph = self._kept_lines.call_graph(text)
        if call_graph is None:
            observation.body = self._body(text)
        else:
            observation.call_graph = call_graph
        return observation

    def _inline(self, node: BehaviorBlock, written: WrittenBlock, inline: str) -> BehaviorBlock:
        """A block written on one line: the line is its heading and holds its body."""
        node.written = written
        node.written.inline = inline
        if isinstance(node, Observation):
            node.body = self._body(inline)
        else:
            node.setup = CodeBody(inline, self.language)
        return node

    def _read_spec(self, lines: List[str], children: List[ChildBlock]) -> None:
        """The whole file as one block: the preamble above the first description, then the descriptions,
        then whatever follows the last one. An it outside every describe stays text."""
        self.descriptions = []
        self.written = WrittenBlock(self.language, _SPEC, [])
        self.written.closing = self._read_block(self, (0, len(lines)), children)
        self.preamble, self.setup = self._kept_preamble.body("\n".join(self.written.inside)), CodeBody()


class PythonBddModel(CodeBddModel):
    """Mamba specs: `with description(...)`, `with context(...)`, `with it(...)` blocks."""

    language = PYTHON
    # The spec files this model reads.
    suffixes = language.suffixes

    def check_readable(self, text: str) -> None:
        try:
            ast.parse(text)
        except SyntaxError as error:
            raise UnreadableSpec(self.language.name, error) from error

    def parse_code(self, text: str, numbered_from: int = 1) -> "PythonBddModel":
        """The describe tree of a mamba spec, each block numbered at the lines it is written on, text's first line
        numbered numbered_from. The graph scan reads every spec file this way and still records the source facts of one
        that does not parse, so such a file reads as a spec with no describe tree; `parse` refuses it."""
        try:
            tree = ast.parse(text)
        except SyntaxError:
            return self
        self._lines = text.split("\n")
        descriptions = [statement for statement in tree.body if self._block_kind(statement) == "description"]
        self._read_spec(self._lines, self._child_blocks(descriptions, self))
        self._numbered_from(numbered_from)
        return self

    def reshape(self, rendered: str, existing: str) -> Reshaped:
        """rendered, a describe tree, written onto existing, a mamba spec already there, which keeps every line it holds."""
        return SpecReshape(self.language, python_kinds=_MAMBA_BLOCKS).onto(existing, rendered)

    def default_imports(self) -> List[str]:
        return ["from mamba import description, context, it", "from expects import expect"]

    def blocks_imported(self, text: str) -> str:
        """text, a mamba spec, with each mamba name its blocks open that it neither imports nor defines added to its
        import from mamba: among the names in their order when the import lists them in order, else after them, on a
        line of its own when the import is written over several lines, every line and comment it had kept. A spec that
        imports nothing from mamba imports the names on a line of its own after its other imports. A spec that imports
        everything from mamba (``from mamba import *``) needs no name added, and one that does not parse is left as it
        is, for ``check_readable`` refuses it."""
        try:
            tree = ast.parse(text)
        except SyntaxError:
            return text
        from_mamba = [each for each in tree.body if isinstance(each, ast.ImportFrom) and each.module == _MAMBA and not each.level]
        missing = sorted(_mamba_names_opened(tree) - _names_bound(tree))
        if not missing or any(alias.name == "*" for each in from_mamba for alias in each.names):
            return text
        lines = text.splitlines(keepends=True)
        ending = "\r\n" if "\r\n" in text else "\n"
        if not from_mamba:
            return "".join(_mamba_import_put(lines, tree, missing, ending))
        return "".join(_MambaImport(lines, from_mamba[0], ending).extended(missing))

    def top_level_gap(self) -> List[str]:
        return ["", ""]

    def block_open(self, kind: str, name: str) -> str:
        return f'with {kind}("{_escape(name)}"):'

    def empty_block(self) -> List[str]:
        return ["pass"]

    def marker_line(self) -> str:
        return f"pass  {self.language.comment(SIGNATURE)}"

    def _child_blocks(self, statements: List[ast.stmt], parent: ParentBlock) -> List[ChildBlock]:
        return [
            (statement.lineno - 1, statement.end_lineno - 1, self._reader(statement, parent))
            for statement in statements
            if self._block_kind(statement)
        ]

    def _reader(self, statement: ast.With, parent: ParentBlock) -> Callable[[List[str], int], object]:
        """Adds the block under parent in its place among the children, then reads it."""
        kind, name = self._block_kind(statement), statement.items[0].context_expr.args[0].value
        return lambda lead, order: self._node(statement, parent.add_child(kind, name, order), lead)

    def _block_kind(self, statement: ast.stmt) -> str:
        if not isinstance(statement, ast.With) or not statement.items:
            return ""
        call = statement.items[0].context_expr
        if not (isinstance(call, ast.Call) and isinstance(call.func, ast.Name) and call.args):
            return ""
        if not (isinstance(call.args[0], ast.Constant) and isinstance(call.args[0].value, str)):
            return ""
        return _MAMBA_BLOCKS.get(call.func.id, "")

    def _node(self, statement: ast.With, node: BehaviorBlock, lead: List[str]) -> BehaviorBlock:
        """One `with <block>("name"):` statement read into the Description, Context, or Observation added for it."""
        node.line, node.end_line = statement.lineno, statement.end_lineno
        node.opened_as = statement.items[0].context_expr.func.id
        if statement.body[0].lineno == statement.lineno:
            source = "\n".join(self._lines)
            inline = "\n".join(ast.get_source_segment(source, inner) or "" for inner in statement.body)
            whole = WrittenBlock(self.language, node.name, self._lines[statement.lineno - 1 : statement.end_lineno])
            whole.lead = lead
            return self._inline(node, whole, inline)
        heading_last = self._heading_last(statement)
        inside = (heading_last + 1, statement.end_lineno)
        node.written = WrittenBlock(self.language, node.name, self._lines[statement.lineno - 1 : heading_last + 1])
        node.written.lead = lead
        if isinstance(node, Observation):
            return self._read_observation(node, self._lines[slice(*inside)])
        node.written.closing = self._read_block(node, inside, self._child_blocks(statement.body, node))
        return node

    def _heading_last(self, statement: ast.With) -> int:
        """The last line of the `with ...:` opening; comments and blank lines below it belong to the body."""
        index = statement.body[0].lineno - 2
        lines = self._lines
        while index > statement.lineno - 1 and (not lines[index].strip() or lines[index].strip().startswith("#")):
            index -= 1
        return index


class TypeScriptBddModel(CodeBddModel):
    """Vitest / Jest specs: `describe(...)`, `it(...)`, `test(...)` blocks found by bracket matching."""

    language = TYPESCRIPT
    # The spec files this model reads.
    suffixes = language.suffixes

    def parse_code(self, text: str, numbered_from: int = 1) -> "TypeScriptBddModel":
        """The describe tree of a script spec, each block numbered at the lines it is written on, text's first line
        numbered numbered_from."""
        self._lines = text.split("\n")
        self._read_spec(self._lines, self._child_blocks(DescribeCalls(text).describes, self))
        self._numbered_from(numbered_from)
        return self

    def default_imports(self) -> List[str]:
        return ['import { describe, it } from "vitest";']

    def reshape(self, rendered: str, existing: str) -> Reshaped:
        """rendered, a describe tree, written onto existing, a script spec already there, which keeps every line it holds."""
        return SpecReshape(self.language, script_calls=DescribeCalls).onto(existing, rendered)

    def block_open(self, kind: str, name: str) -> str:
        call = kind if kind in ("it", "test") else "describe"
        return f'{call}("{_escape(name)}", () => {{'

    def block_close(self) -> List[str]:
        return ["});"]

    def _child_blocks(self, calls: List["DescribeCall"], parent: ParentBlock) -> List[ChildBlock]:
        return [(call.first_line, call.last_line, self._reader(call, parent)) for call in calls]

    def _reader(self, call: "DescribeCall", parent: ParentBlock) -> Callable[[List[str], int], object]:
        """Adds the call's block under parent in its place among the children, then reads it."""
        return lambda lead, order: self._node(call, parent.add_child(call.behavior_kind, call.name, order), lead)

    def _node(self, call: "DescribeCall", node: BehaviorBlock, lead: List[str]) -> BehaviorBlock:
        node.line, node.end_line = call.first_line + 1, call.last_line + 1
        node.opened_as = call.kind
        if call.is_inline:
            whole = WrittenBlock(self.language, call.name, call.whole_lines)
            whole.lead = lead
            return self._inline(node, whole, call.body)
        node.written = WrittenBlock(self.language, call.name, call.heading_lines)
        node.written.lead = lead
        node.written.close = call.close_lines
        if isinstance(node, Observation):
            return self._read_observation(node, call.inside_lines)
        node.written.closing = self._read_block(node, call.inside, self._child_blocks(call.children, node))
        return node


class JavaScriptBddModel(TypeScriptBddModel):
    """Vitest / Jest specs written in JavaScript: the describe tree is spelled as a TypeScript spec spells it, in
    `.spec.js` files, and a test body is JavaScript."""

    language = JAVASCRIPT
    suffixes = language.suffixes


class DescribeCall(BraceCall):
    """A `describe`, `context`, `it`, or `test` call read from a script spec: the call with its kind, the lines of the
    file it spans, from its start through its opening brace, its body, and its closing brace to its end, and the calls
    nested in its callback, which it adopts."""

    def __init__(self, text: str, match: re.Match, file_lines: List[str]) -> None:
        super().__init__(text, match.start(), match.group(3))
        self.kind = match.group(1)
        self.children: List[DescribeCall] = []
        self._file_lines = file_lines
        points = (self.start, self.brace, self.inner_end or 0, self.end - 1)
        self._start_line, self._brace_line, self._inner_end_line, self._end_line = (text.count("\n", 0, index) for index in points)

    @property
    def is_observation(self) -> bool:
        """True for an `it` or a `test`, whose callback is a test body."""
        return self.kind in {"it", "test"}

    @property
    def is_describe(self) -> bool:
        return self.kind == "describe"

    @property
    def behavior_kind(self) -> str:
        """The describe-tree block this call is inside another block: an observation for an `it` or a `test`, else a
        context."""
        return "it" if self.is_observation else "context"

    @property
    def first_line(self) -> int:
        """The index of the file line the call starts on."""
        return self._start_line

    @property
    def last_line(self) -> int:
        """The index of the file line the call ends on."""
        return self._end_line

    @property
    def is_inline(self) -> bool:
        """True when its callback opens and closes on one line."""
        return self._brace_line == self._inner_end_line

    @property
    def inside(self) -> Tuple[int, int]:
        """The indexes of the first line inside its callback and of the line its callback closes on."""
        return self._brace_line + 1, self._inner_end_line

    @property
    def whole_lines(self) -> List[str]:
        return self._file_lines[self._start_line : self._end_line + 1]

    @property
    def heading_lines(self) -> List[str]:
        """The lines from its start through its callback's opening brace."""
        return self._file_lines[self._start_line : self._brace_line + 1]

    @property
    def inside_lines(self) -> List[str]:
        return self._file_lines[slice(*self.inside)]

    @property
    def close_lines(self) -> List[str]:
        """The lines from its callback's closing brace to its end."""
        return self._file_lines[self._inner_end_line : self._end_line + 1]

    def encloses(self, other: "DescribeCall") -> bool:
        """True when other starts inside this call's callback."""
        return self.inner_end is not None and other.start <= self.inner_end

    def adopt(self, child: "DescribeCall") -> None:
        """Hold child as a call nested straight inside its callback."""
        self.children.append(child)


class DescribeCalls:
    """Every describe, context, it, and test call of a script spec whose parentheses and callback both close, each
    adopted by the innermost describe or context around it. A call inside a test body stays part of that body."""

    def __init__(self, text: str) -> None:
        lines = text.split("\n")
        found = (DescribeCall(text, match, lines) for match in _SCRIPT_BLOCK.finditer(text))
        self.roots: List[DescribeCall] = []
        open_calls: List[DescribeCall] = []
        inside_test_until = -1
        for call in (call for call in found if call.is_whole):
            if call.start < inside_test_until:
                continue
            while open_calls and not open_calls[-1].encloses(call):
                open_calls.pop()
            if open_calls:
                open_calls[-1].adopt(call)
            else:
                self.roots.append(call)
            if call.is_observation:
                inside_test_until = call.end
            else:
                open_calls.append(call)

    @property
    def describes(self) -> List[DescribeCall]:
        """The outermost describe calls: the spec's descriptions."""
        return [call for call in self.roots if call.is_describe]



def _escape(name: str) -> str:
    return name.replace("\\", "\\\\").replace('"', '\\"')


def _mamba_names_opened(tree: ast.Module) -> set:
    """The mamba names the blocks of tree open, such as context for `with context("..."):`."""
    calls = (item.context_expr for each in ast.walk(tree) if isinstance(each, ast.With) for item in each.items)
    return {call.func.id for call in calls if isinstance(call, ast.Call) and isinstance(call.func, ast.Name) and call.func.id in _MAMBA_BLOCKS}


def _names_bound(tree: ast.Module) -> set:
    """The names tree imports anywhere, or defines or assigns at its top."""
    imported = {alias.asname or alias.name.split(".")[0] for each in ast.walk(tree) if isinstance(each, (ast.Import, ast.ImportFrom)) for alias in each.names}
    defined = {each.name for each in tree.body if isinstance(each, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))}
    assigned = {target.id for each in tree.body if isinstance(each, ast.Assign) for target in each.targets if isinstance(target, ast.Name)}
    return imported | defined | assigned


class _MambaImport:
    """A spec's import from mamba, among the spec's lines, which takes the names a node edit's blocks open."""

    def __init__(self, lines: List[str], imported: ast.ImportFrom, ending: str) -> None:
        self._lines = lines
        self._imported = imported
        self._ending = ending
        self._first, self._last = imported.lineno - 1, imported.end_lineno - 1
        held = [alias.name for alias in imported.names]
        self._in_order = held == sorted(held)

    def extended(self, missing: List[str]) -> List[str]:
        """The spec's lines with the import naming missing as well: among its names when they are in order, else
        after them."""
        if self._first == self._last:
            return [*self._lines[:self._first], self._line_extended(missing), *self._lines[self._last + 1:]]
        return self._names_put_on_lines(missing)

    def _line_extended(self, missing: List[str]) -> str:
        """The import's one line naming missing as well, its parentheses, if it has them, and what follows it kept."""
        line, imported = self._lines[self._first], self._imported
        spelled = {alias.name: f"{alias.name} as {alias.asname}" if alias.asname else alias.name for alias in imported.names}
        names = sorted([*spelled, *missing]) if self._in_order else [*spelled, *missing]
        listed = ", ".join(spelled.get(name, name) for name in names)
        if "(" in line[imported.col_offset:imported.end_col_offset]:
            listed = f"({listed})"
        return f"{line[:imported.col_offset]}from {_MAMBA} import {listed}{line[imported.end_col_offset:]}"

    def _names_put_on_lines(self, missing: List[str]) -> List[str]:
        """The spec's lines with each of missing on a line of its own inside the import's parentheses, every line the
        import had kept as it was, with its comments."""
        lines, last = list(self._lines), self._imported.names[-1]
        put: dict = {}
        for name in missing:
            put.setdefault(self._place_of(name), []).append(name)
        if any(index >= last.end_lineno for index in put):
            lines[last.end_lineno - 1] = self._comma_after_last()
        for index in sorted(put, reverse=True):
            indent = self._indent_at(index)
            lines[index:index] = [f"{indent}{name},{self._ending}" for name in put[index]]
        return lines

    def _place_of(self, name: str) -> int:
        """The index of the line name goes before: the line of the first name after it, when the names are in order and
        that one has a line of its own, else the line after the last name, or that last name's own line when the
        closing parenthesis follows it there."""
        later = next((alias for alias in self._imported.names if alias.name > name), None) if self._in_order else None
        if later is not None and later.lineno - 1 > self._first:
            return later.lineno - 1
        last = self._imported.names[-1]
        return last.end_lineno if last.end_lineno - 1 < self._last else last.lineno - 1

    def _indent_at(self, index: int) -> str:
        """The indent of a name put before the line at index: that line's, the name's it goes before, or the last
        name's when it goes after them; four spaces when that name shares the opening parenthesis's line."""
        last = self._imported.names[-1]
        line_index = index if index < last.end_lineno else last.lineno - 1
        return re.match(r"\s*", self._lines[line_index]).group(0) if line_index != self._first else "    "

    def _comma_after_last(self) -> str:
        """The line of the import's last name with a comma after the name, so a name put after it is one more name."""
        last = self._imported.names[-1]
        line = self._lines[last.end_lineno - 1]
        if line[last.end_col_offset:].lstrip().startswith(","):
            return line
        return f"{line[:last.end_col_offset]},{line[last.end_col_offset:]}"


def _mamba_import_put(lines: List[str], tree: ast.Module, missing: List[str], ending: str) -> List[str]:
    """lines with an import of missing from mamba of its own: after the imports the spec opens with, else after its
    doc comment, else first."""
    statement = f"from {_MAMBA} import {', '.join(missing)}{ending}"
    opening = list(itertools.takewhile(lambda each: isinstance(each, (ast.Import, ast.ImportFrom)) or _is_doc_comment(each), tree.body))
    imports = [each for each in opening if isinstance(each, (ast.Import, ast.ImportFrom))]
    if imports:
        return lines[:imports[-1].end_lineno] + [statement] + lines[imports[-1].end_lineno:]
    if opening:
        return lines[:opening[0].end_lineno] + [ending, statement] + lines[opening[0].end_lineno:]
    return [statement, ending, *lines]


def _is_doc_comment(statement: ast.stmt) -> bool:
    return isinstance(statement, ast.Expr) and isinstance(statement.value, ast.Constant) and isinstance(statement.value.value, str)
