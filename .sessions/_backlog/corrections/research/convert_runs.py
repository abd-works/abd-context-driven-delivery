"""Convert the runs CDD already has into run records (see run_record.py), as far back as the transcripts reach.

Reads, and changes none of them:
- the robot transcripts: <projects>/<chat>/subagents/agent-*.jsonl with their .meta.json;
- the lead chats' transcripts: <projects>/<chat>.jsonl;
- robot-runs.jsonl under <chats>/<chat>/, for the outcome the queue recorded;
- git, for the commits naming a card and the guidance commit a run started from.

Writes one runs.jsonl per session into <out>/<session>/queue-archive/, and interruptions-to-label.jsonl beside this
script: each interruption with the message the person wrote after it, for labelling as a correction or not.

    python convert_runs.py --repo C:/dev/abd-cdd-graph-fixes --out C:/dev/abd-cdd-graph-fixes/.sessions
"""
from __future__ import annotations

import argparse
import bisect
import glob
import json
import os
import re
import subprocess
import sys
from collections import defaultdict
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from run_record import IDLE_SECONDS, CommitDelta, Digest, RunRecord, Score  # noqa: E402

CARD = re.compile(r"(?<![0-9a-f-])[0-9a-f]{12}(?![0-9a-f-])")
"""A card id: twelve hex digits standing alone, never the last part of a chat id or other longer id."""
BRACKETED_CARD = re.compile(r"\[([0-9a-f]{12})\]")
QUEUE_TOOL = re.compile(r"(item_|item-step_|prompt-queue_|queue_|bot_)")
WRITE_TOOLS = {"Edit", "Write", "NotebookEdit", "MultiEdit"}
INTERRUPTED = "[Request interrupted by user"
GUIDANCE_FOLDERS = ("cdd_guidance/", ".cdd/", ".claude/rules/", "cdd_guidance/rules/")


def is_guidance(path: str) -> bool:
    """Prose guidance: markdown under the guidance folders, and AGENTS.md; the code under cdd_guidance is not guidance."""
    return path == "AGENTS.md" or (path.startswith(GUIDANCE_FOLDERS) and path.endswith(".md"))
SPEC_PATH = re.compile(r"(_spec\.py|_story\.test\.py|\.spec\.ts|\.test\.ts)$")
REPORT_CHARS = 1500
ERROR_SAMPLES = 5
FILES_WRITTEN_KEPT = 30
FOLLOW_UP_SECONDS = 600
RUN_OUTCOME_WINDOW_SECONDS = 900
QUEUE_OUTCOMES = {
    "done": "done",
    "waiting on the person": "waiting_on_decision",
    "waiting on another chat": "waiting_on_chat",
    "stopped, card not done": "stopped_not_done",
    "handed off": "handed_off",
}


def when(stamp: str) -> datetime:
    return datetime.fromisoformat(stamp.replace("Z", "+00:00"))


def text_of(content) -> str:
    if isinstance(content, str):
        return content
    if not isinstance(content, list):
        return ""
    return "\n".join(block.get("text", "") for block in content if isinstance(block, dict) and block.get("type") == "text")


def transcript_entries(path: str):
    """Each user or assistant entry of a transcript, in order, skipping the large request copies unread."""
    with open(path, encoding="utf-8", errors="replace") as lines:
        for line in lines:
            if not line.startswith('{"parentUuid"'):
                continue
            try:
                entry = json.loads(line)
            except json.JSONDecodeError:
                continue
            if entry.get("type") in ("user", "assistant") and entry.get("timestamp"):
                yield entry


CHECKOUT = re.compile(r"[\\/]dev[\\/](abd-[^\\/]+)", re.IGNORECASE)


def session_of(cwd: str) -> str:
    """The CDD session a folder works in: main for the main checkout, else the ticket its worktree is named for; a folder
    below a checkout, such as a robot's own worktree under .claude/worktrees, belongs to that checkout."""
    found = CHECKOUT.search(cwd or "")
    name = found.group(1) if found else ""
    if not name:
        return "unknown"
    if name == "abd-context-driven-delivery":
        return "main"
    return name[len("abd-cdd-"):] if name.startswith("abd-cdd-") else name


