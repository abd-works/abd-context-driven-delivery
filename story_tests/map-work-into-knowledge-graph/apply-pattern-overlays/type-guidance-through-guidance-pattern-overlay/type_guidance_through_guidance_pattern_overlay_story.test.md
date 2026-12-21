---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

## Story: Type Guidance Through Guidance Pattern Overlay

### Behaviors

#### Scenario: Type a guidance and its document

*Given* a practice package holds its guidance class and the guidance's document beside it, with Overview and Shared rules sections and a named rule under Shared rules  
*When* the graph reads the package with the cdd_guidance_pattern overlay on  
*Then* the class is a guidance class, refining the domain class the CDD tool overlay typed  
  *And* the guidance class owns its document, the document owns each section by its heading, and the Shared rules section owns the named rule

#### Scenario: Report a guidance document without its sections

*Given* a practice package holds its guidance class and a document with no Overview and no Shared rules section  
*When* the graph checks the package with the cdd_guidance_pattern overlay on  
*Then* document-has-overview-and-shared-rules reports the document, naming both missing sections
