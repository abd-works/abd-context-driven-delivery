"""Where a bracket of source text closes, and what a function a module's text declares writes: the return type its
signature names and its body, in Python or a script language. The call resolver reads a function this way where no
class model holds it, such as one declared inside a block."""
import re
from typing import Iterator

_PYTHON_DEF = re.compile(r"(?m)^(?P<indent>[ \t]*)(?:async[ \t]+)?def[ \t]+(?P<name>[^\W\d]\w*)[ \t]*\(")
_SCRIPT_FUNCTION = re.compile(
    r"(?<![\w$.])(?:(?P<keyword>function\s*\*?\s*)|(?:const|let|var)\s+)(?P<name>[A-Za-z_$][\w$]*)\s*"
    r"(?(keyword)(?:<[^>()]*>)?\s*|=\s*(?:async\s*)?)\("
)
_ARROW = re.compile(r"\s*=>\s*")
_SIGNATURE_END = re.compile(r"[ \t]*(?:->[ \t]*([^:\n]+?))?[ \t]*:")
_QUOTES = frozenset("'\"`")


def closing_bracket(code: str, opening: int) -> "int | None":
    """Where the bracket that opens at opening closes, skipping strings; none when it does not close."""
    depth = 0
    position = opening
    quote = ""
    while position < len(code):
        character = code[position]
        if quote:
            if character == "\\":
                position += 1
            elif character == quote:
                quote = ""
        elif character in _QUOTES:
            quote = character
        elif character in "([{":
            depth += 1
        elif character in ")]}":
            depth -= 1
            if depth == 0:
                return position
        position += 1
    return None


def declared_functions(text: str, is_script: bool) -> "dict[str, re.Match]":
    """Where text first declares each function, by its name, found in one read of the text: a Python `def`, or a
    script `function` or a variable assigned an arrow or function."""
    first: dict[str, re.Match] = {}
    for declared in (_SCRIPT_FUNCTION if is_script else _PYTHON_DEF).finditer(text):
        first.setdefault(declared.group("name"), declared)
    return first


def python_function(text: str, declared: re.Match) -> "tuple[str, str] | None":
    """The return type the Python function text declares where declared matched writes, and its body's lines."""
    closing = closing_bracket(text, declared.end() - 1)
    signature = _SIGNATURE_END.match(text, closing + 1) if closing is not None else None
    if signature is None:
        return None
    indent = len(declared.group("indent"))
    body = []
    for line in _lines_after(text, signature.end()):
        if line.strip() and len(line) - len(line.lstrip()) <= indent:
            break
        body.append(line)
    return (signature.group(1) or "").strip(), "\n".join(body)


def script_function(text: str, declared: re.Match) -> "tuple[str, str] | None":
    """The return type the script function text declares where declared matched writes, `function opened(): Promise<{
    page: FilesPage }> {` or `const opened = async (): Promise<Page> => {`, and its body's block."""
    closing = closing_bracket(text, declared.end() - 1)
    if closing is None:
        return None
    position = _past(text, closing + 1, " \t")
    hint = ""
    if text[position:position + 1] == ":":
        hint, position = _script_return_type(text, position + 1)
    arrow = _ARROW.match(text, position)
    if arrow is not None:
        position = arrow.end()
    position = _past(text, position, " \t\n")
    if text[position:position + 1] != "{":
        return hint, ("return " + text[position:text.find("\n", position)]) if arrow is not None else ""
    body_end = closing_bracket(text, position)
    return hint, text[position + 1:body_end] if body_end is not None else ""


def _lines_after(text: str, position: int) -> "Iterator[str]":
    """Each line of text after the one position is on, read one at a time, so a body near the top of a big file does not
    copy the rest of it."""
    start = text.find("\n", position)
    while start != -1:
        end = text.find("\n", start + 1)
        yield text[start + 1:end if end != -1 else len(text)].removesuffix("\r")
        start = end


def _past(text: str, position: int, spaces: str) -> int:
    """The first position from position whose character is none of spaces."""
    while position < len(text) and text[position] in spaces:
        position += 1
    return position


def _script_return_type(text: str, start: int) -> "tuple[str, int]":
    """The return type written from start, up to the body's brace or arrow: an object type's braces are part of it."""
    depth = 0
    position = start
    while position < len(text):
        if depth == 0 and _type_ends_at(text, start, position):
            break
        depth += _depth_change(text, position)
        position += 1
    return text[start:position].strip(), position


def _type_ends_at(text: str, start: int, position: int) -> bool:
    """Whether a return type written from start ends at position, outside any bracket: at an arrow, or at a brace
    that opens the body rather than an object type, since the type before it is complete."""
    if text.startswith("=>", position):
        return True
    if text[position] != "{":
        return False
    written = text[start:position].strip()
    return bool(written) and not written.endswith(("|", "&", ":", "<", ","))


def _depth_change(text: str, position: int) -> int:
    """How the bracket at position changes the depth of a return type: one deeper for an opening one, one shallower
    for a closing one, where the `>` of an arrow `=>` closes nothing."""
    character = text[position]
    if character in "<({[":
        return 1
    if character in ")}]" or (character == ">" and text[position - 1] != "="):
        return -1
    return 0