class Commits:
    """The repository's commits since the transcripts began: which name each card, and which changed guidance."""

    def __init__(self, repo: str, since: str) -> None:
        self._by_card: dict[str, list[CommitDelta]] = defaultdict(list)
        self._guidance_times: list[datetime] = []
        self._guidance_hashes: list[str] = []
        self._read(repo, since)

    def _read(self, repo: str, since: str) -> None:
        messages = self._messages(repo, since)
        for delta, paths in self._deltas(repo, since, messages):
            for card in set(CARD.findall(messages[delta.hash])):
                self._by_card[card].append(delta)
            if any(is_guidance(path) for path in paths):
                self._guidance_times.append(when(delta.at))
                self._guidance_hashes.append(delta.hash)
        order = sorted(range(len(self._guidance_times)), key=self._guidance_times.__getitem__)
        self._guidance_times = [self._guidance_times[i] for i in order]
        self._guidance_hashes = [self._guidance_hashes[i] for i in order]

    def _messages(self, repo: str, since: str) -> dict[str, str]:
        out = subprocess.run(["git", "-C", repo, "log", "--all", "--no-merges", f"--since={since}", "--format=%H%x1f%B%x1e"], capture_output=True, text=True, encoding="utf-8", errors="replace").stdout
        return {part.split("\x1f", 1)[0].strip(): part.split("\x1f", 1)[1] for part in out.split("\x1e") if "\x1f" in part}

    def _deltas(self, repo: str, since: str, messages: dict[str, str]):
        out = subprocess.run(["git", "-C", repo, "log", "--all", "--no-merges", f"--since={since}", "--numstat", "--format=@@%H%x1f%aI%x1f%s"], capture_output=True, text=True, encoding="utf-8", errors="replace").stdout
        for block in out.split("@@")[1:]:
            head, _, body = block.partition("\n")
            commit, at, subject = (head.split("\x1f") + ["", ""])[:3]
            paths, added, removed = [], 0, 0
            for row in body.splitlines():
                cells = row.split("\t")
                if len(cells) == 3:
                    added += int(cells[0]) if cells[0].isdigit() else 0
                    removed += int(cells[1]) if cells[1].isdigit() else 0
                    paths.append(cells[2])
            specs = sum(1 for path in paths if SPEC_PATH.search(path))
            guidance = sum(1 for path in paths if is_guidance(path))
            yield CommitDelta(commit, at, subject[:160], len(paths), added, removed, specs, guidance), paths

    def made_during(self, cards: list[str], started: datetime, ended: datetime) -> list[CommitDelta]:
        slack = 120
        found = {delta.hash: delta for card in cards for delta in self._by_card.get(card, [])
                 if (when(delta.at) - started).total_seconds() >= 0 and (when(delta.at) - ended).total_seconds() <= slack}
        return sorted(found.values(), key=lambda delta: delta.at)

    def guidance_at(self, started: datetime) -> str:
        place = bisect.bisect_right(self._guidance_times, started)
        return self._guidance_hashes[place - 1] if place else ""


class QueueOutcomes:
    """The outcome the prompt queue recorded for each robot turn, from robot-runs.jsonl, for matching to a transcript's run."""

    def __init__(self, chats_folder: str) -> None:
        self._by_chat_card: dict[tuple[str, str], list[tuple[datetime, str, int]]] = defaultdict(list)
        for path in glob.glob(os.path.join(chats_folder, "*", "robot-runs.jsonl")):
            chat = Path(path).parent.name
            for line in open(path, encoding="utf-8"):
                try:
                    run = json.loads(line)
                except json.JSONDecodeError:
                    continue
                self._by_chat_card[(chat, run["card"])].append((when(run["at"]), run["outcome"], run.get("tokens", 0)))

    def outcome(self, chat: str, cards: list[str], ended: datetime) -> str:
        best = None
        for card in cards:
            for at, outcome, _ in self._by_chat_card.get((chat, card), []):
                gap = abs((at - ended).total_seconds())
                if gap <= RUN_OUTCOME_WINDOW_SECONDS and (best is None or gap < best[0]):
                    best = (gap, outcome)
        return QUEUE_OUTCOMES.get(best[1], "stopped_not_done") if best else ""


