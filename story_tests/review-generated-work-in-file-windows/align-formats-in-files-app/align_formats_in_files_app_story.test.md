---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

# Sub-epic: Align Formats In Files App

Map: [story-map.md](../../../.context/story-map.md#e-align-formats-in-files-app). Acceptance tests: `cdd_guidance/align/format_alignment_heavy_spec.py` for what the session answers on a real project, in process and through the cdd server; `cdd_guidance/align/format_alignment_spec.py` for the rules one object decides; `harness/files_app/app/files/format-alignment.spec.ts` for what only the page shows; `align-formats-in-files-app.story.ui_e2e_spec.py` beside this file for the page on its real server.

### Domain terms

- guidance selection: the stages and practices a session has selected and the formats chosen for each fidelity they cover (`space/session/practices/guidance_selection.py` *GuidanceSelection*).
- chosen format: a format a person or an action chose for a fidelity in the session, such as the story map's markdown, drawio and whiteboard (`FidelitySessionOutput.chosen_formats`).
- document: one piece of a fidelity's work as the file each chosen format writes it to, such as `.context/story-map.md`, `.context/story-map.drawio` and `.context/story-map.whiteboard`, which the fidelity declares beside one another.
- graph reading: the nodes and edges the knowledge graph reads from one file, each node by its type and name, each edge by its kind and the two nodes it joins (`cdd_guidance/align/format_alignment.py` *GraphReading*). A format the graph does not read itself is first rendered into the fidelity's leading format.
- gap: one thing a diagnosis found, in plain words, with its kind, its file, and the file it is aligned from when a render closes it (*AlignmentGap*).
- diagnosis: every gap of a session, and the fidelities checked (*AlignmentDiagnosis*, `format-alignment.diagnose_alignment`).
- alignment: the renders that close the gaps a render can close, each file rendered, each failure met, and the diagnosis afterwards (*AlignmentResult*, `format-alignment.align_formats`).
- failure: a render the alignment could not make, answered as its kind, the file it was writing, and what the render said (*AlignmentFailure*).
- callout: what a link to a heading of another file opens in place under its line (`session.file` callouts).

## Story: Diagnose And Align Session Formats <!-- id:st-mxidr7 -->

Requested 2026-11-20, the person: "we need a diagnose and align button that goes on context viewer through graph and selected stages, fidelities, formats and determines gaps and then syncs, failures can be fixed; check graphs for alignment; check callouts match".

Decided in the code, since the request leaves it open (`cdd_guidance/align/format_alignment.py`): a missing file is rendered from the fidelity's leading format, its first chosen document format; a file that lacks what another holds is rendered from the one that holds more; two files that each hold something the other lacks are a person's decision, and while they conflict no file of that document is rendered.

##### Example: fill-cart

The session fill-cart works on Stories alone, with markdown, drawio and whiteboard chosen for its story map. Its story map `.context/story-map.md` holds the epic Fill Cart, the sub-epic Review Cart, and the stories Change Cart Line Quantity and Remove Cart Line.

#### Scenario: Report a chosen format whose file is missing <!-- id:sc-v5vrt0 -->

*Given* the session ++fill-cart++ has written its story map as markdown alone <!-- id:st-l64asj -->
*When* the Person diagnoses the session's formats <!-- id:st-wk0fav -->
*Then* the diagnosis reports `.context/story-map.drawio` as a missing file, aligned from `.context/story-map.md` <!-- id:st-gtkwdy -->
*And* the diagnosis reports `.context/story-map.whiteboard` as a missing file, aligned from `.context/story-map.md` <!-- id:st-6pfdxt -->

#### Scenario: Render the missing formats <!-- id:sc-umi4j8 -->

*Given* the session ++fill-cart++ has written its story map as markdown alone <!-- id:st-jcmj5b -->
*When* the Person aligns the session's formats <!-- id:st-m50nnn -->
*Then* the alignment renders `.context/story-map.drawio` and `.context/story-map.whiteboard` from `.context/story-map.md` <!-- id:st-h03mfh -->
*And* the alignment says the whiteboard still goes on its board in Claude <!-- id:st-h2ed0i -->
*And* the diagnosis afterwards holds no gap <!-- id:st-7kdj8f -->

#### Scenario: Name the nodes and edges one format lacks <!-- id:sc-7907jl -->

*Given* the session ++fill-cart++ has its story map written in every chosen format <!-- id:st-uaq5wg -->
*And* the card of the story Remove Cart Line was dropped from `.context/story-map.drawio` <!-- id:st-vowqbz -->
*When* the Person diagnoses the session's formats <!-- id:st-6xkebd -->
*Then* the diagnosis reports that `.context/story-map.drawio` lacks Story 'Remove Cart Line' and the edge SubEpic 'Review Cart' decomposedInto Story 'Remove Cart Line', which `.context/story-map.md` holds <!-- id:st-samw5h -->
*And* the gap names `.context/story-map.md` as the file it is aligned from <!-- id:st-mg8r9z -->

#### Scenario: Align the format that lacks from the format that holds more <!-- id:sc-b1mmwb -->

*Given* the session ++fill-cart++ has its story map written in every chosen format <!-- id:st-otpelt -->
*And* the card of the story Remove Cart Line was dropped from `.context/story-map.drawio` <!-- id:st-cx7n3k -->
*And* a person moved the card of the story Change Cart Line Quantity in the drawing <!-- id:st-pu1jfo -->
*When* the Person aligns the session's formats <!-- id:st-yg7etr -->
*Then* `.context/story-map.drawio` draws Remove Cart Line again <!-- id:st-do4uxy -->
*And* the card of Change Cart Line Quantity stays where the person put it <!-- id:st-0lbh94 -->
*And* the diagnosis afterwards holds no gap <!-- id:st-5iap60 -->

#### Scenario: Leave formats that conflict to the person <!-- id:sc-sxu2qw -->

*Given* the session ++fill-cart++ has its story map written in every chosen format <!-- id:st-8k9z4w -->
*And* the story Remove Cart Line was dropped from `.context/story-map.drawio` alone <!-- id:st-12pui1 -->
*And* the story Change Cart Line Quantity was dropped from `.context/story-map.md` alone <!-- id:st-aupy2c -->
*When* the Person diagnoses the session's formats <!-- id:st-5wnp0a -->
*Then* the diagnosis reports the two files as a conflict, naming what each holds alone, with no file to align from <!-- id:st-6aurit -->
*And* the diagnosis leaves `.context/story-map.md`, which lacks what the whiteboard holds, to the person too <!-- id:st-zbosel -->
*When* the Person aligns the session's formats <!-- id:st-x5y1xj -->
*Then* every file of the story map is left as it is <!-- id:st-ru1m47 -->

#### Scenario: Diagnose and align from the Files app <!-- id:sc-p6q7hs -->

*Given* the session ++fill-cart++ has written its story map as markdown alone, and the Person has the Files app open on it <!-- id:st-7ydqq3 -->
*When* the Person presses Diagnose <!-- id:st-1xleji -->
*Then* the Files app lists the two missing files as gaps, each marked as one Align closes <!-- id:st-s6j4hn -->
*When* the Person presses Align <!-- id:st-mx3wjc -->
*Then* the Files app lists `.context/story-map.drawio` and `.context/story-map.whiteboard` as rendered from `.context/story-map.md` <!-- id:st-rbfw3t -->
*And* the Files app says no gap is left <!-- id:st-y7o101 -->

#### Scenario: Send a gap a render does not close to be fixed <!-- id:sc-ideeuj -->

*Given* the Files app shows a gap that waits for a person, or a failure the alignment met <!-- id:st-r3obd3 -->
*When* the Person presses Fix on it <!-- id:st-c4uvcz -->
*Then* the failure band shows it in the session's own words with the file it is in, where its Fix sends it to the chat as [Send Failure To Be Fixed](../../review-generated-work-in-file-viewer/review-files-in-files-app/send_failure_to_be_fixed_story.test.md#story-send-failure-to-be-fixed) describes <!-- id:st-695i55 -->

## Story: Render Formats Into Their Files <!-- id:st-ch9kmg -->

#### Scenario: Answer a render that fails as a failure <!-- id:sc-6a91e4 -->

*Given* the session ++fill-cart++ has its story map written in every chosen format <!-- id:st-39dy95 -->
*And* `.context/story-map.md` was emptied and `.context/story-map.whiteboard` was deleted <!-- id:st-vq0rax -->
*When* the Person aligns the session's formats <!-- id:st-w9uqvo -->
*Then* the alignment answers a failure of kind render_failed for `.context/story-map.whiteboard`, saying that `.context/story-map.md` is empty <!-- id:st-laerf9 -->

#### Scenario: Render a chosen code format that has no file <!-- id:sc-lltyci -->

Answered 2026-11-20, the person: "all renders should result in the final output -> file".

*Given* a session working on DDD alone has markdown and python chosen for its domain model <!-- id:st-ms72nq -->
*And* `.context/domain-model.md` holds the bounded context Ordering with the aggregates Cart and Order, and no Python file is there <!-- id:st-ca26oe -->
*When* the Person diagnoses the session's formats <!-- id:st-nmkbdv -->
*Then* the diagnosis reports the Python as a missing file, aligned from `.context/domain-model.md` <!-- id:st-gtvxp7 -->
*When* the Person aligns the session's formats <!-- id:st-ge6wjt -->
*Then* the alignment saves `ordering/cart/cart.py` and `ordering/order/order.py`, each holding its aggregate's classes <!-- id:st-yvjnjl -->
*And* the diagnosis afterwards holds no Python gap <!-- id:st-0fnx5f -->

#### Scenario: Reshape a code file that already has code <!-- id:sc-94johl -->

Answered 2026-11-21, the person: "render should match files to the new shape, but existing code, comments, whatever exists only in one shape must be preserved".

*Given* a session whose class model holds the class Cart with the operation total, rendered to Python, and a person wrote total's body in `src/ordering/ordering.py` <!-- id:st-0395tt -->
*And* the operation check_out is added to Cart in `src/ordering/.context/ordering-model.md` <!-- id:st-l6b31k -->
*When* the class model is rendered to Python again <!-- id:st-1ecpk1 -->
*Then* `src/ordering/ordering.py` holds total with the body the person wrote <!-- id:st-gzuzb6 -->
*And* it holds check_out, empty <!-- id:st-sba4sz -->
*And* the render lists nothing to migrate <!-- id:st-d68ard -->

#### Scenario: Keep a member the model no longer holds, for migration <!-- id:sc-2gmykn -->

*Given* a session whose class Cart has total with a body in `src/ordering/ordering.py` <!-- id:st-c6n6ld -->
*And* total is renamed to subtotal in the class model <!-- id:st-kjivzi -->
*When* the class model is rendered to Python again <!-- id:st-dio64l -->
*Then* `src/ordering/ordering.py` still holds total and its body, in the class Cart, under a line saying it is no longer in the model <!-- id:st-zckkt7 -->
*And* it holds subtotal, empty <!-- id:st-81jzi5 -->
*And* the render lists Cart.total to migrate, with Cart.subtotal as what may have replaced it <!-- id:st-wzpspw -->

#### Scenario: Fail a render that would lose a line <!-- id:sc-w9vwil -->

*Given* a format that writes onto the existing text itself, and answers a text without a line the file holds <!-- id:st-lh2s8u -->
*When* the render is saved <!-- id:st-5yb3ip -->
*Then* the render fails, naming the line it would lose <!-- id:st-fct0v2 -->
*And* the file is left as it was <!-- id:st-6sup87 -->

## Story: Diagnose Drawings And Callouts <!-- id:st-8q7jwh -->

#### Scenario: Report a drawing that cannot be read <!-- id:sc-dudvvl -->

*Given* the session ++fill-cart++ has its story map written in every chosen format <!-- id:st-u5nedy -->
*And* `.context/story-map.drawio` no longer holds a whole drawing <!-- id:st-mm42rc -->
*When* the Person diagnoses the session's formats <!-- id:st-gpswem -->
*Then* the diagnosis reports `.context/story-map.drawio` as an unreadable format, with no file to align from <!-- id:st-9ai9g6 -->

#### Scenario: Report a callout that opens nothing <!-- id:sc-g78396 -->

*Given* the session ++fill-cart++ has its story map written in every chosen format <!-- id:st-fjl44w -->
*And* `.context/story-map.md` links the heading `#cart-that-is-not-there` of `.context/domain-model.md`, which holds no such heading <!-- id:st-l4hsm1 -->
*When* the Person diagnoses the session's formats <!-- id:st-astism -->
*Then* the diagnosis reports the callout in `.context/story-map.md` whose target is missing <!-- id:st-8ofjob -->

#### Scenario: Report callouts and edges that do not match <!-- id:sc-sf079g -->

*Given* the session ++fill-cart++ has a story test `story_tests/fill-cart/review-cart/remove_cart_line_story.test.md` holding a scenario of the story Remove Cart Line, with no `Map:` line and no link from the story <!-- id:st-v0bqz4 -->
*And* `.context/story-map.md` links the heading `#cart` of `.context/domain-model.md`, which no practice of the session reads <!-- id:st-90f38j -->
*When* the Person diagnoses the session's formats <!-- id:st-4f3foz -->
*Then* the diagnosis reports the edge from the story to each scenario as an edge no callout shows <!-- id:st-mr1saa -->
*And* the diagnosis reports the link to `#cart` as a callout no edge matches <!-- id:st-ddk1hk -->
*And* a story test whose `# Map:` line names its story's heading reports no gap, because the edge from the story to its scenarios matches the callout <!-- id:st-mq0jru -->
