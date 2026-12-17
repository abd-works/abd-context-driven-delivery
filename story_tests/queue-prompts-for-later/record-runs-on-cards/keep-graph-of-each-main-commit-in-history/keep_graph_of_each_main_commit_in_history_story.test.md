---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

## Story: Keep Graph Of Each Main Commit In History

### Behaviors

#### Scenario: The graph of each new main commit is kept in the history

*Given* the graph history of repository ++shop++ holds the graph of its main commit ++Add the cart++, written by another process  
*When* commit ++Add the checkout (card 0a1b2c3d4e5f)++ lands on main and the history is caught up  
*Then* the history's last commit holds the graph of ++Add the checkout++, naming it as its source and card ++0a1b2c3d4e5f++  
  *And* the history commit before it is the one the other process wrote for ++Add the cart++

#### Scenario: The cdd server starts the catch-up once main moved past the history

*Given* the graph history of repository ++shop++ holds the graph of its main commit ++Add the cart++  
*When* commit ++Add the checkout++ lands on main and the cdd server's health is read twice  
*Then* one catch-up of ++shop++'s graph history is started, in a process of its own

#### Scenario: What a card changed in the graph is read from the history

*Given* the graph history of repository ++shop++ holds ++Add the cart++, then ++Add the checkout (card 0a1b2c3d4e5f)++  
*When* the deltas naming card ++0a1b2c3d4e5f++ are read  
*Then* one delta is read, for ++Add the checkout++, and the nodes it added include the class ++Checkout++

#### Scenario: A card's runs are read with what its commits left in the graph

*Given* the graph history of repository ++shop++ holds ++Add the checkout (card 0a1b2c3d4e5f)++, and the session's queue archive keeps one run on card ++0a1b2c3d4e5f++  
*When* the trace of card ++0a1b2c3d4e5f++ is read  
*Then* the trace holds the card's one run, and its outcome counts the nodes ++Add the checkout++ touched
