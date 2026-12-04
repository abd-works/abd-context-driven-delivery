"""A UX map written as ux.json carries each screen's, region's, control's, interaction's, transition's, content type's
and navigation component's identity as its record's identity, and a copy into another format carries it too, so the map read
back from JSON is known to hold the same nodes as the drawing or document it was rendered from."""

from expects import contain, equal, expect
from mamba import before, context, description, it

from cdd_guidance.practices.ux.model.json.nodes import JsonUxMap
from cdd_guidance.practices.ux.model.ux_map import UxMap
from cdd_guidance.practices.ux.model.ux_map_spec_fixture import OrderingMap


def _parts(ux_map):
    """Every node the map writes, screens with their regions, controls and interactions first, then its components."""
    parts = []
    for screen in ux_map.screens:
        parts.append(screen)
        for region in screen.regions:
            parts.append(region)
            for control in region.controls:
                parts.extend([control, *control.interactions])
    return parts + [*ux_map.transitions, *ux_map.content_types, *ux_map.nav_components]


def _identities(ux_map):
    return [(part.name, part.identity) for part in _parts(ux_map)]


def _identified_map():
    ux_map = OrderingMap().build(UxMap.create())
    for number, part in enumerate(_parts(ux_map), start=1):
        part.identity = f"ux-{number:06d}"
    return ux_map


with description("a UX map whose nodes carry identities"):
    with before.all:
        self.source = _identified_map()
        self.rendered = JsonUxMap.create().render(self.source)

    with context("that is written as JSON"):
        with it("should write a screen's identity as its record's identity"):
            expect(self.rendered).to(contain(f'"identity": "{self.source.screens[0].identity}"'))

        with it("should read back every node with the identity it was written with"):
            expect(_identities(JsonUxMap.create().parse(self.rendered))).to(equal(_identities(self.source)))

    with context("that is copied into another format"):
        with it("should carry every node's identity into the copy"):
            expect(_identities(JsonUxMap.create().copy_of(self.source))).to(equal(_identities(self.source)))
