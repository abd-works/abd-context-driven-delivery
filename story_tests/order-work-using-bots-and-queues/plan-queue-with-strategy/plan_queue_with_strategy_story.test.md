## Story: List Strategies

### Examples

#### [strategy](../../../cdd_guidance/practices/kanban/.context/kanban-model.md#strategy)

| example | fits | bots | changes to | rationale |
| --- | --- | --- | --- | --- |
| new user story | a few small, clear stories on an epic that already exists | none; the lead works the stories itself | new thin slice; brownfield current state | A strategy the lead works alone |
| new thin slice | a slice through several layers | one for the discovery | spike; brownfield current state | A strategy bots work |
| bug fix | something that worked, or should have, and does not | none; the lead fixes it | spike; brownfield current state; new user story | A strategy whose work can turn out to be something else |
| half written | never | | | A file that leaves out who does the work |
| regulatory or compliance heavy | breaking a law is the biggest risk | one for each regulation | | A strategy that names no other to change to |

### Behaviors

#### Scenario: The lead lists the strategies to choose from

*Given* CDD keeps the [strategies](../../../cdd_guidance/practices/kanban/.context/kanban-model.md#strategies) ++[new user story](#queue-prompts-for-later/plan-queue-with-strategy/list-strategies/new-user-story)++ and ++[new thin slice](#queue-prompts-for-later/plan-queue-with-strategy/list-strategies/new-thin-slice)++
*When* the lead lists the strategies
*Then* the list names ++[new user story](#queue-prompts-for-later/plan-queue-with-strategy/list-strategies/new-user-story)++ and says when it fits
  *And* it says the lead does the work of ++[new user story](#queue-prompts-for-later/plan-queue-with-strategy/list-strategies/new-user-story)++ with no bots
  *And* it says one bot does the discovery of ++[new thin slice](#queue-prompts-for-later/plan-queue-with-strategy/list-strategies/new-thin-slice)++

## Story: Read Strategy

### Behaviors

#### Scenario: The lead reads the strategy that fits

*Given* CDD keeps the [strategy](../../../cdd_guidance/practices/kanban/.context/kanban-model.md#strategy) ++[bug fix](#queue-prompts-for-later/plan-queue-with-strategy/list-strategies/bug-fix)++
*When* the lead reads ++[bug fix](#queue-prompts-for-later/plan-queue-with-strategy/list-strategies/bug-fix)++
*Then* the lead gets the whole strategy
  *And* the whole path of the file ++[bug fix](#queue-prompts-for-later/plan-queue-with-strategy/list-strategies/bug-fix)++ is kept in, to link in the bots' instructions

#### Scenario: A strategy CDD does not keep is refused

*Given* CDD keeps the [strategy](../../../cdd_guidance/practices/kanban/.context/kanban-model.md#strategy) ++[new user story](#queue-prompts-for-later/plan-queue-with-strategy/list-strategies/new-user-story)++, and none called ++waterfall++
*When* the lead reads ++waterfall++
*Then* it is refused, naming the strategies there are

#### Scenario: A strategy that leaves out who does the work is refused

*Given* the file of the [strategy](../../../cdd_guidance/practices/kanban/.context/kanban-model.md#strategy) ++[half written](#queue-prompts-for-later/plan-queue-with-strategy/list-strategies/half-written)++ says when it fits and its cards, but has no increment, context, bots, practices, checks, rules or change of strategy
*When* the lead reads ++[half written](#queue-prompts-for-later/plan-queue-with-strategy/list-strategies/half-written)++
*Then* it is refused, naming each part that is missing

## Story: Suggest Strategy For Goal

### Behaviors

#### Scenario: The lead suggests one strategy before queuing a goal

*Given* CDD keeps the [strategy](../../../cdd_guidance/practices/kanban/.context/kanban-model.md#strategy) ++[new thin slice](#queue-prompts-for-later/plan-queue-with-strategy/list-strategies/new-thin-slice)++
  *And* the person sends the goal ++Let a customer pay by invoice++
*When* the lead asks how to suggest a strategy for it
*Then* the lead is told to pick one strategy for ++Let a customer pay by invoice++ and say why it fits
  *And* to say exactly who does the work: the lead itself, or each bot by name with what it owns
  *And* to say what context is missing and how to get it
  *And* to wait for the person's yes when the goal takes several cards

## Story: Apply Agreed Strategy

### Behaviors

#### Scenario: The lead sets up the queue with the strategy the person agreed to

*Given* the person agreed to the [strategy](../../../cdd_guidance/practices/kanban/.context/kanban-model.md#strategy) ++[new thin slice](#queue-prompts-for-later/plan-queue-with-strategy/list-strategies/new-thin-slice)++ for the goal ++Let a customer pay by invoice++, delivered by the increment ++Pay By Invoice++
*When* the lead asks how to apply it
*Then* the lead is told to get the strategy's context in before any card that needs it
  *And* to put ++Pay By Invoice++ and its stories on the story map before any card builds one
  *And* to queue only the cards up to the strategy's first proof
  *And* to create only the bots that start now
  *And* to link the strategy's file in the session's bot instructions  
*Then* the lead is told each card runs only the tests of what it changed, and to ask the person before the heavy and end-to-end specs of what a bot changed, once it has finished all its cards

## Story: List Next Strategies

### Behaviors

#### Scenario: The lead finds what to change to when the work no longer fits

*Given* the work of the [strategy](../../../cdd_guidance/practices/kanban/.context/kanban-model.md#strategy) ++[bug fix](#queue-prompts-for-later/plan-queue-with-strategy/list-strategies/bug-fix)++ turns out to be new behaviour
*When* the lead lists the next strategies of ++[bug fix](#queue-prompts-for-later/plan-queue-with-strategy/list-strategies/bug-fix)++
*Then* the lead sees when to change from it
  *And* ++[new user story](#queue-prompts-for-later/plan-queue-with-strategy/list-strategies/new-user-story)++ with when it fits and who does its work

#### Scenario: A strategy that links no other says only when to change

*Given* the [strategy](../../../cdd_guidance/practices/kanban/.context/kanban-model.md#strategy) ++[regulatory or compliance heavy](#queue-prompts-for-later/plan-queue-with-strategy/list-strategies/regulatory-or-compliance-heavy)++ names no strategy to change to
*When* the lead lists its next strategies
*Then* the lead sees only when to change from it