class RunReader:
    """Splits one transcript into runs and writes each run's digest."""

    def __init__(self, path: str, kind: str, chat: str, agent: str, robot: str) -> None:
        self.path, self.kind, self.chat, self.agent, self.robot = path, kind, chat, agent, robot

    def runs(self):
        """Each run: the entries from a message that starts work until the next one."""
        current: list[dict] = []
        for entry in transcript_entries(self.path):
            if self._starts_run(entry) and current:
                yield current
                current = []
            current.append(entry)
        if current:
            yield current

    def _starts_run(self, entry: dict) -> bool:
        if entry["type"] != "user" or entry.get("toolUseResult") is not None:
            return False
        message = text_of(entry["message"].get("content")).lstrip()
        if not message or message.startswith(("<system-reminder>", "This session is being continued", INTERRUPTED, "<local-command", "<command-name>/compact")):
            return False
        if self.kind == "robot":
            return message.startswith(("The coordinator sent a message", "You are robot", "Card ["))
        return (entry.get("origin") or {}).get("kind") in ("human", "plugin", "peer", "task-notification", None)


def digest_of(entries: list[dict]) -> tuple[Digest, set[str], dict]:
    """The run's digest, the cards its queue tool calls named, and its token and time figures."""
    digest = Digest()
    cards: set[str] = set()
    figures = {"output": 0, "peak": 0, "events": []}
    for entry in entries:
        message = entry["message"]
        if entry["type"] == "assistant":
            _read_assistant(message, digest, cards, figures)
        else:
            _read_user(entry, message, digest, figures)
    digest.files_written = digest.files_written[:FILES_WRITTEN_KEPT]
    return digest, cards, figures


