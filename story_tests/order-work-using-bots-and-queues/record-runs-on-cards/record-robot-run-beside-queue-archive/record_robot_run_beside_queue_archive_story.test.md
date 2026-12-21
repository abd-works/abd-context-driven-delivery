---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

## Story: Record Robot Run Beside Queue Archive

### Behaviors

#### Scenario: A robot's turn ends with its card done

*Given* Bolt was handed card ++Add the pause button++ in session ++graph-fixes++, and its transcript holds its run: it edited ++pause.py++, marked the card done and handed back its report  
*When* Bolt's sub-agent ends its turn and the queue mod records its run  
*Then* the session's queue archive holds one run of kind robot for Bolt on ++Add the pause button++, stopped done  
  *And* its digest counts its tool calls, names ++pause.py++ among the files written and keeps its report, and the run points at its transcript

#### Scenario: A robot's turn ends with its card not done

*Given* Bolt was handed card ++Add the pause button++ and its run ended with the card still to do  
*When* Bolt's sub-agent ends its turn and the queue mod records its run  
*Then* the run is kept stopped with the card not done, so a reader finds it among the runs that stopped short
