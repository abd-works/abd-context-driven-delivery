"""Heavy spec: several real processes change one session's comments at the same moment, as the board, the Files app
and an agent's file-comments.fix do to one ticket's session (ember-04): every comment each one adds is kept."""
import json
import subprocess
import sys
import time
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[3]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from expects import equal, expect
from mamba import before, context, description, it

from space.session import Sessions
from space.session.spec_support.spec_folders import SPEC_FOLDERS

SESSION = "book-pet-visits"
PROCESSES = 4
COMMENTS_EACH = 6
# Seconds the processes are given to start, so every one adds its first comment at the same moment.
START_TOGETHER_SECONDS = 3.0

# One process: it waits for the shared moment, then comments on a ticket of its own for each of its comments, and
# prints the additions that were refused.
COMMENTER = """
import json, sys, time
from pathlib import Path
from space.session import Sessions
project, place, count, start = Path(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3]), float(sys.argv[4])
comments = Sessions(project).named("book-pet-visits").file_comments
while time.time() < start:
    pass
refused = []
for number in range(count):
    try:
        comments.add_about(f"ticket runa-{place}-{number}", "x", f"comment {place}-{number}")
    except Exception as error:
        refused.append(f"{type(error).__name__}: {error}")
print(json.dumps({"refused": refused}))
"""


def project_with_session() -> Path:
    """A plain folder holding the session book-pet-visits, with no comment yet."""
    project = Path(SPEC_FOLDERS.made(prefix="comment-processes-"))
    folder = project / ".sessions" / SESSION
    folder.mkdir(parents=True)
    (folder / "session.json").write_text(json.dumps({"name": SESSION, "title": "Book pet visits"}), encoding="utf-8")
    return project


def commenters(project: Path) -> list[dict]:
    """Run PROCESSES processes, all starting their comments together; answers what each printed."""
    start = time.time() + START_TOGETHER_SECONDS
    started = [
        subprocess.Popen([sys.executable, "-c", COMMENTER, str(project), str(place), str(COMMENTS_EACH), str(start)], cwd=_REPO_ROOT, stdout=subprocess.PIPE, text=True)
        for place in range(PROCESSES)
    ]
    return [json.loads(process.communicate()[0].strip().splitlines()[-1]) for process in started]


with description("a session's comments changed by several processes at once") as self:
    with context("that four processes each comment on six tickets in, all at the same moment"):
        with before.all:
            self.project = project_with_session()
            self.answers = commenters(self.project)
            self.kept = [comment.anchor for comment in Sessions(self.project).named(SESSION).file_comments.subject_comments]

        with it("should refuse no comment"):
            expect([refusal for answer in self.answers for refusal in answer["refused"]]).to(equal([]))

        with it("should keep every comment each process added"):
            expected = sorted(f"ticket runa-{place}-{number}" for place in range(PROCESSES) for number in range(COMMENTS_EACH))
            expect(sorted(self.kept)).to(equal(expected))
