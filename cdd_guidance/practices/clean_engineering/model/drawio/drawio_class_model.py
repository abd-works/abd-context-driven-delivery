"""DrawIO diagram channel for the CleanEngineering model.

Two visual fidelities share this channel (auto-detected on parse/render):

**Modules view** (modules fidelity) - system-context style:
  - Each Module is one rounded mxCell (MODULE_STYLE).
  - Path nesting is **containment**: `powers/attack` is a child cell inside `powers`.
  - Shared base classes/terms live on the **parent** (e.g. `Effect` on `powers`), not a
    fake `powers/effect` submodule. Missing path parents are synthesized as containers.
  - Cell HTML: bold name, italic purpose, <hr>, bullet list of public seam terms.
  - Edges are one-way dependencies (A -> B means A depends on B); child->path-parent
    edges are omitted (containment already shows that).
  - No stack/tech callouts; no UML props/ops.

**Class view** (model+ fidelity) - UML class diagram:
  - Each OoadClass becomes one mxCell vertex (CLASS_STYLE).
  - Properties and operations as HTML with <hr/> section separators.
  - Relationships as mxCell edges using EDGE_STYLES.
  - Classes clustered by module / composition aggregate: related concepts sit
    in tight islands, distinct contexts sit farther apart; edges use distinct
    anchors and obstacle-avoiding orthogonal waypoints.

Parse reads either shape back into the canonical model.

One render or parse is one call; the state it needs while it works lives on a writer or reader made for that call,
never on the channel, so two renders through one channel cannot see each other's ids or positions.
"""
from __future__ import annotations

import copy
import html
import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

from harness.graph.drawn_ids import DrawnPaths

from cdd_guidance.practices.clean_engineering.model.base_class_model import CleanEngineeringModel, Module, OoadClass, UnreadableSource
from cdd_guidance.practices.clean_engineering.model.class_stereotypes import marks_in
from cdd_guidance.practices.clean_engineering.model.diagram.class_layout import ArrowRouter, CardSpacing, DiagramArrow
from cdd_guidance.practices.clean_engineering.model.diagram.class_links import ClassModelLinks, DrawsClassLinks
from cdd_guidance.practices.clean_engineering.model.diagram.class_view import (
    DEPENDENCY_LABEL,
    ClassView,
    ClassViewPage,
    cell_slug as _cell_slug,
    plain_class_name as _plain_class_name,
)
from cdd_guidance.practices.clean_engineering.model.diagram.diagram_node import DiagramCleanEngineeringModel, ModulesView
from harness.whiteboard import Box
from cdd_guidance.practices.clean_engineering.model.diagram.module_layout import MODULE_START_X, MODULE_START_Y, ModuleLayout
from cdd_guidance.practices.clean_engineering.model.drawio.page.drawio_page import ClassDiagramPage, class_name_in, edge_kind
from cdd_guidance.practices.clean_engineering.model.drawio.diagram_node import (
    DrawIOClass,
    DrawIOModule,
    DrawIOImportedClass,
)
from cdd_guidance.practices.clean_engineering.model.operation import Operation
from cdd_guidance.practices.clean_engineering.model.property import Property
from cdd_guidance.practices.clean_engineering.model.concepts import gather_concepts, with_concepts
from harness.drawio import CellStyle, DrawioFile, DrawioPage, KeepsDocumentInDrawing, UnreadableDrawio
from harness.guidance.kept_drawing import is_drawn_by_a_person
from harness.guidance.practice_formats import Written
from harness.guidance.rewritten_lines import RewrittenLines

_EDGE_BASE_STYLE = 'edgeStyle=orthogonalEdgeStyle;rounded=0;html=1;fontSize=10;labelBackgroundColor=#ffffff;'
EDGE_STYLES = {'inheritance': f'{_EDGE_BASE_STYLE}endArrow=block;endSize=16;endFill=0;', 'composition': f'{_EDGE_BASE_STYLE}startArrow=diamondThin;startFill=1;startSize=14;endArrow=open;endSize=12;', 'aggregation': f'{_EDGE_BASE_STYLE}startArrow=diamondThin;startFill=0;startSize=14;endArrow=open;endSize=12;', 'association': f'{_EDGE_BASE_STYLE}endArrow=open;endSize=12;', 'dependency': f'{_EDGE_BASE_STYLE}dashed=1;endArrow=open;endSize=12;'}
DEFAULT_EDGE_STYLE = EDGE_STYLES['association']
# What an arrow's style says of its two ends and its dash, which draw the kind of relationship it is.
_LINE_END_KEYS = ('startArrow', 'startFill', 'startSize', 'endArrow', 'endFill', 'endSize', 'dashed')
UNMARKED_STYLE_KEY = 'unmarked'
"""An arrow's style lists, under this key, the properties it stands for that nobody wrote a relationship on, so reading
the drawing back writes no `<< association >>` on them."""
PAGE_EDGE_ALLOWANCE = 200
MODULES_PAGE_MARGIN = 80
"""The room a modules view leaves right of and below its last module; its title is inset half of it on each side."""
DEPENDENCY_ID_OFFSET = 20
"""Dependency arrows are numbered past the module cells, so an arrow's id never repeats a cell's."""
CLASS_PAGE_WIDTH = 1654
CLASS_PAGE_HEIGHT = 1169
MODULES_PAGE_WIDTH = 1600
MODULES_PAGE_HEIGHT = 1200
MODULE_DEP_EDGE_STYLE = 'edgeStyle=orthogonalEdgeStyle;rounded=1;endArrow=classic;html=1;strokeWidth=2;fontSize=10;'
MODULE_TITLE_STYLE = 'text;html=1;align=center;verticalAlign=middle;fontSize=18;fontStyle=1;'
MODULE_SUBTITLE_STYLE = 'text;html=1;align=center;verticalAlign=middle;fontSize=11;fontStyle=2;'
_MODULE_MARKER = 'fillColor=#1a3a6e'
_MODULE_CHILD_MARKER = 'fillColor=#dae8fc'



