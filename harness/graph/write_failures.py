"""NodeLeftAsItWas, CodeFilesInConflict, FailedWrite, OldNameLeft, HandEditConflict, HandEdit, PutBackOn, KeptByHand, WriteFailuresTold, EditWaitsInChangeLog, EditNotSaved. What a persistent node could not write in one of the graph's active
formats, and who is told, so the change stays in the log and the format is brought up to it once the cause is fixed."""

from __future__ import annotations

import difflib
import logging
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import TYPE_CHECKING

from harness.graph.change_log import NodeChange
from harness.graph.drawn_mark import DrawnMark
from harness.graph.file_texts import FileChangedOutside
from harness.markdown.format import Format

if TYPE_CHECKING:
    from harness.graph.edits_taken_out import EditsTakenOutTold

_LOGGER = logging.getLogger(__name__)


class EditWaitsInChangeLog(Exception):
    """An edit a chat asked for that its node's own file could not take, as when the file was changed by hand: the
    change waits in the log, so the agent that asked is told in the answer of its call, never handed the map without
    the edit as if it were made."""

    def __init__(self, said: str) -> None:
        super().__init__(f"{said}; the edit waits in the change log and is not on the map yet: graph.synch reads the file again and writes it")
        self.said = said


class EditNotSaved(Exception):
    """An edit whose node's own file could not be written, for a reason other than a hand edit, such as a file that
    cannot be written: the edit is taken back out of the change log, and the graph and the file stay as they were, so
    the person or agent that asked sees the failed save and makes the edit again once the cause is fixed, and no later
    edit waits behind it."""

    def __init__(self, failure: FailedWrite) -> None:
        super().__init__(f"{failure.said}; the edit was not saved and nothing changed: fix the cause and make the edit again")
        self.failure = failure


class NodeLeftAsItWas(Exception):
    """A file of a format still holds a node at the path it had before a rename, a removal or a move, after that format
    was to have written the change: the change is told and waits there, never passed as written."""

    def __init__(self, change: NodeChange, file: str, part: str = "") -> None:
        """change left its node, or the part of it at the path part, such as a class's member, as it was in file."""
        named = change.node_name or change.node_path
        held = f"{part.rpartition('/')[2]} of {named}" if part else named
        super().__init__(f"{file} still holds {held} as it was before change {change.position}, and nothing there was written")
        self.file = file


class CodeFilesInConflict(Exception):
    """An edit that makes, moves or takes away code files is not written in them while one of its code files was changed
    outside this session where the edit changes it too: they work together only, and a file that moves cannot wait."""

    def __init__(self, whys: dict[str, str]) -> None:
        """whys says why each file that cannot be written is not, by the file."""
        super().__init__(f"the code files of the edit work together only, so none was written, as of these {'; '.join(f'{file}: {why}' for file, why in sorted(whys.items()))}. Settle what was changed there, then make the edit again")
        self.file = min(whys)


@dataclass(frozen=True)
class FailedWrite:
    """A change a format's file could not be written with, for a reason other than a hand edit: the file, the format,
    and the error."""

    change: NodeChange
    format: str
    file: str
    error: str

    @property
    def said(self) -> str:
        return f"{self.format} could not write change {self.change.position} ({self.change.operation} on {self.change.node_path}) to {self.file}: {self.error}"

    @property
    def way_out(self) -> str:
        """What is done so the change is written, or undone; a drawing is drawn from the graph, so it alone undoes none."""
        undone = "" if Format(self.format).is_drawing_board_or_page else f" To undo the change in every file instead, call graph.discard with position={self.change.position}."
        return f"Fix the cause, then call graph.synch to write every change {self.format} missed.{undone}"


