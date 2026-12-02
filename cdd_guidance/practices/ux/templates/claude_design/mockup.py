"""Build the story canvas of {{Product}}: one prototype screen per story, drawn from each scenario's fixture through the
real domain, then the story map and the story explorer, into the working version of the UX root's design canvas.

Write the screen's markup from scratch, or take it from a page of an existing app the project can reach; porting
another Claude Design canvas is an option. Keep the product's stylesheets and components; never use a
screenshot as a screen. Every value the screen shows comes from the fixture through the domain objects; a screen keeps
only its position per step group (the page, an open sheet or dialog).

Run from the CDD checkout: PYTHONPATH=".;cdd_guidance;cdd_guidance/practices" python <this file>. Without screens to
add, the UX practice's render_story_canvas operation does the same render with the session's roots.
"""
from pathlib import Path

import cdd_guidance.practices  # noqa: F401 - registers the practices a graph reads
from cdd_guidance.patterns.lern_domain_driven.lern_domain_driven import LernDomainDriven
from cdd_guidance.practices.ux.model.claude_design.project_story_canvas import ProjectStoryCanvas
from cdd_guidance.practices.ux.model.claude_design.story_screen import StoryScreen, WrittenMarkup
from harness.graph.graph import Graph

# The project's absolute root: the story canvas refuses a relative one (ProjectRootNotAbsolute).
project_root = Path("{{project root}}").resolve()

# The knowledge graph the canvas is drawn from: the story map and its scenarios, the domain model their steps link, and
# the UX map whose screens show them, each practice read from its root, as the session's graph reads them. It is read
# again from the files on every render (force): a plain load reuses the saved graph in .context and would draw the UX
# map and scenarios as they were when it was saved.
graph = Graph()
graph.load_working_copy(str(project_root), {"stories": "{{stories root}}", "ddd": "{{domain model root}}", "ux": "{{ux root}}"}, force=True)

# One screen for each story. The fixture bar has already run the scenario's Whens up to the step group on show; the
# markup reads each domain object the steps bound under its own name ({{ order.… }}) and keeps only its position per
# step group. The markup is written from scratch here; AppPageMarkup takes a page of an existing app instead,
# PortedCanvasMarkup draws another Claude Design canvas's component, and MountedViewMarkup (mounted_view.py) mounts the
# product's own production view.
screen = StoryScreen(
    title="{{Screen title}}",
    story="{{Story}}",
    markup=WrittenMarkup(
        head='<link rel="stylesheet" href="../styles/{{product stylesheet}}.css">',
        body="""<main>
<h1>{{ order.name }}</h1>
<sc-for list="{{ order.lines }}" as="line"><p>{{ line.name }} {{ line.price }}</p></sc-for>
<sc-if value="{{ position.page === 'review' }}"><button>{{Action label}}</button></sc-if>
</main>""",
    ),
    # One position per step group the explorer lists for each scenario; an outline's example takes the outline's.
    positions={"{{first scenario}}": [{"page": "{{page before the action}}"}, {"page": "{{page after it}}"}]},
    root_class="{{screen root class}}",
    path="{{screen path}}",
    artboard="/screens/{{screen slug}}.dc.html",
)

# One call: the story map of the knowledge graph and ux.json in the UX root, the scenarios' fixtures run through the real
# domain (it stops with FixturesNotBuilt, rendering nothing, when they cannot be built: say what failed and stop, never
# write states by hand into the screens in its place), each screen written and named on the UX map, the story map and
# the explorer rendered into the working version, and the walk of every screen at every step group written to walk.md.
canvas = ProjectStoryCanvas(
    project_root=project_root,
    ux_root=project_root / "{{ux root}}",
    stories_root=project_root / "{{stories root}}",
    graph=graph,
    fixtures=LernDomainDriven().canvas_fixtures(project_root),
    # The canvas is named ux-mockup for the whole repository; name the increment, feature, epic or module it covers
    # here to name it {scope}-ux-mockup instead.
    scope="{{scope, or empty for the whole repository}}",
)
rendered = canvas.render({"{{screen slug}}": screen})
# Fix each value a step names that a screen leaves out (rendered.walk.misses), and render again until nothing is
# missing but what the person accepts.
print(rendered.summary())
