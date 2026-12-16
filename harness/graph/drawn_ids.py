"""DrawnIds. The ids a render gives a drawing's cells or a board's elements, kept across an edit of the model it draws.

A format's adapter works out each cell's id, or each board element's key, from the node it draws, so a node renamed is
drawn under new ids, and so is every node under it, while a node removed is drawn under none. No practice spells those
ids by hand: the adapter that draws the cells is the only one that names them, and as it draws each it says which node,
by its path on the knowledge graph, the cell draws, or which nodes an arrow joins (*DrawnPaths*). So the model the
knowledge graph holds is rendered through the adapter before the graph takes the edit and again after it (*DrawnAgain*),
and the two renders' cells, each keyed by its nodes' paths (*DrawnKeys*), say what the edit changed. For a rename, each
cell the render before drew is paired with the one the render after draws for the same nodes, the renamed node's path
written as it is now (``paired``), and the drawing's own cells are given their new ids first (``rekeyed``), so the
drawing drawn again finds each where the person left it. For a removal, the ids the second render no longer writes are
the node's, and each cell or element keyed by one, with each that names one, is taken off the drawing (``taken_out``).
Every other line of the drawing is as it was."""

from __future__ import annotations

import json
import re
from collections.abc import Callable, Collection, Iterator, Sequence
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass, field

from harness.markdown.format import Format
from harness.whiteboard.whiteboard import ElementId, OtherElement, Whiteboard

# The id of a draw.io cell, written on its own or wrapped to carry a link, in the order the drawing writes its cells.
_CELL_ID = re.compile(r'<(?:mxCell|UserObject)\b[^>]*?(?<![\w-])id="([^"]*)"')
# An attribute of a cell that names a cell by its id: its own, the cell it sits in, and the ends of a link.
_NAMING = re.compile(r'(?<![\w-])(id|parent|source|target)="([^"]*)"')
# The opening tag of a draw.io cell, written on its own or wrapped to carry a link: the only tags whose attributes name
# a cell, so a page's, a diagram's or a geometry's attribute that happens to equal a cell's id stays as it was.
_CELL_TAG = re.compile(r'<(?:mxCell|UserObject|object)\b[^>]*>')
# The cells every draw.io page holds, drawn for no node.
PAGE_CELLS = frozenset({"0", "1"})
# A draw.io cell, written on its own or wrapped to carry a link, with what it holds, the indent before it and the line
# break after it, so taking it out leaves every other line as it was.
_CELL = re.compile(r'[ \t]*<(mxCell|UserObject)\b[^>]*?(?:/>|>.*?</\1>)[ \t]*(?:\r?\n)?', re.DOTALL)
_DRAWIO = "drawio"
# The geometry of a draw.io cell, and where it says the cell starts across the page and how wide it is.
_GEOMETRY = re.compile(r'<mxGeometry\b[^>]*>')
_ACROSS = re.compile(r'(?<![\w-])(x|width)="([^"]*)"')
# The attributes of a draw.io cell's tag that name a cell by its id.
_NAMING_ATTRIBUTES = ("id", "parent", "source", "target")
# The words a draw.io cell says: its value, or the label of the object that wraps it to carry a link.
_WORDS = re.compile(r'(?<![\w-])(value|label)="([^"]*)"')
# An attribute of a draw.io cell's tag, with its value.
_ATTRIBUTE = re.compile(r'(?<![\w-])([\w:.-]+)="([^"]*)"')
# What comes before an element's words in a `.whiteboard` file, as ``Whiteboard.save`` lays it out.
_ELEMENT_WORDS = '\n   "text": '
# The most ids looked for one by one in a draw.io drawing; more are found in one pass over every cell's tag.
_FEW_IDS = 12


# A cell's key: the paths, on the knowledge graph, of the nodes it draws, an arrow's both ends', then the part of them it
# draws, such as a class's card or the words under a section's title.
CellKey = tuple[str, ...]


