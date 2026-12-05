# Keep drag and drop on canvas screens that mount production views

On the UX practice's design canvas, a ported prototype screen draws Claude Design markup (`<dc-import name="flow">`), so a person can select and drag its elements. A screen that mounts a production view (MountedViewMarkup) holds a single `<x-import component-from-global-scope="Paradise.CanvasMount">`. The production React bundle draws everything inside it when the screen runs, so the canvas editor sees one box and drag and drop stops working once a screen moves from the prototype to production. pml-web shows this: its Display Plans and Create Credentials screens are mounted, and the other ~31 are still ported.

What's wanted: a person can still drag and restyle the elements of a mounted production screen on the canvas, and what they move is carried back to the source the screen is drawn from (the production `.tsx` view, or a layout file it reads), rather than lost at the next render. Today a drag made on a ported screen is also lost at the next render, because the render copies the flow again from its source. So the change has to cover both: keep a canvas edit, and bring it back to the source.

Questions to settle:
- Does the mounted view render to markup the canvas editor can edit, such as server-rendered DC markup with the production view's styles, or does a canvas edit become a style or layout change the view reads?
- How does an edit find its way back to the right `.tsx` file and element, for example through a data attribute naming the component and its source line?
- How does the walk treat an edit that hasn't been brought back yet?

Source: pml-web chat 762101da, 2026-12-04, after the person asked whether drag and drop goes away once a ported screen is replaced with a production view.
