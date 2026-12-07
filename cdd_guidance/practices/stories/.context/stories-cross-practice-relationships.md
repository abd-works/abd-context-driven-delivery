# Stories relationships that cross a practice

Stories records its links to Clean Engineering once both practices are read onto the graph: Stories reads after Clean Engineering, and its reading part (*StoriesReading*, `practices/stories/model/graph_reading.py`) links its steps and examples (*StoryLinks*, holding the reading's *StoryTree*) at the end of its read when the graph holds both practices. Every reader of Stories' nodes, in Stories or another practice (UX's explorer tree and story links), reads the story map's shape through *StoryTree* (`practice.reading.story_tree`): an epic's sub-epics and stories, a story's scenarios, a scenario's steps, and the epic above a node, from the graph's edges and saved facts, so a graph opened from its save reads as a fresh build does. Links to UX screens come from the schema fields the graph records when both nodes are on it (`harness/graph/schema_edges.py`). `owns` and `scopes` stay inside Stories.

| Kind | From | To | When |
|------|------|-----|------|
| invokes | Step | Operation | The step's callees, or a `.name(` call in the step's line and the lines after it, name the operation |
| invokes, invokedBy | Operation | Step | Recorded on Clean Engineering with each step that invokes the operation |
| uses | Epic | Module | The module is the folder of an operation a step in the epic invokes |
| usedBy | Module | Epic | Recorded on Clean Engineering with uses |
| observes | Step | Example | The step names the example straight after a domain term it links to a model heading (never by its words alone), an example its own story file's scenarios hold. A Then also observes the examples the Givens of its scenario and of its story's Background name; an edge to an example its own lines do not name keeps the names of those Givens (`through_givens`) |
| demonstrates | Example | OoadClass | The `.ts` file that declares a function named after the example names the class |
| demonstrates, demonstratedThrough | OoadClass | Example | Recorded on Clean Engineering with demonstrates |
| demonstrates | Example | domain model or class model class | A step links a domain term and names the example straight after the link, or the example's markdown table links the class from its group heading or a column header (the example's `heading_links` fact); the class's `demonstratedThrough` edge to a row its table links keeps those headings (`headings`) |
| retrievedUsing | Example | Property | That same file reads `.property`; recorded on both practices |
| shownOn | Story, Scenario, Step | Screen | The screen's `story_keys`, `scenario_keys` (`Story › Scenario`), or `step_keys` (`Story › Scenario › Step`) hold the node's key |
| shows | Screen | Story | Recorded on UX with shownOn |
| runBy | Step | StoryDemoControl | The Story Demo control's `story_steps` labels hold the step's text; recorded on UX with storySteps |

A story model loaded on the graph (`StoryMap.record`, described in `practices/stories/model/.context/story-model.md`) carries the steps and examples these links start from.
