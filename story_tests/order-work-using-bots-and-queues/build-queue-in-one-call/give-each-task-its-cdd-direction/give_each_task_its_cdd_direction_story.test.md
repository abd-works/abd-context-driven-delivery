## Story: Give Each Task Its CDD Direction

### Behaviors

#### Scenario: The agent queues a step with its CDD direction

*Given* the chat's prompt queue holds the card ++Add the pause button++
*When* the agent adds the step ++Write the scenarios++ with the direction: practice ++Stories++, fidelity ++scenarios++, format ++markdown++, action ++generate++
*Then* the step holds that direction as its own fields, not in its text  
  *And* the queue band shows the step's CDD marks for Stories scenarios in markdown

#### Scenario: The agent queues a card whose steps each have their direction

*When* the agent queues ++Add the pause button++ with the steps ++Write the scenarios++ (Stories scenarios, markdown, generate) and ++Write the code++ (Clean Engineering code, python, generate)
*Then* each step of the card holds its own direction, and the card holds the practices, fidelities, formats and actions of its steps

#### Scenario: A direction naming guidance CDD does not have is refused

*When* the agent adds a step with the direction fidelity ++wireframes++ of practice ++Stories++
*Then* the queue refuses the step, naming ++wireframes++ and the fidelities Stories has, and the card is left as it was

#### Scenario: A task list copied onto the card keeps each step's direction

*Given* the card ++Add the pause button++ has the steps ++Write the scenarios++ (Stories scenarios, markdown, generate) and ++Write the code++ (Clean Engineering code, python, generate)
*When* the agent's task list, which carries no directions, is copied onto the card with ++Write the scenarios++ done and ++Write the code++ being worked
*Then* each step keeps the direction it had, in its new state