@dataclass(frozen=True)
class FileWaits(FailedWrite):
    """A file an edit could not be written to yet, though the edit was made: it waits with its text in the change log,
    and is read with that text (*FilesWaiting*). It names no change when the edit made none, as one taken back."""

    change: NodeChange | None
    way_out: str = ""
    # What the file is read as until it is written.
    read_as: str = "Every screen shows the edit, and the file is written before the next edit or by graph.synch once it can be"
    # What was changed by hand in the file since the graph read it, where the edit wrote too, as a difference; empty for a
    # file that waits for anything else.
    hand_edit: str = ""
    # The node of the change whose lines in its own file the hand edit changed, as when the person renamed it there, by
    # the name the change found it by; empty when the hand edit left those lines.
    node_gone: str = ""

    @property
    def said(self) -> str:
        made = f"change {self.change.position} ({self.change.operation} on {self.change.node_path})" if self.change is not None else "its last text"
        waits = f"{self.file} was changed by hand since the graph read it, so it waits to be written with {made}" if self.hand_edit else f"{self.file} waits to be written with {made}"
        return f"{waits}: {self.error.rstrip(".")}.{self._put_back} {self.read_as}"

    @property
    def _put_back(self) -> str:
        """How to clear a hand edit that changed the lines of the change's node: put them back as the change found them."""
        if not self.node_gone:
            return ""
        return f" It no longer holds {self.node_gone} as the change found it: put {self.node_gone} back in {self.file} as it was, and the next synch writes the change."


@dataclass(frozen=True)
class OldNameLeft(FailedWrite):
    """A code file an edit's renaming was joined in with lines written there outside the session, which still say the
    name the edit took away (*JoinedText*): error says which lines, and which name."""

    @property
    def said(self) -> str:
        return f"{self.file} holds change {self.change.position} ({self.change.operation} on {self.change.node_path}) beside what was written there outside this session: {self.error}"

    @property
    def way_out(self) -> str:
        return "Give those lines the new name; nothing needs calling again."


@dataclass(frozen=True)
class HandEditConflict(FailedWrite):
    """A change its format could not write because the file it was made in, changed by hand, no longer holds the node
    the change was made on, as when the person renamed or removed it there: the change waits until the node is put back
    as the change found it, so the format says what was changed by hand and how to clear it, rather than only that the
    node was not found."""

    @property
    def said(self) -> str:
        named = self.change.node_name or self.change.node_path
        return (f"{self.file} was changed by hand and no longer holds {named}, which change {self.change.position} "
                f"({self.change.operation} on {self.change.node_path}) was made on, so {self.format} did not write it: "
                f"put {named} back in {self.file} as it was, and the next synch writes the change")


@dataclass(frozen=True)
class HandEdit:
    """A file of a format changed by hand since the graph kept its text, refused a write so the hand edit is not lost:
    the file, the format, and the difference between the text the graph kept and the file now, empty for a drawing,
    whose text the graph keeps none of; and whether a drawing carries a mark of a tool's draw at all, since one with
    none may be a tool's draw from before tools marked their draws, which nothing tells from a save in draw.io (card
    e2a3eca59432)."""

    change: NodeChange
    file: str
    format: str
    difference: str
    carries_a_mark: bool = True

    @classmethod
    def of(cls, change: NodeChange, refused: FileChangedOutside, format: str) -> "HandEdit":
        """The hand edit a write refused, the difference read from the text kept and the file now."""
        if Format(format).is_drawing_board_or_page:
            return cls(change, str(refused.path), format, "", _carries_a_mark(refused))
        difference = "".join(difflib.unified_diff(refused.kept, refused.now, fromfile=f"{refused.path} (kept)", tofile=f"{refused.path} (now)"))
        return cls(change, str(refused.path), format, difference)

    @property
    def said(self) -> str:
        refused = f"{self.format} did not write change {self.change.position} ({self.change.operation} on {self.change.node_path}) over it"
        if Format(self.format).is_drawing_board_or_page and not self.carries_a_mark:
            return (f"{self.file} was changed by hand since the graph drew it, or was drawn before tools marked their draws: it "
                    f"carries no mark of a tool's draw, so {refused}. {self.way_out}")
        if Format(self.format).is_drawing_board_or_page:
            return f"{self.file} was changed by hand since the graph drew it, so {refused}. {self.way_out}"
        return f"{self.file} was changed by hand since the graph kept its text, so {refused}"

    @property
    def way_out(self) -> str:
        """What a person does so the change is written. A synch takes no drawing as it is: a render draws each box and
        arrow the model has in the model's words, so it would undo the words and colours a person changed and bring back
        what they took off."""
        if Format(self.format).is_drawing_board_or_page:
            return (f"Make what was changed in the model, through the node tools, then draw {self.file} again with render.render with replace=true and call graph.synch. "
                    "A box or an arrow moved or added by hand stays; words, colours and boxes taken off are drawn as the model has them")
        return "Call graph.synch to keep the hand edit and write the change on top of it, or make the hand edit through the node tools"


