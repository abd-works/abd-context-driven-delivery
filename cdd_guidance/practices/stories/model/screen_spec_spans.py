"""ScreenSpecSpans. The call a browser story test (*ScreenSpecFile*) writes a story, a scenario or a step as, read from
its block for one edit: its words written again, and its steps moved or taken out, every other line as read. What an
edit adds is the person's to write there, since only they know how the page shows it."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any, List, Optional, Tuple

from cdd_guidance.practices.stories.model.brace_spans import BraceSpanAsRead, call_opened
from cdd_guidance.practices.stories.model.code_story_map import unescaped
from cdd_guidance.practices.stories.model.story_writing import StoryWriting

_WORDS = r"(?P<q>['\"`])(?P<words>(?:\\.|(?!(?P=q)).)*)(?P=q)(?=\s*[,)])"
# A value a name or a step says from a loop over an outline's examples, `${row.kind}`, by the column it is.
_VALUE = re.compile(r"\$\{[^{}]*?(?P<column>\w+)\}")
_COLUMN = re.compile(r"\{(?P<column>\w+)\}")
# A story or a scenario, `test.describe('Open Any Board', `, or a scenario or a step of one, `test('Open a board', `.
NAMED_CALL = re.compile(rf"\btest(?:\.describe)?\(\s*{_WORDS}", re.S)
# A step a test names, `step(page, 'When the Person opens it', `.
STEP_CALL = re.compile(rf"\bstep\(\s*\w+\s*,\s*{_WORDS}", re.S)


@dataclass
class ScreenSpanAsRead(BraceSpanAsRead):
    """*ScreenSpanAsRead* is the block of a story, a scenario or a step of a browser story test as read: the words its
    call says, where in the block's text they stand with the quote mark around them, and what an edit wrote there."""

    words: str = ""
    quoted: Tuple[int, int] = (0, 0)
    quote: str = '"'
    written: Optional[str] = None

    @classmethod
    def opening_in(cls, lines: List[str], writing: StoryWriting, *calls: re.Pattern) -> Optional["ScreenSpanAsRead"]:
        """The block lines are when one of calls opens it; none when none does."""
        found = next((found for call in calls if lines and (found := call_opened(call, lines)) is not None), None)
        if found is None:
            return None
        span = cls.from_lines(lines, writing, 0)
        span.words, span.quote, span.quoted = unescaped(found.group("words")), found.group("q"), (found.start("q"), found.end())
        return span

    def said_anew(self, words: str, keeps_values: bool) -> bool:
        """Say words in its call: a call in a loop over an outline's examples keeps the value it ends with after a bar,
        as ``Open by kind | ${row.kind}`` does, and says each column words names as the value it says it with; whether
        it can. One whose values words names no column for is left when it keeps_values, since they tell its tests
        apart, as is a column it holds no value for. words may say those values as the call was read saying them."""
        read = "\n".join(self.lines)[self.quoted[0] + 1:self.quoted[1] - 1]
        if self.quote != "`" or not _VALUE.search(read):
            self.written = self._escaped(words)
            return True
        name, bar, example = read.partition(" | ")
        ending = f"{bar}{example}" if _VALUE.search(example) else ""
        values = {value.group("column"): value.group(0) for value in _VALUE.finditer(name if ending else read)}
        # A rename that waited names the test as it was read, with the values a loop says still in it.
        words = words.removesuffix(ending) if ending else words
        for column, value in values.items():
            words = words.replace(value, f"{{{column}}}")
        named = {column.group("column") for column in _COLUMN.finditer(words)}
        if not named <= set(values) or (keeps_values and named != set(values)):
            return False
        self.written = _COLUMN.sub(lambda column: values[column.group("column")], self._escaped(words)) + ending
        return True

    def _escaped(self, words: str) -> str:
        return re.sub(rf"\\|{re.escape(self.quote)}" + (r"|\$(?=\{)" if self.quote == "`" else ""), lambda mark: f"\\{mark.group(0)}", words)

    def edited(self, operation: str, arguments: dict[str, Any]) -> bool:
        """Make operation's edit on the block; whether it is one a browser story test is written with."""
        if operation == "rename":
            return self.said_anew(arguments["name"], keeps_values=True)
        elif operation == "step_said":
            return self.said_anew(f"{arguments['keyword']} {arguments['text']}", keeps_values=False)
        elif operation == "parts_moved":
            return self.parts_moved(arguments["first"], arguments["last"], arguments["before"])
        elif operation == "parts_taken":
            return self.parts_taken(arguments["first"], arguments["last"])
        elif operation == "remove":
            self.taken_out = True
        else:
            return False
        return True

    @property
    def rendered(self) -> List[str]:
        """The lines as read, its call saying what the edit wrote in the quote marks it was read in, and what the edit
        moves or takes out."""
        if self.written is None:
            return self.edit_rendered(list(self.lines))
        text, (start, end) = "\n".join(self.lines), self.quoted
        return self.edit_rendered(f"{text[:start + 1]}{self.written}{text[end - 1:]}".split("\n"))
