## Story: Show Failure Icon In Status Row

### Behaviors

#### Scenario: Show a failure nobody sent to be fixed as a red icon

*Given* the chat bar holds the failure "The Story UI did not open" with the context "Pressing the Story UI on the health panel"
  *But* nobody has sent the failure to the chat to be fixed  
*When* the chat bar shows its status row
*Then* the failure icon shows in red in the top right corner of the screen, with no words beside it
*And* the dot before the Story UI in the pane bar shows red too  
  *But* no ++failure dashboard++ shows until the Person opens it
*When* the Person points at the ++failure icon++
*Then* the failure icon's tooltip says "The Story UI did not open"

#### Scenario: Show a failure the chat is fixing as a yellow icon

*Given* the chat bar holds the failure "The Story UI did not open" with the context "Pressing the Story UI on the health panel"
  *And* the chat reports it is fixing the failure  
*When* the chat bar shows its status row  
*Then* the failure icon shows in yellow in the top right corner of the screen, with no words beside it
*And* the dot before the Story UI in the pane bar shows yellow too  
*When* the Person points at the ++failure icon++
*Then* the failure icon's tooltip says "The Story UI did not open"

#### Scenario: Pulse the failure icon and change its colour when a new failure happens

*Given* the failure icon shows in yellow in the top right corner of the screen while the chat fixes "The Story UI did not open"  
*When* the Person opens the File Explorer and it fails with the failure "The File Explorer did not load"  
*Then* the failure icon pulses  
*And* it changes from yellow to red, still with no words beside it  
*And* the dot before the File Explorer in the pane bar shows red  
*When* the Person opens the ++failure dashboard++ from the ++failure icon++  
*Then* the failure icon stops pulsing  
  *And* the ++failure dashboard++ lists "The File Explorer did not load" on top with the red ▲ raised icon, above "The Story UI did not open" with the yellow ⋯ fixing icon

#### Scenario: The failure icon goes once the chat bar holds no failure

*Given* the chat bar holds one ++failure++, "The Story UI did not open", nobody has sent to the chat to be fixed  
  *And* the ++failure icon++ shows in red in the top right corner of the screen  
*When* the Person dismisses the ++failure++  
*Then* no ++failure icon++ shows in the status row
