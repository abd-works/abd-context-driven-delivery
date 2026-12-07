---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

# Sub-epic: Take UX Artifacts To Other Formats And Back <!-- id:ep-4dmed8 -->

Story map: [Take UX Artifacts To Other Formats And Back](../../../../.context/story-map.md#e-take-ux-artifacts-to-other-formats-and-back). Session release-1-2-fixes.

**Evidence modes.** *Observed* scenarios hold for the UX format adapters today (`cdd_guidance/practices/ux/model`) and each names the spec that runs it. Every scenario here is Observed since the person's second answers of 2026-11-20 settled the two that were Intended: what a mockup's drawing and board hold, and that a view renders between typescript and javascript. They were written after round 3 of exploratory testing (defects r3-gizmo-01, 02, 04, 05) showed that no scenario covered a UX map's trip between the formats its fidelity offers.

These scenarios were headed under Take Artifact To Another Format And Back, whose other scenarios are in `../take-practice-artifacts-to-other-formats-and-back/take_artifact_to_another_format_and_back_story.test.md`; on 2026-11-24 they became the stories below, each named for the UX artifact it takes to another format and back, under the sub-epic Take UX Artifacts To Other Formats And Back.

### Domain terms

- ++UX map++ — the screens, their regions and controls, and the transitions between screens, which every UX format writes.
- ++UX context++ — `ux-context.md`: the UX map's scope, invariants and notes, which hold no screen.
- ++callout++ — the note the drawing shows under a screen: the stories the screen shows and the domain terms it names.
- ++view++ — a front-end screen in production code, `*View.tsx` or `*View.jsx`, written at the front-end code fidelity.
- ++board++ — a mockup drawn in Claude Whiteboard: a section for each screen and each region, and a card for each control.
- ++served link++ — a story, scenario or step a screen or a control serves, written as a markdown link to the file and heading it is written at.

> In steps: the bookshop's files are the examples below.

## Examples

### UX files of the bookshop project

| file | holds |
| --- | --- |
| ++bookshop/.context/information-architecture.drawio++ | the drawing of the ++UX map++: Book List, Book Details, Cart, Checkout, their regions, and the transitions between them |
| ++bookshop/.context/ux-context.md++ | the ++UX context++: `Scope: Browse Books, Fill Cart`, one invariant, one note |
| ++bookshop/buy-a-book.html++ | the mockup: on Book Details the region Add To Cart with Quantity (number) and the buttons Add to cart and Back to list; on Checkout the region Payment with Street (text), Country (dropdown), Save this card (checkbox) and the button Pay |
| ++bookshop/src/CheckoutView.tsx++ | the Checkout ++view++, written in TypeScript: the component CheckoutView, which takes the props cart, onPaid and note, and hands its events the handlers handleCity and handlePay |

### what the mockup's Book Details serves

| served by | kind | ++served link++ |
| --- | --- | --- |
| the screen Book Details | story | `[Add Book To Cart](story_tests/shop/fill-cart/fill_cart_story.test.md#story-add-book-to-cart)` |
| the screen Book Details | story | `View Book`, a name with no link |
| the screen Book Details | scenario | `[Add Book To Cart › Add one book](story_tests/shop/fill-cart/fill_cart_story.test.md#scenario-add-one-book)` |
| the control Quantity in Add To Cart | step | `[Add Book To Cart › Add one book › the Customer adds 2 copies](story_tests/shop/fill-cart/fill_cart_story.test.md#scenario-add-one-book/step-1)` |
| the control Add to cart in Add To Cart | scenario | the scenario link above, and `Add Book To Cart › Add a second book`, a name with no link |
| the control Back to list in Add To Cart | | nothing |

## Story: Take UX Map To Another Format And Back <!-- id:st-mem811 -->

### Evidence

| Source | Note |
|--------|------|
| `cdd_guidance/practices/ux/ux.md`, Guidance | the channels are "peers at the same fidelity"; ia holds "Screens, layouts, named regions, transitions, nav components, content types. Story names and domain terms attach as traces"; at mockup "drawio remains a peer channel" |
| `cdd_guidance/actions/render/rendered_file.py` `RenderedFile` | a render reads the file as it is before the render, so "a document keeps the words its source does not hold" |
| `cdd_guidance/practices/ux/ux.md`, `front_end_code` | the fidelity writes `typescript` and `javascript` |
| The person's second answers of 2026-11-20 (`closing-brief-round-3.md`, the third wave) | "mockup in whiteboard just needs a way to associate screens and widgets to stories, scenarios, steps": a mockup's whiteboard and drawing show each screen and each control with what it serves, read back without loss; nothing more is asked of the drawings. Front-end views render between TypeScript and JavaScript both ways |
| Defects r3-gizmo-01, 02, 04, 05 | each render between the drawing and the UX context emptied the other file; a drawing read back had none of the stories, domain terms, layouts, areas or controls it was drawn from, and a region named after two buttons; the front-end code fidelity's default format was one it does not write, and a render of a view failed with a list of other formats |

#### Scenario: Keep the UX context when the drawing is rendered to markdown <!-- id:sc-reyfgc -->

Observed (`cdd_guidance/practices/ux/ux_spec.py`, "a UX map rendered over the other file its fidelity keeps").

*Given* ++bookshop/.context/ux-context.md++ holds the scope, one invariant and one note <!-- id:st-ocr4un -->
*When* Claude Code renders ++bookshop/.context/information-architecture.drawio++ to markdown <!-- id:st-r9rn49 -->
*Then* ++bookshop/.context/ux-context.md++ holds the same scope, invariant and note <!-- id:st-xkv8ms -->

#### Scenario: Keep the drawing when the UX context is rendered to drawio <!-- id:sc-3bdlyt -->

Observed (`ux_spec.py`, the same subject).

*Given* ++bookshop/.context/information-architecture.drawio++ draws four screens <!-- id:st-7in148 -->
*When* Claude Code renders ++bookshop/.context/ux-context.md++ to drawio <!-- id:st-5c8jbw -->
*Then* ++bookshop/.context/information-architecture.drawio++ is as it was, with its four screens and their transitions <!-- id:st-uyi53d -->

#### Scenario: Keep the invariants a map does not hold when it is rendered to markdown <!-- id:sc-3wpp95 -->

Observed (`ux_spec.py`, the same subject).

*Given* a ++UX map++ in JSON with the scope `Place New Order` and no invariant <!-- id:st-qnr9e4 -->
  *And* ++bookshop/.context/ux-context.md++ holds one invariant <!-- id:st-ugid9l -->
*When* Claude Code renders the map to markdown <!-- id:st-941w49 -->
*Then* ++bookshop/.context/ux-context.md++ holds `Scope: Place New Order` <!-- id:st-tz0kgz -->
  *And* it still holds its invariant <!-- id:st-1ec954 -->

#### Scenario: Read back the stories and domain terms a drawing shows <!-- id:sc-sov477 -->

Observed (`cdd_guidance/practices/ux/model/drawio/drawio_ux_map_spec.py`; drawn through the command line in `drawio_ux_map_heavy_spec.py`).

*Given* the drawing shows the ++callout++ `Stories: Add Book To Cart · View Book`, `Domain terms: Book · Cart Line` under Book Details <!-- id:st-lv6t37 -->
*When* Claude Code renders ++bookshop/.context/information-architecture.drawio++ to JSON <!-- id:st-ulrdsf -->
*Then* Book Details shows the stories Add Book To Cart and View Book <!-- id:st-hfbs8c -->
  *And* it names the domain terms Book and Cart Line <!-- id:st-q268d5 -->
  *And* each other screen has the stories of the ++callout++ under its own box <!-- id:st-ku531x -->

#### Scenario: Read back a screen's layout, each region's area, and a transition's kind of navigation <!-- id:sc-q3neqs -->

Observed (`drawio_ux_map_spec.py`; `drawio_ux_map_heavy_spec.py`).

*Given* a ++UX map++ whose Book Details has the layout split-screen, whose regions fill the areas panel and body, and whose transition Check out is a top nav <!-- id:st-fguvku -->
*When* Claude Code renders the map to drawio, then the drawing back to JSON <!-- id:st-od9b7c -->
*Then* Book Details has the layout split-screen <!-- id:st-w9tez9 -->
  *And* its regions fill the areas panel and body <!-- id:st-7ssgf4 -->
  *And* the transition Check out is a top nav <!-- id:st-zu8gk2 -->

#### Scenario: Keep what only the UX context, the board or the drawing holds when a map is rendered onto it <!-- id:sc-zv24e4 -->

Observed (`cdd_guidance/practices/ux/model/render_onto_existing_spec.py`; the drawing through the command line in `drawio_ux_map_heavy_spec.py`).

*Given* ++bookshop/.context/ux-context.md++ holds a line and a heading `Open questions` a person wrote <!-- id:st-xwx1hz -->
  *And* the ++board++ holds a card, a screen and a note a person added, a story a person wrote on a control's card, and Checkout where a person moved it <!-- id:st-jvlo1m -->
  *And* the drawing shows a screen and a control the mockup does not hold <!-- id:st-8iavwk -->
*When* Claude Code renders the map onto each of them <!-- id:st-5ttzx8 -->
*Then* ++bookshop/.context/ux-context.md++ keeps every line the person wrote, with the map's new invariant and note after its own <!-- id:st-5wdag4 -->
  *And* the ++board++ keeps the person's card in its region, the screen, the note, the story on the card, and Checkout where it was moved <!-- id:st-kjwp0v -->
  *And* the drawing still shows the screen and the control only it held <!-- id:st-vrwa6t -->
  *And* rendering the same map again changes none of the three <!-- id:st-ua3ldd -->

## Story: Take Mockup Drawing To Another Format And Back <!-- id:st-j65tu8 -->

#### Scenario: Read back the controls a drawing shows, in their own regions <!-- id:sc-ogyn3d -->

Observed (`drawio_ux_map_spec.py`; `drawio_ux_map_heavy_spec.py`).

*Given* ++bookshop/buy-a-book.html++ holds the mockup <!-- id:st-3mt5d7 -->
*When* Claude Code renders ++bookshop/buy-a-book.html++ to drawio, then the drawing back to JSON <!-- id:st-hzl81z -->
*Then* Book Details has the regions Book Summary and Add To Cart, and no other <!-- id:st-thbmwy -->
  *And* Add To Cart holds Quantity (number), then the buttons Add to cart and Back to list <!-- id:st-z6iwan -->
  *And* Payment holds Street (text), Country (dropdown), Save this card (checkbox), then the button Pay <!-- id:st-km8po0 -->

#### Scenario: Read the controls of a drawing that keeps no control types <!-- id:sc-m0zfie -->

Observed (`drawio_ux_map_spec.py`).

*Given* a drawing made before the drawing kept each control's type, with the row `Quantity` and the action strip `Add to cart · Back to list` in Add To Cart <!-- id:st-gx3d3u -->
*When* Claude Code renders the drawing to JSON <!-- id:st-z5azqr -->
*Then* Add To Cart holds Quantity with no type, then the buttons Add to cart and Back to list <!-- id:st-pm7hub -->

#### Scenario: Save a mockup's drawing and its board beside each other in the epic's .context <!-- id:sc-lm3sql -->

Observed (`cdd_guidance/practices/ux/ux_render_heavy_spec.py`, through a real cdd server; the declared paths in `ux_spec.py` and `harness/guidance/fidelity_outputs_spec.py`; the diagram chip in `space/kanban/kanban_tools_spec.py`). The person, 2026-11-20: "yes diagram is both drawio and whiteboard".

*Given* ++bookshop/buy-a-book.html++ holds the mockup <!-- id:st-96aukm -->
*When* Claude Code renders ++bookshop/buy-a-book.html++ to drawio, then to whiteboard <!-- id:st-8q2f9j -->
*Then* the drawing is saved as `bookshop/.context/buy-a-book.drawio` <!-- id:st-iu6b90 -->
  *And* the ++board++ is saved beside it as `bookshop/.context/buy-a-book.whiteboard` <!-- id:st-tkbh8e -->
  *And* each render answers the saved file, and the whiteboard render answers the writes that put the ++board++ in Claude <!-- id:st-um2wap -->
  *And* ++bookshop/buy-a-book.html++ is as it was <!-- id:st-qyaops -->

#### Scenario: Show on the drawing what each screen and each control serves <!-- id:sc-xfvs9x -->

Observed (`drawio_ux_map_spec.py`, "a screen of a UX map drawn as draw.io"; drawn through the command line in `drawio_ux_map_heavy_spec.py`). The person decided that the drawing holds no state, interaction or description of a control; those stay in the html and the JSON.

*Given* the mockup's Book Details serves what the table above lists <!-- id:st-t9aytc -->
*When* Claude Code renders the mockup to drawio <!-- id:st-r4kta9 -->
*Then* the ++callout++ under Book Details lists the screen's stories, then its scenarios, then its steps, each ++served link++ as a link to its target and `View Book` as its name <!-- id:st-qt0qe1 -->
  *And* it has the line `Add To Cart › Quantity serves steps:` with the step's link <!-- id:st-qlw6b0 -->
  *And* it has no line for Back to list <!-- id:st-w2vmgn -->

#### Scenario: Read back from the drawing what each screen and each control serves <!-- id:sc-8b1pi2 -->

Observed (`drawio_ux_map_spec.py`; `drawio_ux_map_heavy_spec.py`, "of a mockup whose screen and controls serve stories, scenarios and steps, that is read back").

*Given* the drawing of the mockup, with the ++callout++ under Book Details <!-- id:st-0hukev -->
*When* Claude Code renders the drawing to JSON <!-- id:st-0nyc14 -->
*Then* Book Details serves the story Add Book To Cart with its link's target, and the story View Book by name <!-- id:st-do7wqi -->
  *And* it serves the scenario and the step the ++callout++ lists, each with its target <!-- id:st-g1hqgo -->
  *And* Quantity serves the step, and Add to cart serves the linked scenario and the scenario named with no link <!-- id:st-qx8zf1 -->
  *And* Back to list serves nothing <!-- id:st-aam3k0 -->
  *And* Book Details has the regions Book Summary and Add To Cart, and no other <!-- id:st-82wt18 -->

## Story: Take Mockup To Claude Whiteboard And Back <!-- id:st-7xnnq7 -->

#### Scenario: Show on the board what each screen and each control serves <!-- id:sc-zbzr8k -->

Observed (`cdd_guidance/practices/ux/model/whiteboard/whiteboard_ux_map_spec.py`).

*Given* the mockup's Book Details serves what the table above lists <!-- id:st-mluzmv -->
*When* Claude Code renders the mockup to whiteboard <!-- id:st-xphpdu -->
*Then* the ++board++ has a section for Book Details and one for Checkout, and inside Book Details a section for each of its regions <!-- id:st-7aaa18 -->
  *And* the card of what Book Details serves lists `Stories:`, `Scenarios:` and `Steps:`, each ++served link++ as a markdown link, then `Domain terms:` <!-- id:st-z15may -->
  *And* the card of Quantity shows its name, its type number, and `Steps:` with the step's link <!-- id:st-mshn2n -->
  *And* the card of Back to list shows its name and its type alone <!-- id:st-nobfl1 -->
  *And* each transition is an arrow between its screens' sections, labelled with its trigger <!-- id:st-uo2hli -->

#### Scenario: Read back from the board what each screen and each control serves <!-- id:sc-oizcaj -->

Observed (`whiteboard_ux_map_spec.py`, "that is read back"; through the practice's render in `ux_spec.py`, "a mockup rendered to its board and back").

*Given* the ++board++ of the mockup <!-- id:st-xgya0f -->
*When* Claude Code renders the ++board++ to JSON <!-- id:st-9j0f8b -->
*Then* each screen has its regions with their areas, and each region its controls with their types <!-- id:st-z0xi2m -->
  *And* Book Details and each of its controls serve the stories, scenarios and steps the table above lists, each link with its target <!-- id:st-ub8kps -->
  *And* each transition joins the screens it joined, with its kind of navigation <!-- id:st-lhtw2e -->
  *And* rendering the map read back to whiteboard gives the same ++board++ <!-- id:st-nel9xj -->

#### Scenario: Read a control where a person moved its card on the board <!-- id:sc-ktwz6p -->

Observed (`whiteboard_ux_map_spec.py`, "on which a person moved a control's card to another region and wrote a story on it").

*Given* a person moved the card of Back to list into the section of Book Summary on the ++board++ <!-- id:st-hc5rt8 -->
  *And* wrote `Stories:` with the link of Add Book To Cart on the card <!-- id:st-t9mb6d -->
*When* Claude Code renders the ++board++ to JSON <!-- id:st-68xu5l -->
*Then* Book Summary holds the control Back to list <!-- id:st-ismvqi -->
  *And* Back to list serves the story Add Book To Cart, with its link's target <!-- id:st-s8wxrj -->

#### Scenario: Keep where a person put a screen when the board is drawn again <!-- id:sc-tgyrbs -->

Observed (`whiteboard_ux_map_spec.py`, "that is drawn again over a board on which a person moved a screen").

*Given* a person moved the section of Checkout on the ++board++ <!-- id:st-k3ej1p -->
*When* Claude Code renders the mockup to whiteboard again <!-- id:st-2issb8 -->
*Then* the section of Checkout is where the person put it <!-- id:st-e31aor -->

## Story: Take Mockup To Claude Design Canvas And Back <!-- id:st-xtmqp5 -->

#### Scenario: Take a mockup to a Claude Design canvas and back <!-- id:sc-obaoye -->

Observed (`cdd_guidance/practices/ux/model/claude_design/claude_design_ux_map_spec.py`; the saving and the trip back through the Render action in `cdd_guidance/actions/render/render_spec.py`, "that is a mockup in html, rendered to claude_design", and through a real cdd server in `cdd_guidance/actions/render/render_saves_beside_source_heavy_spec.py`). Written after defect r3-gizmo-03: the render answered `{}`, saved nothing, and a canvas could not be read back. The person, 2026-11-23: a mockup render to claude_design works and renders back.

*Given* ++bookshop/buy-a-book.html++ holds the mockup <!-- id:st-tdz1u8 -->
  *And* the canvas has no version yet <!-- id:st-tkvctg -->
*When* Claude Code renders ++bookshop/buy-a-book.html++ to claude_design <!-- id:st-gsk24h -->
*Then* the canvas's first version holds `design-canvas/version-1/project/canvas.json` and a prototype page for each screen, `screens/book-list.dc.html` and the rest <!-- id:st-eby4z6 -->
  *And* each prototype page is a mockup page that opens on its own screen, with its regions and controls, the transitions and what it serves <!-- id:st-sap9sp -->
  *And* `canvas.json` places each page's board on a canvas page of its own, titled with its screen's name, in screen order <!-- id:st-135ddj -->
*When* Claude Code renders `design-canvas/version-1/project/canvas.json` to html <!-- id:st-8aq7da -->
*Then* the render is ++bookshop/buy-a-book.html++ as it was <!-- id:st-515jfl -->

#### Scenario: Refuse to read a canvas that is missing a screen's prototype page <!-- id:sc-nce3z1 -->

Observed (`claude_design_ux_map_spec.py`, "whose prototype page for a screen is missing").

*Given* `design-canvas/version-1/project/canvas.json` places the board of `screens/cart.dc.html`, and the canvas holds no such page <!-- id:st-5z3w88 -->
*When* Claude Code renders `design-canvas/version-1/project/canvas.json` to html <!-- id:st-xdp5qr -->
*Then* the render is refused, naming `screens/cart.dc.html` <!-- id:st-ix53kk -->

#### Scenario: Leave a published canvas and a screen people ported as they are <!-- id:sc-s583rp -->

Observed (`render_spec.py`, "whose canvas's latest version is published" and "whose canvas holds a screen people ported where a prototype page goes"). Source: `harness/design_canvas/.context/cdr/0001-recipe-called-canvas-api.md`, people edit a published canvas, so only the person starts the version after it.

*Given* the canvas's latest version is published, or holds at `screens/cart.dc.html` a screen the agent ported from the product <!-- id:st-c6dg02 -->
*When* Claude Code renders ++bookshop/buy-a-book.html++ to claude_design <!-- id:st-t92ai8 -->
*Then* the render is refused, naming the published version or the ported screen <!-- id:st-neyerg -->
  *And* no file of the canvas is written <!-- id:st-p0ksza -->

## Story: Take View Code To Another Language And Back <!-- id:st-r4fovi -->

#### Scenario: Start the front-end code fidelity in a format it writes <!-- id:sc-anj6g6 -->

Observed (`ux_spec.py`, "Ux fidelity and format defaults").

*Given* a session that works on UX <!-- id:st-w3beyy -->
*When* the session moves UX to the front-end code fidelity <!-- id:st-3kl1x5 -->
*Then* UX works in typescript, one of the formats that fidelity writes <!-- id:st-mrnltz -->

#### Scenario: Render a view from typescript to javascript <!-- id:sc-zfa4xy -->

Observed (`cdd_guidance/practices/ux/model/view/front_end_view_spec.py`, "a front-end view written in TypeScript"; through the practice's render in `ux_spec.py`, "a front-end view rendered to another format").

*Given* ++bookshop/src/CheckoutView.tsx++ holds the Checkout ++view++, with an interface for its props, typed parameters and results, type arguments, a cast, and an import used only for a type <!-- id:st-wkda7z -->
*When* Claude Code renders ++bookshop/src/CheckoutView.tsx++ to javascript <!-- id:st-yxz2ev -->
*Then* the render holds the same ++view++ with every type annotation dropped, and the interface and the type-only import gone <!-- id:st-86534r -->
  *And* it has the component CheckoutView, the props cart, onPaid and note, and the handlers handleCity and handlePay <!-- id:st-udxpua -->
  *And* the words the screen shows, `Total: {cart.total} as charged`, are as they were <!-- id:st-pea8ad -->

#### Scenario: Render a view from javascript to typescript <!-- id:sc-zwlm7r -->

Observed (`front_end_view_spec.py`, "and back to TypeScript"; `ux_spec.py`).

*Given* the Checkout ++view++ written in JavaScript <!-- id:st-4yjwmu -->
*When* Claude Code renders it to typescript <!-- id:st-b2u4dz -->
*Then* the render holds the ++view++ as it is written, with no type annotation made up for it <!-- id:st-sgm2ll -->
  *And* it has the component CheckoutView, the props cart, onPaid and note, and the handlers handleCity and handlePay <!-- id:st-k7w2mk -->

#### Scenario: Render a view onto the view file a person wrote into, losing nothing <!-- id:sc-7kvp7g -->

Observed (`cdd_guidance/practices/ux/model/view/view_reshape_spec.py`, the same examples for a file in TypeScript and a file in JavaScript; through a real cdd server in `cdd_guidance/practices/ux/ux_render_heavy_spec.py`). The person, 2026-11-21: "re-render must not ever remove what is already there".

*Given* `bookshop/src/CheckoutView.jsx` holds the Checkout ++view++ an earlier render wrote, with a line a person wrote in the body of the handler handlePay <!-- id:st-ay4bsa -->
  *And* in ++bookshop/src/CheckoutView.tsx++ the handler handlePay is now named handleCheckout, and the view has gained the handler handleClear <!-- id:st-vcypq5 -->
*When* Claude Code renders ++bookshop/src/CheckoutView.tsx++ to javascript <!-- id:st-hrnj07 -->
*Then* `bookshop/src/CheckoutView.jsx` still holds handlePay with the person's line, under a comment that says it is no longer in the model <!-- id:st-gojlo7 -->
  *And* it holds handleCheckout and handleClear with empty bodies, before what the component returns <!-- id:st-az43m0 -->
  *And* every line the file held is still in it <!-- id:st-bvw4af -->
  *And* the render answers handlePay as kept, with handleCheckout and handleClear as the added members that may have replaced it <!-- id:st-3xpqgz -->
  *And* rendering the same ++view++ again changes nothing <!-- id:st-o0on80 -->

#### Scenario: Add a prop or a hook the view gained, and mark one it lost <!-- id:sc-5tqsw7 -->

Observed (`view_reshape_spec.py`).

*Given* a view file whose component CheckoutView takes the props cart and onPaid <!-- id:st-a6qx5a -->
*When* Claude Code renders onto it a ++view++ whose component takes cart, onPaid and note, and declares one more hook <!-- id:st-bs60vu -->
*Then* the component takes note beside cart and onPaid, and its opening line as it was is kept above as a comment <!-- id:st-uz4ko5 -->
  *And* the hook is declared after the hooks the component had <!-- id:st-xniopw -->
*When* Claude Code renders onto it a ++view++ whose component takes cart alone <!-- id:st-o8rsoy -->
*Then* the component still takes onPaid, under a comment that says the prop is no longer in the model <!-- id:st-352mk2 -->

#### Scenario: Refuse to render a view that declares what JavaScript cannot hold without its type <!-- id:sc-c5wiin -->

Observed (`front_end_view_spec.py`, "that declares an enum", "whose constructor declares a member in its parameters").

*Given* a ++view++ written in TypeScript that declares `enum Step` <!-- id:st-vqm6az -->
*When* Claude Code renders it to javascript <!-- id:st-xzf3lc -->
*Then* the render is refused, naming `enum Step` <!-- id:st-35i0le -->
  *And* no JavaScript is written without it <!-- id:st-lcaiy9 -->

#### Scenario: Refuse to render between a view and a UX map <!-- id:sc-d48g6w -->

Observed (`ux_spec.py`, "a front-end view rendered to another format").

*Given* ++bookshop/src/CheckoutView.tsx++ holds the Checkout ++view++ <!-- id:st-wzbma2 -->
*When* Claude Code renders ++bookshop/src/CheckoutView.tsx++ to drawio <!-- id:st-4ket88 -->
*Then* the render is refused: a front-end view is rendered between typescript and javascript only <!-- id:st-v3bzra -->
  *And* ++bookshop/src/CheckoutView.tsx++ is not read as a mockup page <!-- id:st-mgpbeo -->