@dataclass(frozen=True)
class DrawnKeys:
    """The ids one render gave its cells, in the order it wrote them, and the key of each it drew for nodes."""

    ids: tuple[str, ...] = ()
    keys: dict[str, CellKey] = field(default_factory=dict)

    def renamed(self, was: str, now: str) -> DrawnKeys:
        """These keys with each path that is was, or under it, written under now: the keys a render after a rename of
        the node at was to now gives the same cells."""
        def moved(path: str) -> str:
            return now + path[len(was):] if _at_or_under(path, was) else path
        return DrawnKeys(self.ids, {cell: tuple(moved(part) for part in key[:-1]) + key[-1:] for cell, key in self.keys.items()})

    def moved(self, path_now: Callable[[str], str | None]) -> DrawnKeys:
        """These keys with each path written where path_now says its node stands now: the keys a render now gives the
        same cells, once edits renamed or moved their nodes. A path whose node is gone stays as it was, so a render that
        no longer draws it leaves its cell unpaired (*DrawnIds* ``unpaired``), to be taken off."""
        def now(path: str) -> str:
            held = path_now(path) if path else path
            return path if held is None else held
        return DrawnKeys(self.ids, {cell: tuple(now(part) for part in key[:-1]) + key[-1:] for cell, key in self.keys.items()})

    def gone(self, path_now: Callable[[str], str | None]) -> tuple[str, ...]:
        """The ids of the cells drawn for a node path_now says is gone, alone or with other nodes, such as an arrow that
        joins it to another: the cells a removal made since takes off. A cell drawn for no node is never one of them."""
        return tuple(cell for cell in self.ids if cell in self.keys and any(path and path_now(path) is None for path in self.keys[cell][:-1]))

    def under(self, node: str) -> DrawnKeys:
        """These keys of only the cells drawn for the node at node or a node under it, alone or with other nodes, such as
        an arrow that joins it to another: the cells a removal of that node takes off. A cell drawn for no node is
        never one of them, since it may be a cell a person drew."""
        drawn = {cell: key for cell, key in self.keys.items() if any(_at_or_under(path, node) for path in key[:-1])}
        return DrawnKeys(tuple(cell for cell in self.ids if cell in drawn), drawn)

    def of_an_edit(self, node: str) -> DrawnKeys:
        """These keys of only the cells an edit of the node at node draws again: the cells drawn for it or a node under
        it (``under``), whose ids a rename pairs anew, and each cell drawn for no node, which a render after the edit may
        no longer draw (*DrawnIds* ``unpaired``). Every other cell keeps its id, so a change keeps none of them: a change
        that kept every cell of this repository's story map and thin slice held 0.4 to 1 MB in memory and in the Change
        Log for each rename and removal (card 2f5349326f11)."""
        drawn = self.under(node)
        own = set(drawn.ids)
        return DrawnKeys(tuple(cell for cell in self.ids if cell in own or cell not in self.keys), drawn.keys)

    def said(self) -> dict[str, object]:
        """These keys as a change keeps them."""
        return {"ids": list(self.ids), "keys": {cell: list(key) for cell, key in self.keys.items()}}

    @classmethod
    def from_said(cls, said: dict[str, object]) -> DrawnKeys:
        """What a change keeps (``said``)."""
        keys = said.get("keys", {})
        return cls(tuple(said.get("ids", ())), {cell: tuple(key) for cell, key in keys.items()} if isinstance(keys, dict) else {})


def _cell_id(cell: str) -> str:
    """The id of cell, a draw.io cell written on its own or wrapped to carry a link."""
    found = _CELL_ID.match(cell.lstrip())
    return found.group(1) if found is not None else ""


@dataclass(frozen=True)
class TopPartCells:
    """The cells a drawing draws for one part at the top of the model (own), in the order it writes them, and those it
    draws for the parts at the top before it (left) and after it (right), as a part drawn alone over its own cells
    must stand clear of them."""

    own: tuple[str, ...]
    left: tuple[str, ...]
    right: tuple[str, ...]


def _at_or_under(path: str, node: str) -> bool:
    """Whether path is node's path or the path of a node under it."""
    return path == node or path.startswith(node + "/")


class _GatheredKeys(dict):
    """The key of each cell a render draws, by the cell's id, and every key given so far (``taken``), kept as each is
    given: a set of every key made again for each cell took the 2,100 lane cards of this repository's thin slice a
    time that grew with each card (card 2f5349326f11)."""

    def __init__(self) -> None:
        super().__init__()
        self.taken: set[CellKey] = set()

    def keyed(self, cell_id: str, key: CellKey) -> None:
        """cell_id keyed as key, in place of any key it had."""
        before = self.get(cell_id)
        if before is not None:
            self.taken.discard(before)
        self[cell_id] = key
        self.taken.add(key)


