"""QueuePlanning - what the prompt queue's lead calls to plan a goal: suggest the strategy that fits it, then set up the
queue with the one the person agreed to."""
from __future__ import annotations

from pathlib import Path

from cdd_guidance.practices.kanban.strategy import Strategies, StrategyReadings
from harness.agent_tools import agent_instructions, agent_tool, agent_toolset, tools
from harness.installation.files import skill
from harness.mcp.mcp_annotations import mcp

# The planning guide the lead reads, kept beside this toolset so it ships with CDD.
GUIDE = Path(__file__).parent / "planning.md"


@agent_toolset
class QueuePlanning:
    """Plan a goal onto the prompt queue: suggest the strategy that fits it, with exactly who does the work, then set
    up the queue with the one the person agreed to."""

    @mcp
    @agent_tool
    def guide(self) -> str:
        """Answer the planning guide: name the risks, get the context in, pick a strategy, suggest it, set up
        the bots, cut the cards, give each step its practices, and decide what the person checks."""
        return GUIDE.read_text(encoding="utf-8")

    @mcp
    @agent_tool
    def strategies(self) -> str:
        """List every strategy by name, each with when it fits, the increment it delivers and who does each part of the
        work. Read one with strategy."""
        return "\n".join(strategy.brief for strategy in Strategies().every())

    @mcp
    @agent_tool
    def strategy(self, name: str, chat: str = "") -> str:
        """Answer the strategy called name, after the whole path of its file, which the bots' instructions link: when
        it fits, the context it needs, its bots, cards, practices, checks and rules, and when to change to another.
        chat: the id of the chat reading it, which the lead passes as it passes it to every queue call: the queue then
        knows the strategy is in front of the lead, and leaves its Cards and Rules out of the answer to the next card
        cut of it. Read it before cutting the cards of a goal and again as the work goes on."""
        kept = Strategies().load(name)
        if chat.strip():
            StrategyReadings.of_chat(chat).read(kept.name)
        return f"File: {kept.file}\n\n{kept.text}"

    @mcp
    @agent_tool
    def next_strategies(self, name: str) -> str:
        """Answer when to change from the strategy called name, then each strategy it names to change to, with when that
        one fits and who does its work. Suggest the change to the person; never make it quietly."""
        kept = Strategies()
        strategy = kept.load(name)
        return "\n\n".join([strategy.part("Change strategy when"), *(kept.load(next_name).brief for next_name in strategy.next_names)])

    @mcp
    @skill
    @agent_instructions
    def suggest_strategy(self, goal: str) -> str:
        """Suggest one strategy for the goal {{goal}} before any of its cards go on the queue or any file changes, and again
        when it is planned again. A goal is any new work, even one small story or fix, whether or not bots will work it."""
        """Read the planning guide, the nearest .context and the code the goal touches, and name the goal's risks and what
        context is in hand, missing or out of date."""
        tools(self.guide)
        """List the strategies and read the one that fits. Join two only when the work needs both."""
        tools(self.strategies)
        tools(self.strategy)
        """Tell the person, in five lines: the strategy by its name, why it fits, the increment it delivers, by name, and the
        runner-up when it was close; who does the work, either "I work it myself" or each bot by name with what it owns; the cards in order, each with what done
        looks like; where they check; and what context is missing and how you will get it."""
        """Put a goal of one small card straight on the queue. For a goal of several cards, wait for their yes. Their choice
        of strategy wins over yours."""
        return "A strategy suggested for {{goal}}"

    @mcp
    @skill
    @agent_instructions
    def apply_strategy(self, name: str, goal: str, increment: str) -> str:
        """Set up the queue for the goal {{goal}} with the strategy {{name}}, once the person has agreed to it.

        increment: the name of the story map's increment, the thin slice, that the goal is delivered in; "none" only
        while the strategy's Increment line says none, such as during rounds of mockups."""
        """Read the strategy. Its Context, Bots, Cards, Practices, Tests, Checks and Rules are your instructions from here."""
        tools(self.strategy)
        """Get in what its Context part asks for before any card that needs it, with the tools the planning guide names.
        That work has cards of its own, first on the queue."""
        """Put the increment {{increment}} on the story map before any card builds one of its stories, unless it is none:
        create it with story-map.new_increment when the map does not have it, and add each of its stories with
        increment.add_story, in the order they are built. Name it in every card that delivers its stories."""
        """Put on the queue only the cards up to the strategy's first proof, each naming the strategy on a line of its
        text, Strategy: {{name}}, so the queue keeps its Cards and Rules in front of you as you cut and gives its file to
        the robot that works the card, and each with its steps, the direction of each
        step of practice work, named as the planning guide names it, such as stories-scenarios, and its [human review]
        step. Keep each later part as one card until its turn."""
        """Say in the steps when tests run, as its Tests part says: each card runs only the tests of what it changed. Once
        a bot has finished all its cards, ask the person, and on their yes run the heavy and end-to-end specs of the code
        it changed, and no others: plan that question as the last step of each bot's last card, never after each card."""
        """Create only the bots that can start now, each with its theme and what it owns, and give each only cards it works
        itself. Create none when the lead works it alone. A later part that another bot will do stays one card of your own,
        with no bot, whose step is to plan it and create its bots when its turn comes. A bot whose first card asks the
        person for something missing can start now."""
        """When bots work it, write the Strategy part of the session's robot-brief.md as the planning guide shows: the
        goal, the increment, a link to the strategy's file, what is being proven now, and each bot with what it owns and when it
        starts. Change it each time the work moves on."""
        """When a card meets one of the strategy's reasons to change, suggest the next strategy to the person."""
        tools(self.next_strategies)
        return "The queue set up for {{goal}} with {{name}}"
