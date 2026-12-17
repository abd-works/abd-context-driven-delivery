"""The repository's commits a run is joined to, by the card ids their messages name, and the guidance commit each run
started from."""
from __future__ import annotations

import bisect
import re
import subprocess
from collections import defaultdict
from datetime import datetime
from pathlib import Path

from harness.evals.traces.run_record import CommitDelta

CARD = re.compile(r"(?<![0-9a-f-])[0-9a-f]{12}(?![0-9a-f-])")
"""A card id: twelve hex digits standing alone, never the last part of a chat id or other longer id."""
GUIDANCE_FOLDERS = ("cdd_guidance/", ".cdd/", ".claude/rules/", "cdd_guidance/rules/")
SPEC_PATH = re.compile(r"(_spec\.py|_story\.test\.py|\.spec\.ts|\.test\.ts)$")
SUBJECT_CHARS = 160
# How long after a run's last entry a commit naming its card still counts as the run's: a commit takes a moment to land.
COMMIT_SLACK_SECONDS = 120
NUMSTAT_CELLS = 3
# The guidance files as git pathspecs, the same files is_guidance counts.
GUIDANCE_PATHSPECS = ("AGENTS.md", *(f":(glob){folder}**/*.md" for folder in GUIDANCE_FOLDERS))


def is_guidance(path: str) -> bool:
    """Prose guidance: markdown under the guidance folders, and AGENTS.md; the code under cdd_guidance is not guidance."""
    return path == "AGENTS.md" or (path.startswith(GUIDANCE_FOLDERS) and path.endswith(".md"))


def _moment(stamp: str) -> datetime:
    return datetime.fromisoformat(stamp.replace("Z", "+00:00"))


class Commits:
    """The repository's commits a run is joined to: those naming each card, and those that changed guidance, so a run knows the guidance it ran under and the commits it made."""

    def __init__(self, commits: list[tuple[CommitDelta, list[str], str]]) -> None:
        """commits: each commit's delta, the paths it changed and its message."""
        self._by_card: dict[str, list[CommitDelta]] = defaultdict(list)
        guidance: list[tuple[datetime, str]] = []
        for delta, paths, message in commits:
            for card in set(CARD.findall(message)):
                self._by_card[card].append(delta)
            if any(is_guidance(path) for path in paths):
                guidance.append((_moment(delta.at), delta.hash))
        guidance.sort()
        self._guidance_times = [at for at, _ in guidance]
        self._guidance_hashes = [commit for _, commit in guidance]

    @staticmethod
    def from_git(repo: Path, since: str) -> Commits:
        """The commits of every branch of the repository at repo, local and remote, since the date or moment since; none
        when repo is no git checkout, so a run kept outside one is still recorded. Other refs are left out: they hold
        thousands more commits, such as kept stashes, whose diffs take minutes to count."""
        if not (repo / ".git").exists():
            return Commits([])
        log = _GitLog(repo, since)
        messages = dict(log.messages())
        return Commits([*log.guidance_before(), *((delta, paths, messages.get(delta.hash, "")) for delta, paths in log.deltas())])

    def made_during(self, cards: list[str], started: datetime, ended: datetime) -> list[CommitDelta]:
        """The commits naming any of cards made from started until shortly after ended, oldest first."""
        found = {delta.hash: delta for card in cards for delta in self._by_card.get(card, [])
                 if (_moment(delta.at) - started).total_seconds() >= 0 and (_moment(delta.at) - ended).total_seconds() <= COMMIT_SLACK_SECONDS}
        return sorted(found.values(), key=lambda delta: delta.at)

    def guidance_at(self, started: datetime) -> str:
        """The last commit that changed guidance before started; empty when none is known."""
        place = bisect.bisect_right(self._guidance_times, started)
        return self._guidance_hashes[place - 1] if place else ""


class _GitLog:
    """git log of every branch since a moment, read as messages and as each commit's changed paths."""

    def __init__(self, repo: Path, since: str) -> None:
        self._repo = repo
        self._since = since

    def messages(self):
        out = self._log("--format=%H%x1f%B%x1e")
        for part in out.split("\x1e"):
            if "\x1f" in part:
                commit, message = part.split("\x1f", 1)
                yield commit.strip(), message

    def deltas(self):
        out = self._log("--numstat", "--format=@@%H%x1f%aI%x1f%s")
        for block in out.split("@@")[1:]:
            head, _, body = block.partition("\n")
            commit, at, subject = (head.split("\x1f") + ["", ""])[:3]
            yield self._delta(commit.strip(), at, subject, body)

    def guidance_before(self) -> list[tuple[CommitDelta, list[str], str]]:
        """The last commit that changed guidance before since, so a run starting soon after it knows its guidance."""
        out = subprocess.run(["git", "-C", str(self._repo), "log", "--branches", "--remotes", "--no-merges", "-1", f"--before={self._since}", "--format=%H%x1f%aI%x1f%s", "--", *GUIDANCE_PATHSPECS],
                             capture_output=True, text=True, encoding="utf-8", errors="replace").stdout.strip()
        if not out:
            return []
        commit, at, subject = (out.split("\x1f") + ["", ""])[:3]
        return [(CommitDelta(commit, at, subject[:SUBJECT_CHARS], 0, 0, 0, 0, 1), ["AGENTS.md"], "")]

    def _delta(self, commit: str, at: str, subject: str, body: str) -> tuple[CommitDelta, list[str]]:
        paths, added, removed = [], 0, 0
        for row in body.splitlines():
            cells = row.split("\t")
            if len(cells) == NUMSTAT_CELLS:
                added += int(cells[0]) if cells[0].isdigit() else 0
                removed += int(cells[1]) if cells[1].isdigit() else 0
                paths.append(cells[2])
        specs = sum(1 for path in paths if SPEC_PATH.search(path))
        guidance = sum(1 for path in paths if is_guidance(path))
        return CommitDelta(commit, at, subject[:SUBJECT_CHARS], len(paths), added, removed, specs, guidance), paths

    def _log(self, *shape: str) -> str:
        return subprocess.run(["git", "-C", str(self._repo), "log", "--branches", "--remotes", "--no-merges", f"--since={self._since}", *shape],
                              capture_output=True, text=True, encoding="utf-8", errors="replace").stdout
