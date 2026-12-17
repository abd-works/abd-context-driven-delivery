---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

## Story: Send A Dev-Lane Chat's Calls To The Dev Lane

### Behaviors

#### Scenario: Tell a slow call handed to the dev lane as the dev lane's work

*Given* the dev lane serves checkout-flow's worktree, and a chat in that worktree calls a tool the stable lane hands to the dev lane  
*When* the call passes its limit while the stable lane waits for the dev lane's answer  
*Then* the stable lane tells the call's cause as the work of that tool on the dev lane, whose own log names what it waited for there, never as the stable lane's wait for the answer