class DrawIOCleanEngineeringModel(DrawsClassLinks, KeepsDocumentInDrawing, DiagramCleanEngineeringModel):
    module_type = DrawIOModule

    module_cell_types: Tuple[type, ...] = (DrawIOModule,)
    """The cell types a modules view reads its cells back as, each picked by the kind its cell's style names; a model
    that draws modules of its own kinds names their cell types first."""

    def __init__(self, name: str='', sequential_order: int=1) -> None:
        super().__init__(name, sequential_order)
        # The diagram as it is now; with keep_positioning, cards and arrows already on it stay where they are.
        self.previous = None
        self.keep_positioning = False
        # With keep_positioning, also close up the empty space between the kept cards, keeping their arrangement.
        self.close_gaps = False

    def save(self) -> str:
        return self.render(self)

    def imported_class(self, source: OoadClass, from_module: str = '') -> DrawIOImportedClass:
        loaded = DrawIOImportedClass(
            name=source.name,
            sequential_order=source.sequential_order,
            from_module=from_module,
        )
        loaded.translate_from(source)
        return loaded

    def parse(self, text: str, file: str = "") -> 'DrawIOCleanEngineeringModel':
        """Read a modules-view or class-view diagram into this model's own modules, and return it."""
        root_el = self._diagram_xml(text)
        self.modules = []
        document = ClassDiagramPage(DrawioFile(root_el).whole)
        if self._looks_like_modules_diagram(document.cells):
            self._read_modules(document)
        else:
            self._read_classes(root_el, document)
        return self

    def _diagram_xml(self, text: str) -> ET.Element:
        try:
            return ET.fromstring(text)
        except ET.ParseError as error:
            raise UnreadableSource(f'draw.io diagram is not valid XML: {error}') from error

    def _read_classes(self, root_el: ET.Element, document: ClassDiagramPage) -> None:
        """A diagram of several pages holds one module per page; a single page names each card's module in its style."""
        if len(root_el.findall('diagram')) > 1:
            _ClassDiagramReader(self).read_pages([ClassDiagramPage(page) for page in DrawioFile(root_el).pages])
        else:
            _ClassDiagramReader(self).read_single_page(document)

    def render(self, canonical: CleanEngineeringModel, written: Written = Written()) -> str:
        """Become the canonical model once, as Draw.io modules and classes, then write this model's own diagram. With
        previous, the drawing this one replaces, the cards and arrows a person placed there stay where they are; without
        it, the diagram this model keeps positions from, when it keeps them."""
        if canonical is not self:
            self.translate_from(canonical)
        self.class_links = ClassModelLinks(written.folder) if written.folder is not None else None
        if self.is_modules_view:
            return _ModulesDiagramWriter(self, written.previous or self.previous).write()
        return self.class_diagram_type(self, written.previous or self.kept_previous()).write()

    @property
    def class_diagram_type(self) -> type:
        """What draws the model's class view; a model that lays its classes out its own way names its own."""
        return ClassDiagramWriter


    def kept_previous(self) -> Optional[str]:
        """The previous diagram when this render keeps its positions, else None."""
        return self.previous if self.keep_positioning else None

    def _read_modules(self, document: ClassDiagramPage) -> None:
        id_to_module: dict[str, Module] = {}
        for cell in document.vertices:
            style = cell.get('style', '')
            if _is_text_style(style):
                self._read_title(cell)
                continue
            module = self._module_in(cell, len(id_to_module) + 1) if self._is_module_style(style) else None
            if module is None:
                continue
            cell_id = cell.get('id', '')
            id_to_module[cell_id] = module
            if not cell_id.startswith('nest-'):
                self.modules.append(module)
        self._add_module_dependencies(document, id_to_module)

    def _read_title(self, cell: ET.Element) -> None:
        """The system's name, from the `{name} - Modules Context` title a modules view writes."""
        if cell.get('id') != 'title':
            return
        named = re.match(r'^(.+?)\s*[-\-]\s*Modules?', html.unescape(cell.get('value', '')))
        if named:
            self.name = named.group(1).strip()

    def _module_in(self, cell: ET.Element, sequential_order: int) -> Optional[Module]:
        """The module a cell shows, read as the first of this model's cell types that draws the cell's kind."""
        read = (kind.from_cell(cell, sequential_order) for kind in self.module_cell_types)
        return next((module for module in read if module is not None), None)

    def _looks_like_modules_diagram(self, mxcells: List[ET.Element]) -> bool:
        kinds = [self._vertex_diagram_kind(cell) for cell in mxcells]
        module_cells, class_cells = kinds.count('module'), kinds.count('class')
        return bool(module_cells) and (not class_cells or module_cells > class_cells)

    def _vertex_diagram_kind(self, cell: ET.Element) -> Optional[str]:
        if cell.get('vertex') != '1':
            return None
        style = cell.get('style', '')
        value = cell.get('value', '')
        if _is_text_style(style):
            return None
        if self._is_module_style(style):
            return 'module'
        name, _stereotypes, props, ops = _class_card_members(value)
        if name and (props or ops or 'hr size=' in value.lower()):
            return 'class'
        if name and ('\u2022' in html.unescape(value) or '-' in html.unescape(value)):
            return 'module'
        return None

    def _is_module_style(self, style: str) -> bool:
        return _MODULE_MARKER in style or _MODULE_CHILD_MARKER in style

    def _add_module_dependencies(self, document: ClassDiagramPage, id_to_module: dict[str, Module]) -> None:
        """A child cell depends on the top-level cell it sits in; then each edge source depends on its target, keeping
        the words written on the edge."""
        nested = [
            (id_to_module.get(cell.get('id', '')), id_to_module.get(cell.get('parent', '')))
            for cell in document.vertices
        ]
        drawn = [
            (id_to_module.get(cell.get('source', '')), id_to_module.get(cell.get('target', '')), html.unescape(cell.get('value', '') or ''))
            for cell in document.edges
        ]
        nested = [(child, parent, '') for child, parent in nested if parent is None or parent in self.modules]
        for dependent, depended_on, label in nested + drawn:
            if dependent is None or depended_on is None or dependent not in self.modules:
                continue
            if depended_on.name not in dependent.dependencies:
                dependent.dependencies.append(depended_on.name)
            if label:
                dependent.dependency_labels[depended_on.name] = label





