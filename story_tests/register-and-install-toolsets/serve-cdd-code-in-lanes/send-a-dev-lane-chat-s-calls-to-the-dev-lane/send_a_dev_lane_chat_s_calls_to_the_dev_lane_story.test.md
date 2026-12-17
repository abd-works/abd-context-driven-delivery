---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

## Story: Send A Dev-Lane Chat's Calls To The Dev Lane

### Behaviors

#### Scenario: Answer a ticket worktree's call on the served feature

*Given* the dev lane serves checkout-flow's worktree seed_ticket_worktree  
*When* a chat in checkout-flow's worktree calls LEDGER_FOLDER_TOOL on the stable lane  
*Then* the dev lane's server answers it with checkout-flow's worktree  
  *And* the stable lane handed exactly that call to the dev lane

#### Scenario: Answer a main chat's call on the stable lane

*Given* the dev lane serves checkout-flow's worktree seed_ticket_worktree  
*When* a chat in the main checkout seed_main_checkout calls LEDGER_FOLDER_TOOL  
*Then* the stable lane's server answers it with the main checkout  
  *And* nothing was handed to the dev lane

#### Scenario: Run dev-lane chats on main until a feature is served

*Given* checkout-flow's worktree seed_ticket_worktree  
  *But* the dev lane serves no feature yet  
*When* a chat in checkout-flow's worktree calls LEDGER_FOLDER_TOOL  
*Then* the stable lane's server answers it, on main  
  *And* nothing was handed to the dev lane

#### Scenario: Show the chat the failure the dev lane met

*Given* the dev lane serves checkout-flow's worktree seed_ticket_worktree  
*When* a chat in checkout-flow's worktree calls LOCKED_LEDGER_TOOL, whose ledger is locked  
*Then* the chat sees LEDGER_IS_LOCKED from the dev lane

#### Scenario: List the served feature's tools to a dev-lane chat

*Given* the dev lane serves checkout-flow's worktree seed_ticket_worktree on a feature that adds FEATURE_TOOL  
*When* a chat in checkout-flow's worktree asks the stable lane for its tools

```realization
McpHost.tools_listed_for(worktree) -> ServerLane.tools -> dev McpHost.answer(cdd.list_tools)
```

*Then* the list holds FEATURE_TOOL, which only the dev lane serves  
  *But* a chat in the main checkout seed_main_checkout is listed no FEATURE_TOOL

#### Scenario: Run dev-lane chats on main once the served feature's worktree is gone

*Given* the dev lane serves checkout-flow's worktree seed_ticket_worktree  
  *But* checkout-flow's worktree has been removed  
*When* a chat in another ticket's worktree calls LEDGER_FOLDER_TOOL  
*Then* the stable lane's server answers it, on main  
  *And* nothing was handed to the dev lane  
  *And* the dev lane serves no feature

#### Scenario Outline: Tell what a slow call handed to the dev lane waits on

*Given* the dev lane serves checkout-flow's worktree, and a chat in that worktree calls a tool the stable lane hands to the dev lane  
  *And* the dev lane {call on the dev lane}  
*When* the call passes its limit while the stable lane waits for the dev lane's answer  
*Then* the stable lane names {cause} as the call's cause

##### Examples

| example | call on the dev lane | cause |
| --- | --- | --- |
| dev lane works on the call | has the call and works on it | the work of that tool on the dev lane, never its own wait for the dev lane's answer |
| dev lane not reached | has not received the call yet | the place in its own code it waits in, never the work of that tool on the dev lane |