_GATHERED: ContextVar[_GatheredKeys | None] = ContextVar("drawn_paths", default=None)
# The id the drawing a render is drawn onto gives the cell drawn for each key, while a rename is drawn.
_HELD: ContextVar[dict[CellKey, str] | None] = ContextVar("held_ids", default=None)
# Whether the render running is made only to say the ids it gives its cells, and is written nowhere.
_IDS_ONLY: ContextVar[bool] = ContextVar("ids_only", default=False)


class DrawnPaths:
    """The node each cell a render draws is for, as the adapter drawing it says, gathered while the render runs; and,
    while a rename is drawn onto a drawing, the id that drawing gives the cell drawn for the same nodes (``held_id``)."""

    @staticmethod
    @contextmanager
    def held(keys: DrawnKeys) -> Iterator[None]:
        """Say, while the block runs, the id the drawing a render is drawn onto gives each cell keys keys, each key
        written with the paths the nodes have now: a rename's render finds there the cell a person placed for the
        renamed node, which the drawing still holds under the id its old name gave it (``held_id``)."""
        token = _HELD.set({key: cell for cell, key in keys.keys.items()})
        try:
            yield
        finally:
            _HELD.reset(token)

    @staticmethod
    def held_id(*paths: str, part: str = "") -> str | None:
        """The id the drawing a render is drawn onto gives the cell drawing part of the nodes at paths, said by
        ``held``; none outside it, or for a cell that drawing does not draw."""
        held = _HELD.get()
        return held.get((*paths, part)) if held is not None else None

    @staticmethod
    @contextmanager
    def saying_ids_only() -> Iterator[None]:
        """Say, while the block runs, that each render is made only to say the ids it gives its cells and is written
        nowhere, so an adapter may leave out what gives no id and takes time, such as routing an arrow the drawing drawn
        onto does not hold yet: before a rename on a class diagram 44 arrows behind its model, that routing took 65 s
        of the edit's answer (card 31d9b81ec20e)."""
        token = _IDS_ONLY.set(True)
        try:
            yield
        finally:
            _IDS_ONLY.reset(token)

    @staticmethod
    def is_saying_ids_only() -> bool:
        """Whether the render running is made only to say the ids it gives its cells (``saying_ids_only``)."""
        return _IDS_ONLY.get()

    @staticmethod
    @contextmanager
    def gathering() -> Iterator[dict[str, CellKey]]:
        """Gather, while the block runs, the key of each cell a render draws, by the cell's id; it fills as it runs."""
        found = _GatheredKeys()
        token = _GATHERED.set(found)
        try:
            yield found
        finally:
            _GATHERED.reset(token)

    @staticmethod
    def drawn(cell_id: str, *paths: str, part: str = "") -> None:
        """Say that the cell cell_id draws part of the node at each of paths, on the knowledge graph, such as a class's
        card (one path) or an arrow from one node to another (two); nothing outside a gathering."""
        found = _GATHERED.get()
        if found is None:
            return
        key, again = (*paths, part), 1
        if found.get(str(cell_id)) == key:
            return
        while key in found.taken:
            # A second cell drawn for the same nodes, such as a card a page draws twice, is keyed by its turn.
            again += 1
            key = (*paths, f"{part}#{again}")
        found.keyed(str(cell_id), key)

    @staticmethod
    def drawn_round(cell_id: str, paths: Collection[str], part: str, above: int = 1) -> None:
        """Say that the cell cell_id is drawn round the cells of the nodes at paths, as an aggregate's box round its
        classes' cards: it draws the node they share, the one above every node of paths by above levels (*DrawnPaths*
        ``drawn``); nothing when a cell inside is drawn for no node, or they share none."""
        if not paths or not all(paths):
            return
        shared = [path.split("/")[:-above] for path in paths]
        common = shared[0]
        for other in shared[1:]:
            common = _shared_start(common, other)
        if common:
            DrawnPaths.drawn(cell_id, "/".join(common), part=part)


def _longest_keyed_above(cell: str, keys: dict[str, CellKey]) -> str | None:
    """The longest id among keys that cell's id goes on from, `/` between; none when it goes on from none. Each such id
    is cell's id cut before one of its `/`, so only those are asked, longest first, rather than every key for every cell
    (card 2f5349326f11)."""
    cut = cell.rfind("/")
    while cut >= 0:
        if cell[:cut] in keys:
            return cell[:cut]
        cut = cell.rfind("/", 0, cut)
    return None