def _is_text_style(style: str) -> bool:
    """Whether a cell's style draws words alone, such as a title: its first word is `text`. A style that only ends in
    `text;`, as `kind=boundedContext;` does, draws a box."""
    return CellStyle(style).role == 'text'


class _ClassDiagramReader:
    """Reads class cards and the arrows between them back into a model. One reader serves one parse."""

    def __init__(self, model: DrawIOCleanEngineeringModel) -> None:
        self.model = model
        self._classes_by_cell: dict[str, OoadClass] = {}
        self._names_by_cell: dict[str, str] = {}
        self._seen_names: set[str] = set()

    def read_single_page(self, page: ClassDiagramPage) -> None:
        """One page: each card names its module in its style."""
        modules: Dict[str, DrawIOModule] = {}
        for cell, oclass in self._class_cards(page):
            self._names_by_cell[cell.get('id', '')] = oclass.name
            if 'dashed=1' in cell.get('style', ''):
                continue
            module_name = CellStyle(cell.get('style', '')).value('module')
            module = modules.setdefault(module_name, DrawIOModule(name=module_name, sequential_order=len(modules) + 1))
            oclass.sequential_order = len(self._classes_by_cell) + 1
            module.classes.append(oclass)
            self._classes_by_cell[cell.get('id', '')] = oclass
        self.model.modules.extend(modules.values())
        self._read_arrows(page)

    def read_pages(self, pages: List[ClassDiagramPage]) -> None:
        """One Draw.io page → one module; skip dashed «from:» import cards."""
        for page in pages:
            module = DrawIOModule(name=page.name or f'module-{len(self.model.modules) + 1}', sequential_order=len(self.model.modules) + 1)
            self._read_page_cards(page, module)
            if module.classes:
                self.model.modules.append(module)
            self._read_arrows(page)

    def _read_page_cards(self, page: ClassDiagramPage, module: DrawIOModule) -> None:
        for cell, oclass in self._class_cards(page):
            self._names_by_cell[cell.get('id', '')] = oclass.name
            if 'dashed=1' in cell.get('style', '') or oclass.name in self._seen_names:
                continue
            self._seen_names.add(oclass.name)
            oclass.sequential_order = len(module.classes) + 1
            module.classes.append(oclass)
            self._classes_by_cell[cell.get('id', '')] = oclass

    def _class_cards(self, page: ClassDiagramPage) -> List[Tuple[ET.Element, DrawIOClass]]:
        """Each class card on the page, with the class it shows; the caller numbers the classes it keeps."""
        cards = []
        for cell in page.vertices:
            name, stereotypes, props, ops = _class_card_members(cell.get('value', ''))
            if not name:
                continue
            oclass = DrawIOClass(name=_plain_class_name(name), sequential_order=1)
            _take_members(oclass, props, ops)
            oclass.stereotypes = stereotypes + [item for item in marks_in(name) if item not in stereotypes]
            for folded in self._folded_classes(cell.get('value', '')):
                oclass.fold(folded)
            cards.append((cell, oclass))
        return cards

    def _folded_classes(self, card_html: str) -> List[DrawIOClass]:
        """The classes drawn inside a class card below its own operations, each under its own heading with its
        stereotypes, its properties, and its operations."""
        sections = re.split('<hr\\s+size="1"\\s*/?>', html.unescape(card_html), flags=re.IGNORECASE)
        folded = []
        for start in range(_CARD_PARTS, len(sections) - _CARD_PARTS + 1, _CARD_PARTS):
            heading, properties, operations = sections[start:start + _CARD_PARTS]
            name = class_name_in(heading)
            if not name:
                continue
            oclass = DrawIOClass(name=_plain_class_name(name), sequential_order=1)
            oclass.stereotypes = marks_in(heading)
            _take_members(oclass, _card_properties(properties), _card_operations(operations))
            folded.append(oclass)
        return folded

    def _read_arrows(self, page: ClassDiagramPage) -> None:
        """Each arrow marks the property it stands for with its kind; the properties then derive their relationships."""
        for cell in page.edges:
            source = self._classes_by_cell.get(cell.get('source', ''))
            if source is None:
                continue
            target_id = cell.get('target', '')
            target = self._classes_by_cell.get(target_id)
            target_name = target.name if target is not None else self._names_by_cell.get(target_id, target_id)
            kind = page.kind_of(cell)
            if kind == 'inheritance' and target_name not in source.bases:
                source.bases.append(target_name)
            words = html.unescape(cell.get('value', '') or '')
            for label in DEPENDENCY_LABEL.findall(words):
                source.arrows.depend_on(target_name, label.strip())
            source.take_arrow(target_name, kind, words, CellStyle(cell.get('style', '')).value(UNMARKED_STYLE_KEY))
        for oclass in self._classes_by_cell.values():
            for prop in oclass.properties:
                prop.arrow.derive()


