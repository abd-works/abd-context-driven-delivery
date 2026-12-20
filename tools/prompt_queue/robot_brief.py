"""RobotBrief - what a chat's robots are told before their first card: the standing rules the queue ships, then the
person's own instructions at three levels, global, project and session, each a file the queue band opens in the Files
app's viewer, where the person edits it."""

from __future__ import annotations

from pathlib import Path
from typing import Protocol

from harness.agent_tools import agent_toolset
from harness.agent_tools.agent_tools import agent_tool, tool_subject
from harness.agent_tools.tool_call import ToolCall
from harness.chat.chat import CHATS_FOLDER, Chat, FileToOpen, SessionShowingFiles
from harness.installation.data_class import data_field
from harness.installation.project_guidelines import CDD_ROOT
from harness.mcp.mcp_annotations import mcp

# The name every level's file and the joined brief share.
BRIEF_FILE = "robot-brief.md"
# The standing rules every robot reads first, shipped with the queue's mod beside the words it sends.
STANDING_RULES = Path(__file__).parent / "hooks" / "queue" / BRIEF_FILE
# The robots' official CDD tool list, which the standing rules name as beside them: the join copies it beside the
# joined brief, so the robot finds it there.
CDD_TOOL_LIST = "robot-cdd-tools.md"
# The folder of a repository that keeps what CDD needs of that project and is committed with it.
PROJECT_FOLDER = ".cdd"
# The global instructions every robot of every project reads, in the .cdd folder of the CDD the server runs from, so
# they are versioned and shipped with CDD. Its name is its own: where CDD runs from its own checkout, that .cdd folder
# is also the CDD repository's project level, robot-brief.md, and the two levels stay two files.
GLOBAL_BRIEF = CDD_ROOT / PROJECT_FOLDER / "global-robot-brief.md"
# The levels, in the order a robot's brief joins them: what every project needs, then this project, then this run.
GLOBAL, PROJECT, SESSION = "global", "project", "session"
LEVELS = (GLOBAL, PROJECT, SESSION)
# What each level holds, written under its heading when opening it creates its file, so the viewer never shows a
# blank page and the person knows what belongs there.
LEVEL_HOLDS = {
    GLOBAL: "What every robot of every project follows: CDD's own instructions and gotchas.",
    PROJECT: "What every robot working in this repository follows.",
    SESSION: "What the robots of this session's run follow.",
}


def _sections_below(lines: list[str]) -> list[str]:
    """lines with each markdown heading one level deeper, so a level's own sections sit under the level's heading in
    the joined brief; a line inside a fenced code block is left as written."""
    fenced = False
    moved = []
    for line in lines:
        if line.lstrip().startswith("```"):
            fenced = not fenced
        moved.append(f"#{line}" if not fenced and line.startswith("#") else line)
    return moved


class BriefLevelKeptNowhere(LookupError):
    """A level the person asked to open that is kept in no file, such as the session level of a chat in no session,
    or that the robots' instructions do not have."""

    def __init__(self, name: str) -> None:
        super().__init__(f"the {name} level of the robot instructions is kept nowhere, so there is no file to open")
        self.name = name


class FilesRead(Protocol):
    """The session's files, which read a path as the Files app's viewer does, refusing one it would refuse."""

    def read(self, path: str) -> object: ...


class SessionOfLevels(SessionShowingFiles, Protocol):
    """The session the call works in, which a level's file is read and shown in: its files, its name and its checkout."""

    @property
    def session_files(self) -> FilesRead: ...


class BriefLevelNotShown(LookupError):
    """A level asked to open from a call that works in no session, so no Files page can show its file."""

    def __init__(self, name: str) -> None:
        super().__init__(f"the {name} level of the robot instructions cannot be shown: the call works in no session, so no Files page can open its file")
        self.name = name


class BriefLevel:
    """One level of the robots' instructions: its name and the file it is kept in, which may not be there yet."""

    def __init__(self, name: str, file: Path | None) -> None:
        self._name = name
        self.file = file

    @property
    @data_field
    def name(self) -> str:
        """global, project or session."""
        return self._name

    @property
    @data_field
    def path(self) -> str:
        """The whole path of its file; empty for a level kept nowhere."""
        return str(self.file) if self.file is not None else ""

    @property
    @data_field
    def text(self) -> str:
        """What its file holds; empty while the file is not there."""
        if self.file is None or not self.file.is_file():
            return ""
        return self.file.read_text(encoding="utf-8")

    @property
    def template(self) -> str:
        """What opening the level writes in a file not there yet: its heading and what it holds."""
        return f"# {self.name.capitalize()} robot instructions\n\n{LEVEL_HOLDS.get(self.name, '')}\n"

    @property
    @data_field
    def is_written(self) -> bool:
        """Whether its file holds anything beyond the heading opening it wrote; the lead writes a project or session
        level that is not, as it sets up the queue."""
        return self.part != ""

    @property
    def part(self) -> str:
        """What the person wrote, under the level's heading, as the joined brief holds it: without the file's title
        line, or the line saying what the level holds while it reads as opening it wrote it, and with each of its
        sections one level below that heading; empty while nothing else is written."""
        written = self._written_lines()
        return f"## {self.name.capitalize()} instructions\n\n" + "\n".join(_sections_below(written)) if written else ""

    def _written_lines(self) -> list[str]:
        """The lines of its file after its title line and the template's line saying what the level holds."""
        lines = self.text.strip().splitlines()
        if lines and lines[0].startswith("# "):
            lines = lines[1:]
        text = "\n".join(lines).strip()
        holds = LEVEL_HOLDS.get(self.name, "")
        if holds and text.startswith(holds):
            text = text[len(holds):].strip()
        return text.splitlines() if text else []

    def created(self) -> Path:
        """Its file, written with the level's template first when it is not there yet; refused for a level kept nowhere."""
        if self.file is None:
            raise BriefLevelKeptNowhere(self.name)
        if not self.file.is_file():
            self.file.parent.mkdir(parents=True, exist_ok=True)
            self.file.write_text(self.template, encoding="utf-8")
        return self.file


