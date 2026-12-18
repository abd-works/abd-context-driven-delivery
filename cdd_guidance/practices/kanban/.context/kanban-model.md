# cdd_guidance/practices/kanban

The classes behind the prompt queue's strategies. The words each one answers come from its strategy's markdown file, so a new strategy is a new file and no new code.

## QueuePlanning

What the prompt queue's lead calls to plan a goal: suggest the strategy that fits it, then apply the one the person agreed to. Toolset `queue-planning.*`.

------
----
+ guide(): str
	// the planning guide, planning.md
+ strategies(): str
	// each strategy's name, when it fits, its increment and who does the work
	-> Strategies.every
	-> Strategy.brief
+ strategy(name: str, chat: str = ""): str
	// the whole strategy, after the whole path of its file, which the bots' instructions link
	-> Strategies.load
+ next_strategies(name: str): str
	// what to change to when the work no longer fits: the strategy's own words, then each strategy it links
	-> Strategies.load
	-> Strategy.next_names
+ suggest_strategy(goal: str): str
	// instructions: pick one strategy, tell the person exactly who does the work, wait for their yes on several cards
+ apply_strategy(name: str, goal: str, increment: str): str
	// instructions: put the increment and its stories on the story map, queue the cards up to the first proof, create the bots that start now, link the strategy in robot-brief.md
---<<reads>>--> Strategies

## Strategies

The strategies CDD keeps, one markdown file each in one folder.

+ Strategies(folder: Path)
------
+ names: list[str]
	// in alphabetical order
----
+ load(name: str): Strategy
	// a name no file has is refused, naming those there are (StrategyNotKept)
+ every(): list[Strategy]
---<<holds>>--> Strategy

## Strategy

A way of working that fits one kind of goal.

+ Strategy(file: Path, text: str)
	// refused when the text leaves a part out, naming each (StrategyPartsMissing)
------
+ file: Path
+ text: str
+ name: str
	// its file's name, such as bug-fix
+ when_it_fits: str
+ increment: str
	// which increment of the story map its stories are delivered in
+ bot_setups: list[BotSetup]
	// in the order the work goes
+ next_names: list[str]
	// the strategies its Change strategy when part links, in order, each once
+ brief: str
	// its name, when it fits, its increment, and who does each part of the work
+ before_second_card: str
+ cards_and_rules: str
+ changed_at: datetime
----
+ part(heading: str): str
	// what it says under one of its headings
---<<holds>>--> BotSetup

## BotSetup

Who does one part of a strategy's work.

+ BotSetup(when: str, bots: str)
	// when: the part of the work, such as First story; empty when one setup does it all. bots: who does it, in the strategy's words
------

## StrategyNotKept : LookupError

A strategy asked for by a name no strategy file has.

+ StrategyNotKept(name: str, names: list[str])
------
+ name: str
+ names: list[str]

## StrategyPartsMissing : ValueError

A strategy file that leaves out a part the lead needs.

+ StrategyPartsMissing(file: Path, parts: list[str])
------
+ file: Path
+ parts: list[str]

## StrategyReadings

When one chat last read each strategy, or was given its Cards and Rules by the prompt queue, kept in the chat's folder, so the queue can tell whether the lead holds the strategy of a card in hand as it cuts the card: read or given since the strategy's file last changed and since the chat started. A chat started again forgets them all.

+ StrategyReadings(folder: Path)
------
----
+ {static} of_chat(chat: str): StrategyReadings
+ read(name: str): None
+ is_in_hand(strategy: Strategy): bool
+ forget(): None

## ChatIdNotAnId

A chat id that is a path, or empty, which would read or write outside the chats folder.