def _carries_a_mark(refused: FileChangedOutside) -> bool:
    """Whether the drawing a write refused carries a mark of a tool's draw, holding or not (*DrawnMark*), as the refusal
    read it (``now``, read as *RenderStamps* reads every drawing), so the file is not read a second, other way (card
    31469da3fb10); a drawing that is gone, or that could not be read, is told as one that does, since nothing tells
    what it held."""
    if not refused.now:
        return True
    return DrawnMark("".join(refused.now)).carries_a_mark


@dataclass(frozen=True)
class PutBackOn:
    """The places on drawing, a file, that an edit's draw of it did not keep, each in words (*PlacesPutBack* ``told``)."""

    drawing: str
    places: tuple[str, ...]

    @property
    def said(self) -> str:
        return f"{self.drawing} was drawn again for an edit. {' '.join(self.places)}"


@dataclass(frozen=True)
class KeptByHand:
    """What both a person and the model changed on drawing, a file, where the person's stays, each in words
    (*DrawingMerge* ``onto``)."""

    drawing: str
    kept: tuple[str, ...]

    @property
    def said(self) -> str:
        return f"{self.drawing} was drawn again for an edit. {' '.join(self.kept)}"


class WriteFailuresTold(ABC):
    """Who is told a write a format failed: the chat the session's graph serves, or the server's log for a graph no
    chat holds."""

    @abstractmethod
    def failed(self, failure: FailedWrite) -> None:
        """Tell that a format could not write a change."""

    @abstractmethod
    def hand_edit(self, edit: HandEdit) -> None:
        """Tell that a format's file was edited by hand and was not written over."""

    def taken_back(self, said: str, chat: str) -> None:
        """Tell chat, as said says, that the edit it asked for was cut off as its server ended and was taken back, since
        its call never answered and it may believe the edit was made. The server's log keeps it unless a chat is told."""
        _LOGGER.warning("%s", said)

    def places_put_back(self, put_back: PutBackOn) -> None:
        """Tell that an edit drew a drawing again and did not keep places a person gave its cards. The server's log keeps
        it unless a chat is told."""
        _LOGGER.warning("%s", put_back.said)

    def kept_by_hand(self, kept: KeptByHand) -> None:
        """Tell that an edit drew a drawing again and left on it what a person changed there, which the model changed too.
        The server's log keeps it unless a chat is told."""
        _LOGGER.warning("%s", kept.said)

    def edits_taken_out(self, told: EditsTakenOutTold) -> None:
        """Tell that files saved outside the session took out edits made there. The server's log keeps it unless a chat is
        told."""
        _LOGGER.warning("%s", told.said)

    def not_utf8(self, files: list[str]) -> None:
        """Tell that the graph read files that are not UTF-8, each said by its name and the byte, with those bytes
        replaced. The server's log keeps it unless a chat is told."""
        _LOGGER.warning("the graph read each byte that is not UTF-8 as a replacement character: %s", " ".join(files))

    def names_not_listed(self, files: list[str]) -> None:
        """Tell that the classes or specs some files declare could not be listed, each file said by its name and why; the
        next call lists them again. The server's log keeps it unless a chat is told."""
        _LOGGER.warning("the graph still shows what it last listed of these files: %s", " ".join(files))


class WriteFailuresLogged(WriteFailuresTold):
    """A graph no session holds tells its write failures to the server's log."""

    def failed(self, failure: FailedWrite) -> None:
        self.failed_said(failure.said, "")

    def hand_edit(self, edit: HandEdit) -> None:
        self.failed_said(edit.said, edit.difference)

    def failed_said(self, failure: str, context: str) -> None:
        """Write failure, with the context it happened in, to the server's log."""
        _LOGGER.warning("%s %s", failure, context)
