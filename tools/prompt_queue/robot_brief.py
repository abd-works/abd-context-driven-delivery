"""RobotBrief - what a chat's robots are told before their first card: the standing rules the queue ships, then the
person's own instructions at three levels, global, project and session, which the queue band shows and edits."""

from __future__ import annotations

from pathlib import Path

from harness.agent_tools import agent_toolset
from harness.agent_tools.agent_tools import agent_tool, tool_subject
from harness.agent_tools.tool_call import ToolCall
from harness.chat.chat import CHATS_FOLDER
from harness.installation.data_class import data_field
from harness.mcp.cdd_home import CddHome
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
# The levels, in the order a robot's brief joins them: what every project needs, then this project, then this run.
GLOBAL, PROJECT, SESSION = "global", "project", "session"
LEVELS = (GLOBAL, PROJECT, SESSION)


class BriefLevelUnknown(ValueError):
    """An edit named a level that is none of global, project and session."""

    def __init__(self, level: str) -> None:
        super().__init__(f"robot instructions have no level {level!r}: name one of {', '.join(LEVELS)}")
        self.level = level


class BriefLevelNotKept(LookupError):
    """An edit of a level kept nowhere, such as the session level while the chat works in no session: there is no file
    to write."""

    def __init__(self, level: str) -> None:
        super().__init__(f"the {level} robot instructions are kept nowhere for this chat: open a CDD session in it first")
        self.level = level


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
    def part(self) -> str:
        """Its heading and text, as the joined brief holds it; empty while it has no text."""
        text = self.text.strip()
        return f"## {self.name.capitalize()} instructions\n\n{text}" if text else ""

    def save(self, text: str) -> None:
        """Write text to its file, making its folder."""
        if self.file is None:
            raise BriefLevelNotKept(self.name)
        self.file.parent.mkdir(parents=True, exist_ok=True)
        self.file.write_text(text, encoding="utf-8")


@agent_toolset
class RobotBrief:
    """*RobotBrief* is what a chat's robots are told before their first card: the standing rules the queue ships, then
    the person's instructions at three levels. Global holds the CDD instructions and gotchas every robot of every project
    needs, in the stable lane's cdd home, which an install never writes over; project holds what every robot of one
    repository needs, in its .cdd folder, committed with it; session holds what the robots of one ticket's run need, in
    the folder of the session the chat has open. The hand-out joins them into one file in the chat's folder and names it,
    so a robot started after an edit reads the edit."""

    def __init__(self, chat: str, levels: list[BriefLevel], standing: Path, joined: Path) -> None:
        self._chat = chat
        self._levels = levels
        self._standing = standing
        self._joined = joined

    @classmethod
    @tool_subject
    def load(cls, chat: str, *, call: ToolCall) -> RobotBrief:
        """The robot instructions of chat, with chat empty of the chat the call came from: global in the cdd home, project
        in the checkout the chat works in, session in the folder of the session it has open; a call in no session keeps
        the session level nowhere."""
        named = chat.strip() or call.chat_id
        work_folder = getattr(call.session, "work_folder", None)
        levels = [BriefLevel(GLOBAL, CddHome().lanes_folder / BRIEF_FILE),
                  BriefLevel(PROJECT, Path(call.project) / PROJECT_FOLDER / BRIEF_FILE if call.project is not None else None),
                  BriefLevel(SESSION, Path(work_folder) / BRIEF_FILE if work_folder is not None else None)]
        return cls(named, levels, STANDING_RULES, CHATS_FOLDER.path / named / BRIEF_FILE)

    @property
    @data_field
    def levels(self) -> list[BriefLevel]:
        """Global, project and session, in the order they are joined."""
        return list(self._levels)

    @mcp
    @agent_tool
    def show_whole(self) -> RobotBrief:
        """Answer the robots' instructions at each level, global, project and session, in the order a robot's brief joins them: each level's name, the whole path of the file it is kept in (empty for a level kept nowhere, such as the session level of a chat in no session) and its text, empty while its file is not there. The queue band draws them."""
        return self

    @mcp
    @agent_tool
    def edit(self, level: str, text: str) -> dict:
        """Save text as the robots' instructions at level: global (every robot of every project, kept in the cdd home, which a reinstall keeps), project (every robot of this repository, its .cdd/robot-brief.md) or session (the robots of the session this chat has open, its folder's robot-brief.md). Each robot started after it reads it in its brief. A level that is none of the three, or one kept nowhere, is refused. Answers only that it worked."""
        self._level(level).save(text)
        return {"ok": True}

    @mcp
    @agent_tool
    def join(self) -> dict:
        """Write the brief a robot reads before its first card into this chat's folder: the standing rules the queue ships, then the global, project and session instructions, in that order, each under its own heading, a level with no text left out, with the robots' official CDD tool list the standing rules name copied beside it. Answers the whole path of the file, which the hand-out names."""
        parts = [self._standing.read_text(encoding="utf-8").strip(), *(level.part for level in self._levels)]
        self._joined.parent.mkdir(parents=True, exist_ok=True)
        self._joined.write_text("\n\n".join(part for part in parts if part) + "\n", encoding="utf-8")
        tool_list = self._standing.with_name(CDD_TOOL_LIST)
        if tool_list.is_file():
            self._joined.with_name(CDD_TOOL_LIST).write_text(tool_list.read_text(encoding="utf-8"), encoding="utf-8")
        return {"path": str(self._joined)}

    def _level(self, name: str) -> BriefLevel:
        found = [level for level in self._levels if level.name == name.strip().casefold()]
        if not found:
            raise BriefLevelUnknown(name)
        return found[0]
