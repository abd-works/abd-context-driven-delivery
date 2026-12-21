## Story: Remove Step From Scenario

### Behaviors

#### Scenario: Delete a scenario's last step

*Given* the Story Designer has Search Books open in the Story UI, its scenario A shopper finds a book by its title ending at the step the results show Dune  
*When* the Story Designer deletes the step the results show Dune, sure of it  
*Then* the scenarios file ends the scenario at the step the shopper searches for Dune, written without the line break a step another step follows ends in  
  *And* the scenarios file keeps every other line as it was
