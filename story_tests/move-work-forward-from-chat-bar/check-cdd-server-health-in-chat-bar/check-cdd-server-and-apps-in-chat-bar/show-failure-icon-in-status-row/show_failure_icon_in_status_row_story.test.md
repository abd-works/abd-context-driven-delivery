## Story: Show Failure Icon In Status Row

### Behaviors

#### Scenario: Show a failure nobody sent to be fixed as a red icon

*Given* the chat bar holds the failure "The Story UI did not open" with the context "Pressing the Story UI on the health panel"
  *But* nobody has sent the failure to the chat to be fixed  
*When* the chat bar shows its status row
*Then* the status row shows the failure icon in red beside the app icons

#### Scenario: Show a failure the chat is fixing as a yellow icon

*Given* the chat bar holds the failure "The Story UI did not open" with the context "Pressing the Story UI on the health panel"
  *And* the chat reports it is fixing the failure  
*When* the chat bar shows its status row  
*Then* the status row shows the failure icon in yellow