# The name and id of the one page a modules view is drawn on.
MODULES_PAGE = ('Modules Context', 'modules-context')


class _ModulesDiagramWriter(ModulesView):
    """Writes one modules-view diagram: top-level modules layered by dependency depth, path children nested inside."""

    def __init__(self, channel: DrawIOCleanEngineeringModel, kept: Optional[str] = None) -> None:
        super().__init__(channel)
        # The drawing this one replaces, whose module boxes stay where they stood.
        self._kept = kept
        self._bounds: Dict[str, Box] = {}
        self._parent_ids: Dict[str, str] = {}
        self._cell_ids: Dict[str, str] = {
            name: f'nest-{_cell_slug(name)}' if name in self._forest.synthetic else _cell_slug(name) or name
            for name in self._forest.by_name
        }

    def write(self) -> str:
        over = _page_drawn_over(self._kept, [MODULES_PAGE])
        previous_positions = over[2].positions() if over else {}
        self._lay_out()
        mxfile = ET.Element('mxfile')
        mxfile.set('host', 'CleanEngineering.diagram.drawio')
        diagram = ET.SubElement(mxfile, 'diagram')
        diagram.set('name', MODULES_PAGE[0])
        diagram.set('id', MODULES_PAGE[1])
        model_el = ET.SubElement(diagram, 'mxGraphModel')
        page_width = int(max(MODULES_PAGE_WIDTH, max((b.x + b.w for b in self._bounds.values()), default=MODULE_START_X) + MODULES_PAGE_MARGIN))
        page_height = int(max(MODULES_PAGE_HEIGHT, max((b.y + b.h for b in self._bounds.values()), default=MODULE_START_Y) + MODULES_PAGE_MARGIN))
        _set_graph_attrs(model_el, page_width, page_height)
        root_el = _add_graph_root(model_el)
        self._write_titles(root_el, page_width)
        for name in self._forest.in_model_order(self._forest.roots):
            self._write_module(root_el, name, previous_positions)
        self._write_dependencies(root_el)
        ET.indent(ET.ElementTree(mxfile), space='  ')
        return ET.tostring(mxfile, encoding='unicode', xml_declaration=False)

    def _write_titles(self, root_el: ET.Element, page_width: int) -> None:
        subtitle = (
            'Independent modules with one-way dependencies. Arrows point toward the depended-on module (build before). '
            'Path nesting = containment; shared base terms live on the parent.'
        )
        for cell_id, value, style, y, height in (
            ('title', self._channel.modules_title, MODULE_TITLE_STYLE, '20', '32'),
            ('subtitle', subtitle, MODULE_SUBTITLE_STYLE, '55', '20'),
        ):
            cell = ET.SubElement(root_el, 'mxCell', attrib={'id': cell_id, 'value': value, 'style': style, 'parent': '1', 'vertex': '1'})
            ET.SubElement(cell, 'mxGeometry', attrib={
                'x': str(MODULES_PAGE_MARGIN // 2), 'y': y, 'width': str(page_width - MODULES_PAGE_MARGIN),
                'height': height, 'as': 'geometry',
            })

    def _write_module(self, root_el: ET.Element, name: str, previous_positions: Dict[str, Tuple[float, float]]) -> None:
        cell_id = self._cell_ids[name]
        parent_id = self._parent_ids.get(name, '1')
        bounds = self._bounds[name]
        x, y, width, height = bounds.x, bounds.y, bounds.w, bounds.h
        if cell_id in previous_positions and parent_id == '1':
            x, y = previous_positions[cell_id]
        node = self._cells[name]
        node.cell_id = cell_id
        node.parent_id = parent_id
        node.nested = parent_id != '1'
        node.geometry = Box(float(x), float(y), float(width), float(height))
        node.append_to(root_el)

    def _write_dependencies(self, root_el: ET.Element) -> None:
        edge_number = len(self._forest.by_name) + DEPENDENCY_ID_OFFSET
        for module in self._channel.modules:
            source_id = self._cell_ids.get(module.name)
            for dependency in module.dependencies:
                target_id = self._cell_ids.get(dependency)
                if dependency == module.path_parent or not source_id or not target_id:
                    continue
                edge_number += 1
                _drawn_between(f'dep-{edge_number}', self._cells.get(module.name), self._cells.get(dependency), 'dependency')
                cell = ET.SubElement(root_el, 'mxCell', attrib={
                    'id': f'dep-{edge_number}', 'value': self._cells[module.name].dependency_labels.get(dependency, ''),
                    'style': MODULE_DEP_EDGE_STYLE, 'edge': '1',
                    'source': source_id, 'target': target_id, 'parent': '1',
                })
                ET.SubElement(cell, 'mxGeometry', attrib={'relative': '1', 'as': 'geometry'})

    def _lay_out(self) -> None:
        """The shared modules layout: roots in columns by dependency depth, path children nested inside their parents."""
        layout = ModuleLayout(self._forest, self._cells).lay_out()
        self._bounds = layout.bounds
        self._parent_ids = {
            name: self._cell_ids[parent] if parent is not None else '1' for name, parent in layout.parent_of.items()
        }


@dataclass(frozen=True)
class HeldPage:
    """What the page drawn over holds, each card under the id it has now: where each stands, the class each shows, each
    arrow by its ends, and the highest number an arrow is called by. Empty when no page is drawn over."""

    positions: Dict[str, Tuple[float, float]] = field(default_factory=dict)
    edges: Dict[Tuple[str, str], ET.Element] = field(default_factory=dict)
    names: Dict[str, str] = field(default_factory=dict)
    last_number: int = 0


class ClassDiagramWriter(ClassView):
    """Writes one class-view diagram as Draw.io pages, each drawn by its page_type."""

    # The name and id of the one page a diagram that fits on one page is drawn on; a view of its own names its own.
    single_page = ('CleanEngineering Model', 'CleanEngineering-model')

    def __init__(self, channel: DrawIOCleanEngineeringModel, kept: Optional[str] = None) -> None:
        # The drawing this one replaces, whose cards and arrows stay where they stood; set before the view reads its pages.
        self.kept = kept
        super().__init__(channel)

    @property
    def page_type(self) -> type:
        """What draws one page of the diagram; a writer that lays its pages out its own way names its own."""
        return ClassDiagramPageWriter

    def write(self) -> str:
        mxfile = ET.Element('mxfile')
        mxfile.set('host', 'CleanEngineering.diagram.drawio')
        if self.on_one_page:
            self._write_single_page(mxfile)
        else:
            for module in self.named_modules:
                self._write_module_page(mxfile, module)
        ET.indent(ET.ElementTree(mxfile), space='  ')
        return ET.tostring(mxfile, encoding='unicode', xml_declaration=False)

    @property
    def own_pages(self) -> List[Tuple[str, str]]:
        """The name and id of each page a diagram on one page may be drawn on, as a drawing names it: the page named for
        the one module it draws, as tools-model.drawio's "tools" page, then the page a render names for no module."""
        named = [(module.name.strip(), f'page-{_cell_slug(module.name.strip())}') for module in self.named_modules]
        return [*named[:len(named) == 1], self.single_page]

    def _write_single_page(self, mxfile: ET.Element) -> None:
        over = _page_drawn_over(self.kept, self.own_pages)
        graph = self._add_diagram_page(mxfile, *(over[:2] if over else self.single_page))
        self.page_type(self).write(graph, self._held_by_ids_now(ClassDiagramPage(over[2]) if over else None))

    def _write_module_page(self, mxfile: ET.Element, module: Module) -> None:
        page_name = module.name.strip()
        graph = self._add_diagram_page(mxfile, page_name, f'page-{_cell_slug(page_name)}')
        self.page_type(self, module).write(graph, self._held_by_ids_now(self.previous_pages.get(page_name)))

    def _held_by_ids_now(self, drawn: Optional[ClassDiagramPage]) -> HeldPage:
        """What drawn, the page drawn over, holds, each card under the id it has now: a card the drawing holds under another id, as a renamed class's card holds the id its old name
        gave it, is found by the class's node (*DrawnPaths* ``held_id``), so it stays where it was and keeps its arrows'
        routes; drawn again in its place, renaming the class with the most arrows on tools-model.drawio laid out its card
        anew and routed its 23 arrows again, about 50 s (card 4dbe24d09be7). Empty for no page."""
        if drawn is None:
            return HeldPage()
        now = self._ids_now_of_held()
        positions = {now.get(cell, cell): place for cell, place in drawn.page.positions().items()}
        edges = {(now.get(source, source), now.get(target, target)): edge for (source, target), edge in drawn.edges_by_ends().items()}
        names = {now.get(cell, cell): name for cell, name in drawn.class_names.items()}
        numbers = [int(cell.get('id')) for cell in drawn.cells if (cell.get('id') or '').isdigit()]
        return HeldPage(positions, edges, names, max(numbers, default=0))

    def _ids_now_of_held(self) -> Dict[str, str]:
        """The id each card has now, by the id the drawing drawn over gives the same class's card when that differs; a
        class read for no node, as one a person drew, keeps the id it has."""
        now: Dict[str, str] = {}
        for cell_id, oclass in self.classes_by_cell.items():
            held = DrawnPaths.held_id(oclass.node_path) if oclass.node_path else None
            if held and held != cell_id:
                now[held] = cell_id
        return now

    def _previous_pages(self) -> Dict[str, ClassDiagramPage]:
        """The pages of the diagram this render replaces, by name; none when it keeps no positions or the previous
        text is not a draw.io file."""
        previous = self.kept
        if not previous:
            return {}
        try:
            return {page.name: ClassDiagramPage(page) for page in DrawioFile.from_text(previous).pages}
        except UnreadableDrawio:
            return {}

    def _add_diagram_page(self, mxfile: ET.Element, page_name: str, page_id: str) -> ET.Element:
        """A new diagram page; returns its mxGraphModel."""
        diagram = ET.SubElement(mxfile, 'diagram')
        diagram.set('name', page_name)
        diagram.set('id', page_id)
        graph = ET.SubElement(diagram, 'mxGraphModel')
        _set_graph_attrs(graph, CLASS_PAGE_WIDTH, CLASS_PAGE_HEIGHT)
        return graph


class ClassDiagramPageWriter(ClassViewPage):
    """One Draw.io page of a class diagram."""

    def write(self, graph: ET.Element, held: HeldPage) -> None:
        """Place the cards, keeping any a person already placed (closing up the space between them when the render asks
        to), then draw arrows, keeping the routes already drawn."""
        root_el = _add_graph_root(graph)
        cards, arrows = self.laid_out(held.positions)
        arrows = [*arrows, *self._arrows_held_only(cards, arrows, held)]
        previous_edges = held.edges
        if self._writer.kept and self._writer.channel.close_gaps and CardSpacing(list(cards.values()), arrows).close_gaps():
            # A card moved, so an arrow kept from the last drawing no longer meets it: every arrow is drawn again.
            previous_edges = {}
        # Each cell drawn round a group of cards goes on the page before the cards, so it lies behind them.
        self.enclose(root_el, cards)
        for card in cards.values():
            card.append_to(root_el)
        kept_pairs = self._copy_kept_edges(root_el, cards, arrows, previous_edges)
        self._note_arrows_gone(cards, arrows, held)
        new_arrows = [arrow for arrow in arrows if (arrow.source, arrow.target) not in kept_pairs]
        if DrawnPaths.is_saying_ids_only():
            # Made only for the ids of its cells and written nowhere: an arrow the drawing lacks gets its id unrouted,
            # since routing the 44 arrows tools-model.drawio lacked took 65 s before an edit was answered (card 31d9b81ec20e).
            self._append_edges(root_el, cards, new_arrows, held.last_number, anchored=False)
        else:
            kept_paths = [self._edge_waypoints(previous_edges[pair]) for pair in kept_pairs]
            self._append_edges(root_el, cards, ArrowRouter(list(cards.values()), new_arrows, kept_paths=kept_paths).route(), held.last_number)
        graph.set('pageWidth', str(int(max((card.geometry.x + card.geometry.w for card in cards.values()), default=0) + PAGE_EDGE_ALLOWANCE)))
        graph.set('pageHeight', str(int(max((card.geometry.y + card.geometry.h for card in cards.values()), default=0) + PAGE_EDGE_ALLOWANCE)))

    def _arrows_held_only(self, cards: Dict[str, DrawIOClass], arrows: List[DiagramArrow], held: HeldPage) -> List[DiagramArrow]:
        """Each arrow an earlier render drew on held that its class still says though a render draws it no more: taken
        off, the drawing would lose what the class still names. Another arrow tells a reader as much as it does, such as
        a solid arrow the other way beside a dependency; or it names the operation that uses the other class, which a
        render drew until 2026-12-06."""
        drawn, said = {(arrow.source, arrow.target) for arrow in arrows}, self._arrows_said()
        kept: List[DiagramArrow] = []
        for pair, edge in held.edges.items():
            if pair in drawn or is_drawn_by_a_person(edge.get('id', '')) or not all(end in cards for end in pair):
                continue
            words = edge.get('value', '')
            if pair in said:
                kept.append(said[pair])
            elif _uses_in_operation(cards[pair[0]], words, held.names.get(pair[1], '')):
                kept.append(DiagramArrow(*pair, edge_kind(edge.get('style', '')), words))
        return kept

    def enclose(self, root_el: ET.Element, cards: Dict[str, DrawIOClass]) -> None:
        """Draw a cell round each group of the placed cards, such as a container round each module's cards; a page
        draws none by default."""

    def _copy_kept_edges(self, root_el: ET.Element, cards: Dict[str, DrawIOClass], arrows: List[DiagramArrow], previous_edges: Dict[Tuple[str, str], ET.Element]) -> set:
        """Copy each of arrows, the page's, that the drawing drawn over holds, its route as it was, joining the two cards
        by the ids they have now, which a renamed class's card does not have on the drawing, and drawn as the model now
        says it (``_drawn_as_now``), and saying the nodes it joins as an arrow routed anew does (``_drawn_between``): the
        cells of a drawing before an edit are found by drawing the model over it, and a rename pairs each arrow by those
        nodes (card 6c328cb97f39)."""
        kept_pairs: set[Tuple[str, str]] = set()
        for arrow in arrows:
            existing = previous_edges.get((arrow.source, arrow.target))
            if existing is None:
                continue
            kept = copy.deepcopy(existing)
            kept.set('source', arrow.source)
            kept.set('target', arrow.target)
            if not is_drawn_by_a_person(kept.get('id', '')):
                self._drawn_as_now(kept, arrow)
            root_el.append(kept)
            _drawn_between(existing.get('id', ''), cards.get(arrow.source), cards.get(arrow.target), arrow.kind)
            kept_pairs.add((arrow.source, arrow.target))
        return kept_pairs

    def _drawn_as_now(self, edge: ET.Element, arrow: DiagramArrow) -> None:
        """Give edge, an arrow kept from the drawing, the words and the line ends of arrow, and the properties it stands
        for that nobody wrote a relationship on, the rest of its style as it was: kept whole, 24 arrows of this
        repository's class drawings said words or a relationship their classes no longer had (card 1d425694db9c)."""
        edge.set('value', arrow.label)
        style, now = edge.get('style', ''), EDGE_STYLES.get(arrow.kind, DEFAULT_EDGE_STYLE)
        if edge_kind(style) != edge_kind(now):
            style = _without_keys(style, _LINE_END_KEYS) + now.removeprefix(_EDGE_BASE_STYLE)
        edge.set('style', f'{_without_keys(style, (UNMARKED_STYLE_KEY,))}{self._unmarked_style(arrow)}')

    def _note_arrows_gone(self, cards: Dict[str, DrawIOClass], arrows: List[DiagramArrow], held: HeldPage) -> None:
        """Note (*RewrittenLines*) each arrow an earlier render drew from one of the page's own cards to a class the card
        relates to no more, so the save takes it off the drawing; an arrow a person drew stays. The class an arrow leads
        to may be one the page draws no card for, such as a base in another module whose card an earlier render drew: it
        is then found by the name its card shows, for an arrow numbered as a render numbers them alone."""
        related = {(arrow.source, arrow.target) for arrow in arrows}
        for (source, target), edge in held.edges.items():
            if (source, target) in related or source not in cards or is_drawn_by_a_person(edge.get('id', '')):
                continue
            is_gone = edge.get('id', '').isdigit() and not (self.is_imported(source) or _names_class(cards[source], held.names.get(target, '')))
            if target in cards or is_gone:
                RewrittenLines.note(edge.get('id', ''))

    def _edge_waypoints(self, edge: ET.Element) -> List[Tuple[int, int]]:
        return [(int(float(point.get('x', 0))), int(float(point.get('y', 0)))) for point in edge.iter('mxPoint')]

    def _append_edges(self, root_el: ET.Element, cards: Dict[str, DrawIOClass], routed: List[DiagramArrow], last_number: int, anchored: bool = True) -> None:
        """Each routed arrow as an edge cell, numbered after the highest number on the page and after last_number, the
        highest on the page drawn over: given the number of an arrow only that page holds, a new one was written in its
        place, and the drawing lost the other (card 1d425694db9c). With anchored false, each arrow as an edge cell with
        no route, its ends anchored at no side of either card."""
        used_ids = [int(cell.get('id')) for cell in root_el.iter('mxCell') if (cell.get('id') or '').isdigit()]
        first_id = max(*used_ids, last_number) + 1
        for offset, arrow in enumerate(routed):
            root_el.append(self._edge_cell(arrow, cards, str(first_id + offset), anchored))

    def _edge_cell(self, arrow: DiagramArrow, cards: Dict[str, DrawIOClass], edge_id: str, anchored: bool = True) -> ET.Element:
        style = EDGE_STYLES.get(arrow.kind, DEFAULT_EDGE_STYLE)
        if arrow.straight:
            style = style.replace('edgeStyle=orthogonalEdgeStyle;', 'edgeStyle=none;')
        _drawn_between(edge_id, cards.get(arrow.source), cards.get(arrow.target), arrow.kind)
        style += self._unmarked_style(arrow)
        cell = ET.Element('mxCell', attrib={
            'id': edge_id, 'value': arrow.label, 'style': self._anchored_style(style, arrow, cards) if anchored else style, 'edge': '1',
            'source': arrow.source, 'target': arrow.target, 'parent': '1',
        })
        geo = ET.SubElement(cell, 'mxGeometry', attrib={'relative': '1', 'as': 'geometry'})
        if arrow.corners:
            points = ET.SubElement(geo, 'Array', attrib={'as': 'points'})
            for x, y in arrow.corners:
                ET.SubElement(points, 'mxPoint', attrib={'x': str(x), 'y': str(y)})
        return cell

    def _unmarked_style(self, arrow: DiagramArrow) -> str:
        """What an arrow's style says of the properties it stands for that nobody wrote a relationship on; empty for none."""
        unmarked = self._writer.unmarked_properties.get((arrow.source, arrow.target))
        return f"{UNMARKED_STYLE_KEY}={','.join(unmarked)};" if unmarked else ''

    def _anchored_style(self, base_style: str, arrow: DiagramArrow, cards: Dict[str, DrawIOClass]) -> str:
        """The arrow's style plus its exit and entry points, as fractions of each card, so Draw.io keeps both ends put."""
        exit_x, exit_y, entry_x, entry_y = arrow.anchors_on(cards[arrow.source].geometry, cards[arrow.target].geometry)
        return (
            f'{base_style}exitX={exit_x};exitY={exit_y};exitDx=0;exitDy=0;exitPerimeter=0;'
            f'entryX={entry_x};entryY={entry_y};entryDx=0;entryDy=0;entryPerimeter=0;'
        )


def _drawn_between(edge_id: str, source: object, target: object, kind: str) -> None:
    """Say that the edge edge_id draws an arrow of kind between the nodes source and target are drawn for, by their
    paths (*DrawnPaths*); nothing when either is drawn for no node."""
    ends = (getattr(source, 'node_path', ''), getattr(target, 'node_path', ''))
    if all(ends):
        DrawnPaths.drawn(edge_id, *ends, part=kind)


def _names_class(oclass: OoadClass, name: str) -> bool:
    """Whether oclass says it extends, holds or acts on the class called name."""
    return _is_named(name, *oclass.bases, *(each.target for each in oclass.dependencies), *(prop.type_hint or '' for prop in oclass.properties))


def _uses_in_operation(oclass: OoadClass, operation: str, name: str) -> bool:
    """Whether the operation of oclass called operation takes, gives or calls the class called name."""
    return any(_is_named(name, each.card_line, *each.callees) for each in oclass.operations if each.name == operation)


def _is_named(name: str, *texts: str) -> bool:
    """Whether one of texts holds the class name name as a word of its own."""
    word = re.compile(rf'(?<!\w){re.escape(_plain_class_name(name))}(?!\w)')
    return bool(name) and any(word.search(text) for text in texts)


def _without_keys(style: str, keys: Tuple[str, ...]) -> str:
    """style without the value it sets for each of keys."""
    return ''.join(f'{part};' for part in style.split(';') if part and part.split('=', 1)[0] not in keys)


def _set_graph_attrs(graph: ET.Element, page_width: int, page_height: int) -> None:
    for k, v in [('dx', '1200'), ('dy', '800'), ('grid', '1'), ('gridSize', '10'), ('guides', '1'), ('tooltips', '1'), ('connect', '1'), ('arrows', '1'), ('fold', '1'), ('page', '1'), ('pageScale', '1'), ('pageWidth', str(page_width)), ('pageHeight', str(page_height)), ('math', '0'), ('shadow', '0')]:
        graph.set(k, v)


def _add_graph_root(graph: ET.Element) -> ET.Element:
    root_el = ET.SubElement(graph, 'root')
    ET.SubElement(root_el, 'mxCell', attrib={'id': '0'})
    ET.SubElement(root_el, 'mxCell', attrib={'id': '1', 'parent': '0'})
    return root_el


def _class_card_members(card_html: str) -> Tuple[Optional[str], List[str], List[Tuple[Property, str]], List[Tuple[Operation, str]]]:
    """The class name, stereotypes, properties, and operations a UML class card shows, each member with the name of the
    concept it serves; no name for a cell that is not a class card."""
    text = html.unescape(card_html)
    if ('\u2022' in text or '-' in text) and 'hr size="1"' not in text.lower() and ('<hr size=' not in text.lower()):
        if re.search('<i[^>]*>', text, re.IGNORECASE):
            return (None, [], [], [])
    name = class_name_in(card_html)
    if not name:
        return (None, [], [], [])
    sections = re.split('<hr\\s+size="1"\\s*/?>', text, flags=re.IGNORECASE)
    stereotypes = marks_in(sections[0])
    if len(sections) < 3:
        return (name, stereotypes, [], [])
    return (name, stereotypes, _card_properties(sections[1]), _card_operations(sections[2]))


# A class card's own parts: its heading, its properties, its operations. Each class folded into it adds three more.
_CARD_PARTS = 3


def _take_members(oclass: OoadClass, properties: List[Tuple[Property, str]], operations: List[Tuple[Operation, str]]) -> None:
    """Give oclass the properties and operations its card shows, each grouped under the concept it serves."""
    oclass.properties = [prop for prop, _concept in properties]
    oclass.operations = [operation for operation, _concept in operations]
    gather_concepts(oclass, [*properties, *operations])


def _card_properties(section: str) -> List[Tuple[Property, str]]:
    """The properties a card's compartment shows, each with the name of the concept the `// concept:` line above it
    names."""
    return [(Property.from_signature(line) or Property(name=line.strip()), concept) for concept, line in _card_members(section)]


def _card_operations(section: str) -> List[Tuple[Operation, str]]:
    """The operations a card's compartment shows, each with the name of the concept the `// concept:` line above it
    names."""
    read = [(Operation.from_signature(line), concept) for concept, line in _card_members(section)]
    return [(operation, concept) for operation, concept in read if operation is not None]


def _card_members(section: str) -> List[Tuple[str, str]]:
    """Each member line of a compartment, without its mark, with the concept the `// concept:` line above it names."""
    raw = [
        line.strip()
        for line in re.findall(r'(?:^|>|<br\s*/?>)\s*((?:[+\-]|//)\s*.+?)(?=<br\s*/?>|</)', section, flags=re.IGNORECASE)
        if line.strip()
    ]
    marked = with_concepts(raw, lambda line: line[2:] if line.startswith("//") else None)
    return [(concept, re.sub(r"^[+\-]\s*", "", line)) for concept, line in marked if not line.startswith("//")]


def _card_lines(section: str) -> List[str]:
    # UML lines start after a tag. Stop at the next break, so Collection<Customer> stays intact.
    return [
        line.strip()
        for line in re.findall(r'(?:^|>|<br\s*/?>)\s*[+\-]\s*(.+?)(?=<br\s*/?>|</)', section, flags=re.IGNORECASE)
        if line.strip()
    ]


def _page_drawn_over(text: Optional[str], own: List[Tuple[str, str]]) -> Optional[Tuple[str, str, DrawioPage]]:
    """The name, id and cells of the page of the drawing text that a diagram on one page is drawn on again: the first of
    own, the names and ids of the pages it may be drawn on, that a page of text has by its name or its id, else the one
    page text holds, whatever a person named it (under the last of own, the page a render names for no module, when
    they named it nothing); none when text holds no drawing, or several pages none of which is named for it. Found by its name or id, never by its place among the pages: tools-model.drawio, holding a page an
    earlier render left in front of its "tools" page, had every render drawn over that first page (card 738d3fbb5159)."""
    if not text:
        return None
    try:
        document = ET.fromstring(text.strip())
    except ET.ParseError:
        return None
    if document.tag == "mxGraphModel" and document.find("root") is not None:
        return (*own[-1], DrawioPage("", document.find("root")))
    pages = [page for page in document.findall("diagram") if page.find("mxGraphModel/root") is not None] if document.tag == "mxfile" else []
    named = next((page for name, page_id in own for page in pages if page.get("name") == name or page.get("id") == page_id), None)
    held = named if named is not None else (pages[0] if len(pages) == 1 else None)
    if held is None:
        return None
    name = held.get("name") or ""
    name_and_id = (name, held.get("id") or f"page-{_cell_slug(name)}") if name else own[-1]
    return (*name_and_id, DrawioPage(name, held.find("mxGraphModel/root")))
