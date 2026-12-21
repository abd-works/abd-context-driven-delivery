"""Heavy spec: several real processes change one chat's comments at the same moment, as the board, the Files app and an
agent's comments.fix do to one chat's comments (ember-04): every comment each one adds is kept. Moved here from
space/session/files/file_comments_heavy_spec.py with FileComments' behaviour (card a3aaf73b9434)."""
import json
import os
import subprocess
import sys
import time
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from expects import equal, expect
from mamba import after, before, context, description, it

from harness.chat.chat import Chat
from space.session.spec_support.spec_folders import SPEC_FOLDERS
from space.work_state import WorkState

SESSION = "book-pet-visits"
CHAT = "c0ffee-commenting-chat"
PROCESSES = 4
COMMENTS_EACH = 6
# Seconds the processes are given to start, so every one adds its first comment at the same moment.
START_TOGETHER_SECONDS = 3.0

# One process: it waits for the shared moment, then comments on a ticket of its own for each of its comments, and
# prints the additions that were refused.
COMMENTER = """
import json, sys, time
import space.session
from harness.chat.comments import Comments
chat, place, count, start = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), float(sys.argv[4])
comments = Comments.load(chat)
while time.time() < start:
    pass
refused = []
for number in range(count):
    try:
        comments.add(practice="", path="", text=f"comment {place}-{number}", subject=f"ticket runa-{place}-{number}", about="x")
    except Exception as error:
        refused.append(f"{type(error).__name__}: {error}")
print(json.dumps({"refused": refused}))
"""


def project_with_session() -> Path:
    """A plain folder holding the session book-pet-visits, saved as the one open, with no comment yet."""
    project = Path(SPEC_FOLDERS.made(prefix="comment-processes-"))
    folder = project / ".sessions" / SESSION
    folder.mkdir(parents=True)
    (folder / "session.json").write_text(json.dumps({"name": SESSION, "title": "Book pet visits"}), encoding="utf-8")
    WorkState(project).session = SESSION
    return project


def commenters() -> list[dict]:
    """Run PROCESSES processes, all starting their comments together; answers what each printed."""
    start = time.time() + START_TOGETHER_SECONDS
    started = [
        subprocess.Popen([sys.executable, "-c", COMMENTER, CHAT, str(place), str(COMMENTS_EACH), str(start)], cwd=_REPO_ROOT, stdout=subprocess.PIPE, text=True)
        for place in range(PROCESSES)
    ]
    return [json.loads(process.communicate()[0].strip().splitlines()[-1]) for process in started]


with description("a chat's comments changed by several processes at once") as self:
    with context("that four processes each comment on six tickets in, all at the same moment"):
        with before.all:
            os.environ["CDD_CHATS_FOLDER"] = SPEC_FOLDERS.made(prefix="chats-")
            self.project = project_with_session()
            Chat.load(CHAT).check_in(is_busy=False, folder=str(self.project))
            self.answers = commenters()
            self.kept = [comment.anchor for comment in Chat.load(CHAT).comments.every]

        with after.all:
            os.environ.pop("CDD_CHATS_FOLDER", None)

        with it("should refuse no comment"):
            expect([refusal for answer in self.answers for refusal in answer["refused"]]).to(equal([]))

        with it("should keep every comment each process added"):
            expected = sorted(f"ticket runa-{place}-{number}" for place in range(PROCESSES) for number in range(COMMENTS_EACH))
            expect(sorted(self.kept)).to(equal(expected))
