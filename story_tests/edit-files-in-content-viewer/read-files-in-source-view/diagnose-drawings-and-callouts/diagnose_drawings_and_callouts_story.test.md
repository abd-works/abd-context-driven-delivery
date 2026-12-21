---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

## Story: Diagnose Drawings And Callouts

#### Scenario: Report a drawing that cannot be read

*Given* the session ++fill-cart++ has its story map written in every chosen format
*And* `.context/story-map.drawio` no longer holds a whole drawing
*When* the Person diagnoses the session's formats
*Then* the diagnosis reports `.context/story-map.drawio` as an unreadable format, with no file to align from

#### Scenario: Report a callout that opens nothing

*Given* the session ++fill-cart++ has its story map written in every chosen format
*And* `.context/story-map.md` links the heading `#cart-that-is-not-there` of `.context/domain-model.md`, which holds no such heading
*When* the Person diagnoses the session's formats
*Then* the diagnosis reports the callout in `.context/story-map.md` whose target is missing

#### Scenario: Report callouts and edges that do not match

*Given* the session ++fill-cart++ has a story test `story_tests/fill-cart/review-cart/remove_cart_line_story.test.md` holding a scenario of the story Remove Cart Line, with no `Map:` line and no link from the story
*And* `.context/story-map.md` links the heading `#cart` of `.context/domain-model.md`, which no practice of the session reads
*When* the Person diagnoses the session's formats
*Then* the diagnosis reports the edge from the story to each scenario as an edge no callout shows
*And* the diagnosis reports the link to `#cart` as a callout no edge matches
*And* a story test whose `# Map:` line names its story's heading reports no gap, because the edge from the story to its scenarios matches the callout
