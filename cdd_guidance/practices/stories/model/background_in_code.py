"""BackgroundInCode. An edit of the Background of a story or a scenario, written in every block a story test writes that
one in. A story test that writes each row of an outline as a scenario of its own writes the outline's Background in each
of those, its givens saying the row's cells, and holds nothing at the outline's path: an edit written at that path alone
reached no story test, and counted as written (card 934afc5ccc2b)."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Callable, Iterator

from harness.annotations.name import Name

from cdd_guidance.practices.stories.model.givens_in_code import SaidGiven
from cdd_guidance.practices.stories.model.outline_runs import OutlineRuns, column_renamed_in, columns_named
from cdd_guidance.practices.stories.model.written_in_every import written_in_every

if TYPE_CHECKING:
    from harness.graph.graph import Node
    from harness.graph.location import Location

    from cdd_guidance.practices.stories.model.story_map import Example, Grounded

# What an edit's arguments name a background by, which no row's cell is said in.
_NAME = "name"


class BackgroundInCode:
    """*BackgroundInCode* is the Background of owner, a story or a scenario, as the story tests in code write it: in
    owner's own blocks, and, for an outline, in the scenario of each of its rows they write so (*OutlineRuns*)."""

    def __init__(self, owner: Grounded) -> None:
        self._owner = owner

    def written(self, format: str, operation: str, arguments: dict[str, Any]) -> bool:
        """Write operation's edit, with arguments, in each of those blocks in the story tests of format
        (``rendered_in_code``), the scenario of a row saying the row's cells; whether each took it. An outline's are
        all written or none (*WrittenInEvery*), and the story tests that hold its rows' scenarios read again, since no
        scenarios file holds those. Refused as ``OutlineRuns.rows_run`` is."""
        owner, rows = self._owner, self._rows_run(format)
        if not rows:
            return owner.rendered_in_code(owner.read_path, format, operation, arguments)
        opened = owner.story_map.opened
        files = {place.file for path in rows for _, place in opened.code_places_of(path, format)}

        def write() -> bool:
            edits = [(owner.read_path, arguments), *((path, _said_by(row, arguments)) for path, row in rows.items())]
            return all(owner.rendered_in_code(path, format, operation, said) for path, said in edits)

        if not written_in_every(owner.persisted_on, write):
            return False
        opened.story_tests_read_again(files)
        return True

    def cell_written(self, format: str, run: str, row: Example, column: str) -> bool:
        """Say the cell of row under column, as it stands now, in each given of the outline's own Backgrounds that names
        column, in the scenario that runs row, which was called run before the cell was edited; whether each was
        written."""
        path = f"{self._owner.parent.read_path}/{Name(OutlineRuns.called(row)).kebab}"
        return self._givens_naming_said(format, path, column, lambda words: OutlineRuns.said_in(run, row, words), lambda words: OutlineRuns.said_by(row, words))

    def column_written(self, format: str, was: str, column: str) -> bool:
        """Have each given of the outline's own Backgrounds that names column, called was before, name it so where a
        story test of format writes the outline once; whether each was written. A row's scenario says its cell."""
        return self._givens_naming_said(format, self._owner.read_path, column, lambda words: column_renamed_in(words, column, was), str)

    def _givens_naming_said(self, format: str, path: str, column: str, before: Callable[[str], str], now: Callable[[str], str]) -> bool:
        """Write what now makes of the words of each given that names column over what before makes of them, in each
        block of the scenario at path the story tests of format write; whether each was written."""
        written = True
        for background in self._owner.own_backgrounds():
            for top, first in enumerate(background.steps, start=1):
                for chained, given in enumerate((first, *first.ands)):
                    if column not in columns_named(words := given.words_in_code):
                        continue
                    others = [now(each) for each in background.words_beside([given])]
                    said = {_NAME: background.recorded_name, "given": SaidGiven(before(words), (top, chained)), "text": now(words), "others": others}
                    written = self._owner.rendered_in_code(path, format, "given_said", said) and written
        return written

    @property
    def files(self) -> list[str]:
        """Each story test that writes owner, or a row of it, in the code formats an edit is written in now."""
        return list(dict.fromkeys(place.file for _, place, _ in self._places()))

    def code_taken(self, operation: str, arguments: dict[str, Any]) -> list[tuple[str, list[tuple[int, str]]]]:
        """The code people wrote that operation would take out of each of those blocks, under its story test."""
        return [(place.file, self._owner.code_taken_from(node, place, operation, says(arguments))) for node, place, says in self._places()]

    def _places(self) -> Iterator[tuple[Node, Location, Callable[[dict[str, Any]], dict[str, Any]]]]:
        """Each node and place of those blocks in the code formats an edit is written in now, with what makes an edit's
        arguments say the cells of the row it runs."""
        owner, opened = self._owner, self._owner.story_map.opened
        for node, place in opened.code_places_written(owner):
            yield node, place, dict
        for format in opened.code_formats_written(owner):
            runs = owner.runs_in(format).rows_written(owner) if self._is_outline else {}
            for path, row in runs.items():
                for node, place in opened.code_places_of(path, format):
                    yield node, place, lambda arguments, row=row: _said_by(row, arguments)

    def _rows_run(self, format: str) -> dict[str, Example]:
        """Each row of owner, an outline, that the story tests of format write as a scenario, by that one's path;
        refused as ``OutlineRuns.rows_run`` is."""
        return self._owner.runs_in(format).rows_run(self._owner) if self._is_outline else {}

    @property
    def _is_outline(self) -> bool:
        return getattr(self._owner, "is_outline", False)


def _said_by(row: Example, arguments: dict[str, Any]) -> dict[str, Any]:
    """arguments of an edit of a background, each word of a given in them saying the cells of row."""
    return {key: said if key == _NAME else _in_words_of(row, said) for key, said in arguments.items()}


def _in_words_of(row: Example, said: Any) -> Any:
    # The story map's module imports this one.
    from cdd_guidance.practices.stories.model.story_map import Background

    if isinstance(said, str):
        return OutlineRuns.said_by(row, said)
    if isinstance(said, SaidGiven):
        return said._replace(words=OutlineRuns.said_by(row, said.words))
    if isinstance(said, list):
        return [_in_words_of(row, each) for each in said]
    return OutlineRuns.background_of(row, said) if isinstance(said, Background) else said