@agent_toolset
class RobotBrief:
    """*RobotBrief* is what a chat's robots are told before their first card: the standing rules the queue ships, then
    the person's instructions at three levels. Global holds the CDD instructions and gotchas every robot of every
    project needs, in the .cdd folder of the CDD the server runs from, so it is versioned and shipped with CDD; project
    holds what every robot of one repository needs, in its .cdd folder, committed with it; session holds what the robots
    of one ticket's run need, in the folder of the session the chat has open. The hand-out joins them into one file in
    the chat's folder and names it, so a robot started after an edit reads the edit."""

    def __init__(self, chat: str, levels: list[BriefLevel], standing: Path, joined: Path, session: SessionOfLevels | None = None) -> None:
        self._chat = chat
        self._levels = levels
        self._standing = standing
        self._joined = joined
        self._session = session

    @classmethod
    @tool_subject
    def load(cls, chat: str, *, call: ToolCall) -> RobotBrief:
        """The robot instructions of chat, with chat empty of the chat the call came from: global in the chat's checkout when it keeps them itself, as a checkout of CDD does, else in the CDD the server runs from, project
        in the checkout the chat works in, session in the folder of the session it has open; a call in no session keeps
        the session level nowhere."""
        named = chat.strip() or call.chat_id
        work_folder = getattr(call.session, "work_folder", None)
        levels = [BriefLevel(GLOBAL, cls._global_brief_of(call.project)),
                  BriefLevel(PROJECT, Path(call.project) / PROJECT_FOLDER / BRIEF_FILE if call.project is not None else None),
                  BriefLevel(SESSION, Path(work_folder) / BRIEF_FILE if work_folder is not None else None)]
        return cls(named, levels, STANDING_RULES, CHATS_FOLDER.path / named / BRIEF_FILE, call.session)

    @classmethod
    def _global_brief_of(cls, project: Path | str | None) -> Path:
        """The global instructions' file for a chat working in project: the checkout's own, when it keeps one, as a
        checkout of CDD does, since that is the file its branch commits and the session's files read; else the one
        shipped with the CDD the server runs from. A cdd server run from another checkout than the session's, as a
        lane's is, would otherwise open and join its own copy, which the viewer refuses as outside the session's roots
        and whose edits the lane's next move to a commit would lose."""
        own = Path(project) / PROJECT_FOLDER / GLOBAL_BRIEF.name if project is not None else None
        return own if own is not None and own.is_file() else GLOBAL_BRIEF

    @property
    @data_field
    def levels(self) -> list[BriefLevel]:
        """Global, project and session, in the order they are joined."""
        return list(self._levels)

    @mcp
    @agent_tool
    def show_whole(self) -> RobotBrief:
        """Answer the robots' instructions at each level, global, project and session, in the order a robot's brief joins them: each level's name, the whole path of the file it is kept in (empty for a level kept nowhere, such as the session level of a chat in no session) and its text, empty while its file is not there. The queue band draws each level as a button that opens it (robot-brief.open)."""
        return self

    @mcp
    @agent_tool
    def open(self, level: str) -> BriefLevel:
        """Open level, global, project or session, in this chat's chat bar file viewer, where the person edits it: its file is created first with the level's heading and what it holds when it is not there yet, then read as the viewer reads it, so a file the viewer would refuse, such as one outside the session's roots, is refused here, naming it, for the band to show; then the chat is sent open_file, naming the checkout and the session the call works in, so the file opens in that checkout's Files page and is read in that session whichever checkout the chat bar's page was opened for. A level kept nowhere, or one the brief does not have, is refused (BriefLevelKeptNowhere), and so is a call in no session (BriefLevelNotShown). Answers the level."""
        opened = next((kept for kept in self._levels if kept.name == level), BriefLevel(level, None))
        file = opened.created()
        if self._session is None:
            raise BriefLevelNotShown(level)
        self._session.session_files.read(str(file))
        Chat.load(self._chat).send("open_file", FileToOpen.in_session(str(file), self._session).text)
        return opened

    @mcp
    @agent_tool
    def join(self) -> dict:
        """Write the brief a robot reads before its first card into this chat's folder: the standing rules the queue ships, then the global, project and session instructions, in that order, each under its own heading, a level with nothing written beyond the heading opening it wrote left out, with the robots' official CDD tool list the standing rules name copied beside it. Answers the whole path of the file, which the hand-out names."""
        parts = [self._standing.read_text(encoding="utf-8").strip(), *(level.part for level in self._levels)]
        self._joined.parent.mkdir(parents=True, exist_ok=True)
        self._joined.write_text("\n\n".join(part for part in parts if part) + "\n", encoding="utf-8")
        tool_list = self._standing.with_name(CDD_TOOL_LIST)
        if tool_list.is_file():
            self._joined.with_name(CDD_TOOL_LIST).write_text(tool_list.read_text(encoding="utf-8"), encoding="utf-8")
        return {"path": str(self._joined)}