def _shared_start(one: list[str], other: list[str]) -> list[str]:
    """The parts one and other start with alike."""
    shared: list[str] = []
    for mine, theirs in zip(one, other):
        if mine != theirs:
            break
        shared.append(mine)
    return shared


def _said_attributes(held: str, rendered: str) -> list[tuple[str, str]]:
    """The attributes rendered, a render's opening tag of a cell, says that a rename writes on held, the drawing's tag
    of the same cell: a cell written on its own, its words alone, so the style a person gave it stays; a cell wrapped to
    carry a link, every attribute but those naming a cell, its words and its link among them."""
    if held.startswith("<mxCell"):
        words = _WORDS.search(rendered)
        return [("value", words.group(2))] if words is not None else []
    return [(name, value) for name, value in _ATTRIBUTE.findall(rendered) if name not in _NAMING_ATTRIBUTES]


def _attribute_set(tag: str, name: str, value: str) -> str:
    """tag, a draw.io cell's opening tag, with its attribute name saying value, added before the tag ends when it had
    none."""
    found = re.search(rf'(?<![\w-]){re.escape(name)}="[^"]*"', tag)
    if found is not None:
        return tag[:found.start()] + f'{name}="{value}"' + tag[found.end():]
    ends = len(tag) - (2 if tag.endswith("/>") else 1)
    return tag[:ends].rstrip() + f' {name}="{value}"' + tag[ends:]


