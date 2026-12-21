---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

## Story: Expand And Collapse Story Cards

### Behaviors

#### Scenario: An opened story shows the scenarios written in its folder

*Given* the story map names the story Cancel Order, whose scenarios file sits in its own folder under story_tests and is not read yet  
*When* the Story Designer opens the card of Cancel Order  
*Then* the card shows the scenarios of Cancel Order and their steps, read from that file when the card opens  
  *And* the story map named that file without reading it, from the folder of the story alone, and read no other scenarios file