def _read_assistant(message: dict, digest: Digest, cards: set[str], figures: dict) -> None:
    usage = message.get("usage") or {}
    figures["output"] += usage.get("output_tokens", 0) or 0
    context = sum(usage.get(key, 0) or 0 for key in ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens"))
    figures["peak"] = max(figures["peak"], context)
    for block in message.get("content") or []:
        if not isinstance(block, dict):
            continue
        if block.get("type") == "text" and block.get("text", "").strip():
            digest.final_report = block["text"][:REPORT_CHARS]
        if block.get("type") != "tool_use":
            continue
        name, given = block.get("name", ""), block.get("input") or {}
        digest.tool_calls[name] = digest.tool_calls.get(name, 0) + 1
        _read_tool_call(name, given, digest, cards, figures)


def _read_tool_call(name: str, given: dict, digest: Digest, cards: set[str], figures: dict) -> None:
    if name == "Read":
        digest.files_read += 1
    if name in WRITE_TOOLS and given.get("file_path") and given["file_path"] not in digest.files_written:
        digest.files_written.append(given["file_path"])
    if name == "SubagentHandback":
        digest.final_report = str(given.get("message", ""))[:REPORT_CHARS]
    if QUEUE_TOOL.search(name):
        named = set(CARD.findall(json.dumps(given)))
        cards.update(named)
        figures["events"].append((name, sorted(named), json.dumps(given)[:400]))


def _read_user(entry: dict, message: dict, digest: Digest, figures: dict) -> None:
    content = message.get("content")
    if isinstance(content, str) and content.startswith("This session is being continued"):
        digest.compactions += 1
    if not isinstance(content, list):
        return
    for block in content:
        if not isinstance(block, dict):
            continue
        if block.get("type") == "text" and block.get("text", "").startswith("This session is being continued"):
            digest.compactions += 1
        if block.get("type") == "tool_result" and block.get("is_error"):
            digest.tool_errors += 1
            if len(digest.error_samples) < ERROR_SAMPLES:
                digest.error_samples.append(text_of(block.get("content")) [:200] or str(block.get("content"))[:200])


def seconds_split(entries: list[dict]) -> tuple[int, int]:
    """Working and waiting seconds: a gap between entries longer than IDLE_SECONDS is waiting."""
    working = waiting = 0
    times = [when(entry["timestamp"]) for entry in entries]
    for before, after in zip(times, times[1:]):
        gap = (after - before).total_seconds()
        if gap > IDLE_SECONDS:
            waiting += gap
        else:
            working += max(gap, 0)
    return int(working), int(waiting)


def why_stopped(kind: str, queue_outcome: str, events: list, ended_cleanly: bool, interrupted: bool) -> tuple[str, str]:
    """Why the run stopped, from hard signals only: the queue's own record, a done or wait call, an interruption, or a
    transcript that ends mid-work. Anything else is unknown, to be labelled by reading the run, never guessed."""
    if queue_outcome:
        return queue_outcome, "robot-runs"
    names = [event[0].split("__")[-1] for event in events]
    if interrupted:
        return "interrupted", "transcript"
    if any(name.endswith(("item_done", "prompt-queue_done")) for name in names):
        return "done", "transcript"
    if any(name.endswith(("item_wait_on_person", "item_wait_on_chat")) for name in names):
        return "waiting_on_decision" if any(name.endswith("item_wait_on_person") for name in names) else "waiting_on_chat", "transcript"
    if not ended_cleanly:
        return "ran_out", "transcript"
    return ("turn_ended", "transcript") if kind == "lead" else ("unknown", "")


ROBOT_NAME = (re.compile(r"You are robot \*\*([\w -]+?)\*\*"), re.compile(r"You are ([\w-]+) robot"), re.compile(r"You are robot ([\w-]+)"))
ROBOT_DESCRIPTION = re.compile(r"^([\w -]{2,30}?)(?: \d+)?:")
ROBOT_AGENTS = ("strategic-robot", "tactical-robot")
REVIEW_OPENINGS = re.compile(r"^\s*(Review the commits of card|You are a short-lived reviewer|You are Judge|Judge the)", re.IGNORECASE)


def is_review(robot: str, first_prompt: str) -> bool:
    """A review: a judge or reviewer reading a card's commits, never the card being worked again."""
    return bool(REVIEW_OPENINGS.match(first_prompt)) or robot.lower().startswith(("judge", "review"))


def robot_name(meta: dict, first_prompt: str) -> str:
    for pattern in ROBOT_NAME:
        found = pattern.search(first_prompt[:600])
        if found:
            return found.group(1).strip()
    found = ROBOT_DESCRIPTION.match(meta.get("description", ""))
    return found.group(1).strip() if found else ""


def is_robot(meta: dict, first_prompt: str) -> bool:
    return (meta.get("agentType") in ROBOT_AGENTS or first_prompt.lstrip().startswith("Card [")
            or bool(ROBOT_NAME[0].search(first_prompt[:600])) or "queue card" in first_prompt[:600])


def ended_cleanly(entries: list[dict]) -> bool:
    for entry in reversed(entries):
        if entry["type"] != "assistant":
            continue
        message = entry["message"]
        names = [block.get("name") for block in message.get("content") or [] if isinstance(block, dict) and block.get("type") == "tool_use"]
        return "SubagentHandback" in names or message.get("stop_reason") == "end_turn"
    return False


class Converter:
    """Turns every transcript into run records and gathers the interruptions to label."""

    def __init__(self, commits: Commits, outcomes: QueueOutcomes, labels: dict[str, str]) -> None:
        self.commits, self.outcomes, self.labels = commits, outcomes, labels
        self.runs: list[RunRecord] = []
        self.interruptions: list[dict] = []

    def robot_transcript(self, path: str) -> None:
        meta_path = path[:-len(".jsonl")] + ".meta.json"
        meta = json.load(open(meta_path, encoding="utf-8")) if os.path.exists(meta_path) else {}
        chat = Path(path).parent.parent.name
        agent = Path(path).stem.replace("agent-", "")
        reader = RunReader(path, "robot", chat, agent, "")
        for number, entries in enumerate(reader.runs()):
            first = text_of(entries[0]["message"].get("content"))
            if number == 0:
                if not is_robot(meta, first):
                    return
                reader.robot = robot_name(meta, first)
            prompt_cards = BRACKETED_CARD.findall(first[:4000])
            reader.kind = "review" if is_review(reader.robot, first) else "robot"
            self._add(reader, number, entries, prompt_cards)

    def lead_transcript(self, path: str) -> None:
        chat = Path(path).stem
        reader = RunReader(path, "lead", chat, "", "lead")
        for number, entries in enumerate(reader.runs()):
            self._note_interruptions(chat, entries)
            self._add(reader, number, entries, [])

    def _add(self, reader: RunReader, number: int, entries: list[dict], prompt_cards: list[str]) -> None:
        digest, called_cards, figures = digest_of(entries)
        cards = sorted(set(prompt_cards) | called_cards)
        if not cards:
            return
        started, ended = when(entries[0]["timestamp"]), when(entries[-1]["timestamp"])
        working, waiting = seconds_split(entries)
        queue_outcome = self.outcomes.outcome(reader.chat, cards, ended) if reader.kind != "lead" else ""
        interrupted = any(True for _ in self._interruptions_in(entries))
        stopped, source = why_stopped(reader.kind, queue_outcome, figures["events"], reader.kind == "lead" or ended_cleanly(entries), interrupted)
        cwd = next((entry.get("cwd") for entry in entries if entry.get("cwd")), "")
        record = RunRecord(
            run_id=f"{reader.chat[:8]}-{reader.agent[:8] or 'lead'}-{number}", kind=reader.kind, session=session_of(cwd),
            chat=reader.chat, agent=reader.agent, robot=reader.robot, cards=cards,
            started=entries[0]["timestamp"], ended=entries[-1]["timestamp"], working_seconds=working, waiting_seconds=waiting,
            output_tokens=figures["output"], peak_context_tokens=figures["peak"], why_stopped=stopped, why_stopped_source=source,
            guidance_commit=self.commits.guidance_at(started), commits=self.commits.made_during(cards, started, ended),
            digest=digest, transcript=reader.path, scores=self._scores(entries, figures["events"]))
        self.runs.append(record)

    def _scores(self, entries: list[dict], events: list) -> list[Score]:
        scores = []
        for name, cards, given in events:
            short = name.split("__")[-1]
            if short.endswith(("item_reopen", "prompt-queue_reopen")):
                scores.append(Score("reopened", 1, "lead", "", given[:200]))
            elif short.endswith("item_add_interruption"):
                scores.append(Score("interruption_filed", 1, "lead", "", given[:300]))
            elif short.endswith("item_answer"):
                scores.append(Score("answered", 1, "person", "", given[:200]))
        for at, words in self._interruptions_in(entries):
            label = self.labels.get(at, "correction")
            scores.append(Score("interrupted", label, "person", at, words[:300]))
        return scores

    def _interruptions_in(self, entries: list[dict]):
        for place, entry in enumerate(entries):
            if entry["type"] == "user" and text_of(entry["message"].get("content")).lstrip().startswith(INTERRUPTED):
                yield entry["timestamp"], self._words_after(entries, place)

    def _words_after(self, entries: list[dict], place: int) -> str:
        start = when(entries[place]["timestamp"])
        for entry in entries[place + 1:]:
            if (when(entry["timestamp"]) - start).total_seconds() > FOLLOW_UP_SECONDS:
                break
            if entry["type"] == "user" and (entry.get("origin") or {}).get("kind") == "human":
                return text_of(entry["message"].get("content")).strip()
        return ""

    def _note_interruptions(self, chat: str, entries: list[dict]) -> None:
        """An interruption's words are the person's next message, which opens the next run; keep both for labelling."""
        for place, entry in enumerate(entries):
            if entry["type"] == "user" and text_of(entry["message"].get("content")).lstrip().startswith(INTERRUPTED):
                self.interruptions.append({"at": entry["timestamp"], "chat": chat, "before": self._agent_text_before(entries, place)})

    def _agent_text_before(self, entries: list[dict], place: int) -> str:
        for entry in reversed(entries[:place]):
            if entry["type"] == "assistant":
                text = text_of(entry["message"].get("content"))
                if text.strip():
                    return text[-300:]
        return ""


def attach_follow_ups(converter: Converter, lead_paths: list[str]) -> None:
    """Fill each interruption's words with the person's next message, which sits in the following run."""
    by_chat: dict[str, list[tuple[str, str]]] = defaultdict(list)
    for path in lead_paths:
        chat = Path(path).stem
        if not any(item["chat"] == chat for item in converter.interruptions):
            continue
        for entry in transcript_entries(path):
            if entry["type"] == "user" and (entry.get("origin") or {}).get("kind") == "human":
                by_chat[chat].append((entry["timestamp"], text_of(entry["message"].get("content")).strip()))
    for item in converter.interruptions:
        start = when(item["at"])
        item["words"] = next((words for at, words in by_chat[item["chat"]] if 0 <= (when(at) - start).total_seconds() <= FOLLOW_UP_SECONDS and words), "")


def write_out(converter: Converter, out_root: str, here: Path) -> dict[str, int]:
    per_session: dict[str, list[RunRecord]] = defaultdict(list)
    for run in converter.runs:
        per_session[run.session].append(run)
    counts = {}
    for session, runs in per_session.items():
        folder = Path(out_root) / session / "queue-archive"
        folder.mkdir(parents=True, exist_ok=True)
        with open(folder / "runs.jsonl", "w", encoding="utf-8") as kept:
            for run in sorted(runs, key=lambda run: run.started):
                kept.write(json.dumps(run.as_json(), ensure_ascii=False) + "\n")
        counts[session] = len(runs)
    with open(here / "interruptions-to-label.jsonl", "w", encoding="utf-8") as kept:
        for item in sorted(converter.interruptions, key=lambda item: item["at"]):
            kept.write(json.dumps(item, ensure_ascii=False) + "\n")
    return counts


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--projects", default=os.path.expanduser("~/.claude/projects"))
    parser.add_argument("--chats", default=os.path.expanduser("~/.claude/cdd-chats"))
    parser.add_argument("--since", default="2026-10-01")
    parser.add_argument("--limit", type=int, default=0, help="read only this many transcripts of each kind, for a quick try")
    given = parser.parse_args()
    here = Path(__file__).parent
    labels_path = here / "interruption-labels.json"
    labels = json.load(open(labels_path, encoding="utf-8")) if labels_path.exists() else {}
    converter = Converter(Commits(given.repo, given.since), QueueOutcomes(given.chats), labels)
    folders = glob.glob(os.path.join(given.projects, "C--dev-abd-c*"))
    robots = [path for folder in folders for path in glob.glob(os.path.join(folder, "*", "subagents", "agent-*.jsonl"))]
    leads = [path for folder in folders for path in glob.glob(os.path.join(folder, "*.jsonl"))]
    if given.limit:
        robots, leads = robots[:given.limit], leads[:given.limit]
    for count, path in enumerate(robots + leads):
        (converter.robot_transcript if "subagents" in path else converter.lead_transcript)(path)
        if count % 200 == 0:
            print(f"{count}/{len(robots) + len(leads)} transcripts, {len(converter.runs)} runs", flush=True)
    attach_follow_ups(converter, leads)
    print(json.dumps(write_out(converter, given.out, here), indent=1))
    print(f"interruptions: {len(converter.interruptions)}")


if __name__ == "__main__":
    main()