class DrawnIds:
    """*DrawnIds* read, pair, give and take off the ids of drawings in one format: a draw.io drawing's cells, or a
    whiteboard's elements."""

    def __init__(self, format: Format) -> None:
        self._format = format

    def of(self, text: str) -> list[str]:
        """The ids text, a drawing in the format, gives its cells or elements, in the order it writes them; none for an
        empty drawing."""
        if not text.strip():
            return []
        if self._format.name == _DRAWIO:
            return _CELL_ID.findall(text)
        return [str(element.id) for element in Whiteboard.from_text(text).elements]

    def keyed(self, text: str, said: dict[str, CellKey]) -> DrawnKeys:
        """The ids text, a render in the format, gives its cells, each keyed as its adapter said it drew it (said). A
        draw.io cell the adapter said nothing of is keyed under a cell it did, as the adapter names it: drawn inside one,
        which it numbers within that one, such as a region inside a screen's card, by that cell's key and its turn among
        the cells inside it; else under one whose id its own id goes on from, such as a story's screen under its card
        (`{card}/screen/...`), by that cell's key and the rest of its id."""
        keys = dict(said)
        if self._format.name == _DRAWIO and text.strip():
            self._keyed_inside(text, keys)
            self._keyed_under(text, keys)
        return DrawnKeys(tuple(self.of(text)), keys)

    def _keyed_inside(self, text: str, keys: dict[str, CellKey]) -> None:
        """Key each cell of text drawn inside a keyed cell, which the adapter numbers within it, by that cell's key and
        its turn among the cells inside it."""
        turns: dict[str, int] = {}
        holder = ""
        for tag in _CELL_TAG.findall(text):
            named = dict(_NAMING.findall(tag))
            if not tag.startswith("<mxCell"):
                # A cell wrapped to carry a link: the wrapper holds its id, the cell inside it its parent.
                holder = named.get("id", "")
                continue
            cell, parent = named.get("id", holder), named.get("parent", "")
            holder = ""
            if cell and cell not in keys and parent in keys:
                turns[parent] = turns.get(parent, 0) + 1
                above = keys[parent]
                keys[cell] = (*above[:-1], f"{above[-1]}/{turns[parent]}")

    def _keyed_under(self, text: str, keys: dict[str, CellKey]) -> None:
        """Key each cell of text still unkeyed whose id goes on from a keyed cell's, `/` between, by the key of the
        longest such cell and the rest of its id."""
        for cell in self.of(text):
            if cell in keys:
                continue
            above = _longest_keyed_above(cell, keys)
            if above is not None:
                key = keys[above]
                keys[cell] = (*key[:-1], f"{key[-1]}{cell[len(above):]}")

    def paired(self, before: DrawnKeys, after: DrawnKeys) -> dict[str, str]:
        """Each id the render before an edit gave (before) that the render after it gives as another (after), paired by
        the cell's key: each cell before is the cell after drawn for the same nodes, the keys before already written
        with a renamed node's path as it is now (``DrawnKeys.renamed``). An id both give stays, and one no cell after
        is drawn for is a node gone. An id before drawn for no node is never paired by its place, which would give the
        person's cell to another node (``unpaired``)."""
        now = {key: cell for cell, key in after.keys.items()}
        return {cell: now[before.keys[cell]] for cell in before.ids if before.keys.get(cell) in now and now[before.keys[cell]] != cell}

    def unpaired(self, before: DrawnKeys, after: DrawnKeys) -> list[str]:
        """Each id the render before an edit gave (before) that the render after it no longer gives (after), neither as it
        is nor as another for the same cell (``paired``), the page's own cells left out, so the drawing takes it off
        rather than keep it: a cell the adapter drew for no node and placed itself, such as a thin slice's epic header
        drawn before headers said their epic, which the render after draws under another id; and one of a node that now
        draws fewer cells, as a screen draws one line for each control it holds, once a region moved to another screen.
        A person's own cells are none of them, since no render gives their ids (cards de297ab137fd and 5db4edae90fe)."""
        drawn_after, paired = set(after.ids), self.paired(before, after)
        return [cell for cell in before.ids if cell not in drawn_after and cell not in paired and cell not in PAGE_CELLS]

    def rekeyed(self, text: str, keys: dict[str, str]) -> str:
        """text, a drawing in the format, with each cell or element keyed by one of keys given its new id, and every
        cell, arrow, order and version that names it naming the new one; text itself when keys name none."""
        if not keys or not text.strip():
            return text
        if self._format.name == _DRAWIO:
            return _CELL_TAG.sub(lambda tag: _NAMING.sub(lambda named: f'{named.group(1)}="{keys.get(named.group(2), named.group(2))}"', tag.group(0)), text)
        board = Whiteboard.from_text(text)
        return board.save() if board.ids_moved(keys) else text

    def said_on(self, text: str, cells: Collection[str]) -> dict[str, str]:
        """What text, a render in the format, says on each of cells, as the format writes it in its file: a draw.io
        cell's opening tag, whose words, and link when it is wrapped to carry one, a rename writes on the drawing's cell;
        a whiteboard element's words as JSON. A cell that text does not draw has none."""
        if self._format.name == _DRAWIO:
            found = {dict(_NAMING.findall(tag)).get("id", ""): tag for tag in _CELL_TAG.findall(text)}
            return {cell: found[cell] for cell in cells if cell in found and _WORDS.search(found[cell]) is not None}
        elements = json.loads(text).get("elements", {})
        return {cell: json.dumps(elements[cell]["text"], ensure_ascii=False) for cell in cells if "text" in elements.get(cell, {})}

    def cells_renamed(self, text: str, ids: dict[str, str], said: dict[str, str]) -> str | None:
        """text, a drawing in the format, with each cell of ids given its new id wherever text names it, and each cell of
        said, named by its new id, saying what a render says on it (``said_on``): its words, and the link of a draw.io
        cell wrapped to carry one, every other character as it was; none when it cannot be written so: a cell of said is
        not in text, or is wrapped otherwise than the render wraps it, or another cell says its new words already, which
        the merge of a render onto the drawing may tell from a cell a person drew. A story card carrying its link to the
        story map's heading was drawn whole on each rename, half a second on this repository's story map (card
        c682c9808a5b)."""
        write = self._drawio_cell_said if self._format.name == _DRAWIO else self._element_said
        renamed = self._ids_replaced(text, ids)
        for cell, said in said.items():
            renamed = write(renamed, cell, said) if renamed is not None else None
        return renamed

    def _ids_replaced(self, text: str, ids: dict[str, str]) -> str:
        if self._format.name != _DRAWIO:
            for was, now in ids.items():
                text = text.replace(f'"{was}"', f'"{now}"')
            return text
        if len(ids) > _FEW_IDS:
            return self.rekeyed(text, ids)
        for was, now in ids.items():
            for attribute in _NAMING_ATTRIBUTES:
                text = self._attribute_replaced(text, f' {attribute}="{was}"', f' {attribute}="{now}"')
        return text

    def _attribute_replaced(self, text: str, was: str, now: str) -> str:
        """text with was, an attribute naming a cell, written now in each draw.io cell's tag that has it."""
        at = text.find(was)
        while at >= 0:
            if _CELL_TAG.match(text, text.rfind("<", 0, at)):
                text = text[:at] + now + text[at + len(was):]
            at = text.find(was, at + 1)
        return text

    def _drawio_cell_said(self, text: str, cell: str, rendered: str) -> str | None:
        at = text.find(f' id="{cell}"')
        tag = _CELL_TAG.match(text, text.rfind("<", 0, at)) if at >= 0 else None
        if tag is None or tag.group(0).split(None, 1)[0] != rendered.split(None, 1)[0]:
            return None
        held, words = _WORDS.search(tag.group(0)), _WORDS.search(rendered)
        if held is None or words is None:
            return None
        if held.group(2) != words.group(2) and f'="{words.group(2)}"' in text:
            return None
        said = tag.group(0)
        for name, value in _said_attributes(tag.group(0), rendered):
            said = _attribute_set(said, name, value)
        return text[:tag.start()] + said + text[tag.end():]

    def _element_said(self, text: str, cell: str, words: str) -> str | None:
        at = text.find(f'\n  "{cell}": {{\n')
        ends = text.find("\n  }", at) if at >= 0 else -1
        said = text.find(_ELEMENT_WORDS, at, ends) if ends >= 0 else -1
        if said < 0:
            return None
        starts = said + len(_ELEMENT_WORDS)
        line = text[starts:text.find("\n", starts)]
        held = line.removesuffix(",")
        if held == words:
            return text
        if f"{_ELEMENT_WORDS}{words}" in text:
            return None
        return text[:starts] + words + text[starts + len(held):]

    def taken_out(self, text: str, ids: Collection[str]) -> str:
        """text, a drawing in the format, without each cell or element keyed by one of ids, each cell drawn inside one
        and each arrow that joins one; text itself when it draws none of them."""
        gone = set(ids)
        if not gone or not text.strip():
            return text
        if self._format.name == _DRAWIO:
            return _CELL.sub(lambda cell: "" if any(named in gone for _, named in _NAMING.findall(cell.group(0))) else cell.group(0), text)
        board = Whiteboard.from_text(text)
        return board.save() if board.taken_off(gone) else text

    def of_top_part(self, text: str, first: str, tops: Sequence[str]) -> TopPartCells | None:
        """The cells text, a drawing in the format, draws for the part at the top of the model whose first cell is
        first, and for the parts beside it (*TopPartCells*), tops the paths of the parts at the top in order; none when
        the drawing does not hold first. A draw.io cell's id goes on from the id of the cell of the part at the top it
        is under (`{epic}/{sub-epic}/{story}`), whose id is that part's path; a board writes the elements of each part at
        the top together, from its own element, of the role first has, to the next element of that role, and keeps
        the elements a person added, which no practice draws, at the back."""
        if self._format.name == _DRAWIO:
            return self._drawio_top_part(text, first, list(tops))
        return self._board_top_part(text, first)

    def _drawio_top_part(self, text: str, first: str, tops: list[str]) -> TopPartCells | None:
        if first not in tops:
            return None
        at, drawn = tops.index(first), ([], [], [])
        for cell in self.of(text):
            top = cell.split("/", 1)[0]
            if cell not in PAGE_CELLS and top in tops:
                turn = tops.index(top)
                drawn[0 if turn == at else 1 if turn < at else 2].append(cell)
        return TopPartCells(tuple(drawn[0]), tuple(drawn[1]), tuple(drawn[2])) if first in drawn[0] else None

    def _board_top_part(self, text: str, first: str) -> TopPartCells | None:
        role = ElementId.read(first).role
        runs: list[list[str]] = []
        for element in Whiteboard.from_text(text).elements:
            if isinstance(element, OtherElement):
                continue
            if element.id.role == role:
                runs.append([])
            if runs:
                runs[-1].append(str(element.id))
        at = next((turn for turn, run in enumerate(runs) if run[0] == first), None)
        if at is None:
            return None
        return TopPartCells(tuple(runs[at]), tuple(cell for run in runs[:at] for cell in run), tuple(cell for run in runs[at + 1:] for cell in run))

    def only(self, text: str, ids: Collection[str]) -> str:
        """text, a drawing in the format, holding only the cells or elements of ids, with the page it draws them on:
        the drawing a part of it drawn alone is drawn over, so each of its cells keeps where it stood."""
        wanted = set(ids) | PAGE_CELLS
        if self._format.name == _DRAWIO:
            return _CELL.sub(lambda cell: cell.group(0) if _cell_id(cell.group(0)) in wanted else "", text)
        board = json.loads(text)
        board["elements"] = {key: element for key, element in board.get("elements", {}).items() if key in wanted}
        board["order"] = [key for key in board.get("order", []) if key in wanted]
        return json.dumps(board, indent=1, ensure_ascii=False)

    def replaced(self, text: str, ids: Collection[str], part: str) -> str | None:
        """text, a drawing in the format, with the cells or elements of ids taken out and every cell part, a drawing of
        one part of it, draws put in where the first of them was, every other character as it was; none when text
        holds none of ids."""
        if self._format.name == _DRAWIO:
            return self._cells_replaced(text, set(ids), [cell.group(0) for cell in _CELL.finditer(part) if _cell_id(cell.group(0)) not in PAGE_CELLS])
        return self._elements_replaced(text, set(ids), json.loads(part))

    def _cells_replaced(self, text: str, gone: set[str], cells: list[str]) -> str | None:
        written: list[str] = []
        put, last = False, 0
        for cell in _CELL.finditer(text):
            if _cell_id(cell.group(0)) not in gone:
                continue
            written.append(text[last:cell.start()])
            if not put:
                written.extend(cells)
                put = True
            last = cell.end()
        if not put:
            return None
        written.append(text[last:])
        return "".join(written)

    def _elements_replaced(self, text: str, gone: set[str], part: dict) -> str | None:
        board = json.loads(text)
        elements = board.get("elements", {})
        order = [key for key in board.get("order", []) if key in elements]
        order += [key for key in elements if key not in order]
        at = next((turn for turn, key in enumerate(order) if key in gone), None)
        if at is None:
            return None
        drawn = part.get("elements", {})
        new_order = [key for key in part.get("order", []) if key in drawn]
        new_order += [key for key in drawn if key not in new_order]
        order = [*(key for key in order[:at] if key not in gone), *new_order, *(key for key in order[at:] if key not in gone and key not in drawn)]
        held = {**{key: element for key, element in elements.items() if key not in gone}, **drawn}
        board["order"] = order
        board["elements"] = {key: held[key] for key in order}
        return json.dumps(board, indent=1, ensure_ascii=False)

    def stands_clear(self, text: str, part: str, beside: TopPartCells, read_back: Callable[[str], bool] = lambda cell: True) -> bool:
        """Whether part, a drawing of one part at the top of the model drawn alone, stands clear across text, the
        drawing, of every cell drawn for the parts at the top beside it (beside) that the drawing is read back by
        (read_back): after those before it and before those after it, so the drawing read back by where its cells sit
        finds each part as it did. A story added to an epic that crowds the next epic's cards is drawn with the whole
        map, which lays out again what it must. A cell reading passes over, such as the screen card a render kept at the
        back of a board under a story it no longer links, says nothing of which part a cell is in (card c682c9808a5b)."""
        spans = self._spans(text)
        left = [end for cell in beside.left if cell in spans and read_back(cell) for end in spans[cell]]
        right = [end for cell in beside.right if cell in spans and read_back(cell) for end in spans[cell]]
        drawn = [end for cell, span in self._spans(part).items() if cell not in PAGE_CELLS for end in span]
        return not drawn or ((not left or max(left) <= min(drawn)) and (not right or max(drawn) <= min(right)))

    def _spans(self, text: str) -> dict[str, tuple[float, float]]:
        """Where each cell or element of text, a drawing in the format, starts and ends across the drawing, by its id;
        none for one placed nowhere, such as an arrow."""
        if not text.strip():
            return {}
        if self._format.name == _DRAWIO:
            found = {}
            for cell in _CELL.finditer(text):
                geometry = _GEOMETRY.search(cell.group(0))
                if geometry is not None:
                    across = dict(_ACROSS.findall(geometry.group(0)))
                    left = float(across.get("x", 0) or 0)
                    found[_cell_id(cell.group(0))] = (left, left + float(across.get("width", 0) or 0))
            return found
        elements = json.loads(text).get("elements", {})
        return {key: (float(element["x"]), float(element["x"]) + float(element.get("w", 0) or 0)) for key, element in elements.items() if "x" in element}
