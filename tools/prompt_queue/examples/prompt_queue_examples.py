"""The examples the prompt queue's stories share: a chat's prompt queue in a throwaway folder, the items queued on it,
the steps the agent plans for one of them, and the bot and saved file the Build Queue In One Call stories use.

Scenarios: story_tests/queue-prompts-for-later/, one folder per story.
"""
from __future__ import annotations

from pathlib import Path

from tools.prompt_queue.prompt_queue import QUEUE_FILE, PromptStep, Queue
from space.session.spec_support.spec_folders import SPEC_FOLDERS

# Seed: the chat whose queue the stories work on.
CHAT = "chat-1"
# Seed: the prompts the person queued, first to be done first.
WRITE_THE_SCENARIOS = "Write the scenarios"
RUN_THE_UNIT_TIER = "Run the unit tier"
# Interaction: the steps the agent plans for Write the scenarios, in order.
READ_THE_EPIC = "Read the epic"
WRITE_THE_STORIES = "Write the stories"
VALIDATE_THE_SCENARIOS = "Validate the scenarios"
# Seed: the bot the Build Queue In One Call stories create, and its theme.
SPARK = "Spark"
RUNS_THE_TIERS = "Runs the tiers"
# Interaction: the items and steps an agent creates in one call.
RUN_THE_HEAVY_TIER = "Run the heavy tier"
RUN_THE_E2E_TIER = "Run the e2e tier"
RUN_IT = "Run it"
FIX_IT = "Fix it"
RUN_THE_SPECS = "Run the specs"
FIX_WHAT_FAILS = "Fix what fails"
# Seed: the card the Give Each Task Its CDD Direction story plans, and its steps' words.
ADD_THE_PAUSE_BUTTON = "Add the pause button"
WRITE_THE_CODE = "Write the code"
# Interaction: the CDD direction each step is given: the practices, fidelities, formats and actions its work uses.
STORIES_SCENARIOS_IN_MARKDOWN = {"practices": ["Stories"], "fidelities": ["scenarios"], "formats": ["markdown"], "actions": ["generate"]}
CLEAN_ENGINEERING_CODE_IN_PYTHON = {"practices": ["Clean Engineering"], "fidelities": ["code"], "formats": ["python"], "actions": ["generate"]}
# Interaction: a direction naming a fidelity Stories does not have.
STORIES_WIREFRAMES = {"practices": ["Stories"], "fidelities": ["wireframes"]}
# Interaction: the file a queue is saved to and built again from, and one that is not there.
SAVED_QUEUE = "saved-queue.json"
MISSING_FILE = "missing.json"
# Interaction: a prompt id the queue does not hold.
MISSING_PROMPT = "z"


def steps(*planned: tuple[str, str]) -> list[PromptStep]:
    """The steps planned, each its text and its state: pending, in_progress, or done."""
    return [{"text": text, "state": state} for text, state in planned]


def three_steps_pending() -> list[PromptStep]:
    """Read the epic, Write the stories and Validate the scenarios, none started."""
    return steps((READ_THE_EPIC, "pending"), (WRITE_THE_STORIES, "pending"), (VALIDATE_THE_SCENARIOS, "pending"))


def seed_queue(*texts: str) -> Queue:
    """CHAT's queue in a folder of its own, holding texts in order."""
    return seed_queue_in(Path(SPEC_FOLDERS.made()), *texts)


def seed_queue_in(folder: Path, *texts: str) -> Queue:
    """CHAT's queue kept in folder, its queue archive beside it, holding texts in order."""
    queue = Queue(CHAT, folder / QUEUE_FILE)
    for text in texts:
        queue.new_item(text, title=text)
    return queue


def id_of(queue: Queue, text: str) -> str:
    """The id of the item whose text is text."""
    return next(prompt.id for prompt in queue.prompts if prompt.text == text)


def steps_of(queue: Queue, text: str) -> list[PromptStep]:
    """The steps the queue answers for the item whose text is text; none when it has none."""
    return next(prompt for prompt in queue.prompts if prompt.text == text).listed_steps

# Interaction: an image pasted in a queued draft, as its file is named, and its bytes: a one-pixel PNG.
SCREENSHOT_NAME = "screenshot.png"
SCREENSHOT_PNG = bytes.fromhex(
    "89504e470d0a1a0a0000000d4948445200000001000000010806000000"
    "1f15c4890000000d4944415478da63f8ffff3f0005fe02fea7d6a49f0000000049454e44ae426082"
)
