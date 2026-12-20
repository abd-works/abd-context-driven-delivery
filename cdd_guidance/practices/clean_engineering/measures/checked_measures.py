"""The code measures a tool supplies, which the reader keeps of the files a read names, such as the files a validate
checks: each function, class and module read from them asks the tool its project chose for each such measure in its
language, and keeps the answer as a fact on its node. A measure no tool could take is kept as the reason why, for the
measure's rule to report. A measure a fact on the node already gives, such as a function's lines, is not asked for."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

from cdd_guidance.practices.clean_engineering.measures.code_measures import CLASS, CLASSES_DEPENDED_ON, FUNCTION, MEASURES, METHODS_SET_OFF, MODULE, ChosenTools, CodeMeasure, MeasureNotTaken
from cdd_guidance.practices.clean_engineering.model import MODULE_FUNCTION_HOLDER
from cdd_guidance.practices.clean_engineering.measures.measuring_tools import MeasuredNode, MeasuringTool, ToolDoesNotTakeMeasure
from cdd_guidance.practices.clean_engineering.measures.read_facts import DESCRIBED_FACT, is_under
from cdd_guidance.practices.source_code import CODE_LANGUAGES

if TYPE_CHECKING:
    from harness.graph.graph import Node

    from cdd_guidance.practices.clean_engineering.measures.read_facts import MeasuredReading

# The language each file extension is written in, as the practice's readers name it.
_LANGUAGE_OF = {suffix: language.name for language in CODE_LANGUAGES for suffix in language.suffixes}
# The fact a module keeps of each of its files measured, by the file's path from the source root: what each measure
# of one file, such as its lines of code, answered for it. A refresh reads only some files, and a module's measure is
# taken over all of them: its longest file read 56 lines after a refresh and 1,599 after a whole read (card
# 2f5349326f11).
FILES_MEASURED_FACT = "files_measured"
# The fact a module keeps of which of its measures were taken since its files last changed, by name: any other is not
# measured yet, whatever the module, so nobody reads a missing figure as none or as zero. A read measures the files it
# names alone, whether rules run next or not, and the module's measures are taken once every file of it has an answer:
# measuring every file of a module at its first change took 1.6 s for 98 files (card 4cf85933af2c), and at its first
# check 2.8 s for the 102 of harness/graph (card 02991e4881d9).
MEASURES_TAKEN_FACT = "measures_taken"
# The measures of a class counted from its edges and its members' edges alone, which a refresh takes again of a class
# of a file it did not read whose edges came or went, as its calls into a file read again are linked again.
_READ_FROM_EDGES = (CLASSES_DEPENDED_ON, METHODS_SET_OFF)
# Every fact a taking keeps on a node, and nothing the reading keeps: a node without them is not measured yet.
MEASURED_FACTS = frozenset({FILES_MEASURED_FACT, MEASURES_TAKEN_FACT}).union(
    *({measure.name, measure.file_fact, measure.not_taken_fact} for measure in MEASURES if not measure.existing and measure.read is None)
)


class CheckedCodeMeasures:
    """The measures of the production code among the files a read names. Test code is left out, as every production
    rule leaves it out, and so is the holder the class model gathers a file's own functions under, which is no class a
    person wrote. A measure no tool could take, because none is chosen for the file's language or the chosen one is
    not installed, is kept as its reason on the first function or class of the file it was asked of, and on the
    module, so its rule reports it once for the file and not for every function in it."""

    def __init__(self, reading: "MeasuredReading", files: list[Path], chosen: ChosenTools, tools: dict[str, type[MeasuringTool]], linked_again: list["Node"] = (), checking: bool = True) -> None:
        self._reading = reading
        # Whether the rules run once these are kept, so a read naming every production file takes the measures over them all.
        self._checking = checking
        # The classes of other files whose edges a refresh changed, whose measures read from edges are taken again.
        self._linked_again = linked_again
        self._chosen = chosen
        # One of each tool for this taking, made when first asked, so a file a tool reads is read once.
        self._tool_types = tools
        self._tools: dict[str, MeasuringTool] = {}
        # Each measure already kept as not taken, with the files it was asked of, so one node of a file says so.
        self._not_taken: set[tuple[str, tuple[Path, ...]]] = set()
        root = Path(reading.in_graph.source_root).resolve()
        named = {self._from_root(file, root): file.resolve() for file in files}
        # Each checked production code file, by its path from the source root.
        self._files = {relative: file for relative, file in named.items() if relative and self._is_production_code(relative, file)}
        self._root = root
        # Whether the rules run next on every production file of the working copy, worked out when first asked.
        self._whole: bool | None = None

    def take(self) -> None:
        """Keep each measure of each function, class and module read from the checked files on its node."""
        in_graph = self._reading.in_graph
        # The nodes of the checked files are found by file, not among every function and class of the graph.
        checked = [node for node in in_graph.naming_lines_where(self._files.__contains__) if node.source.file in self._files]
        functions = [node for node in checked if node.type in ("Operation", "Property") and self._is_function(node)]
        for of, nodes in ((FUNCTION, functions), (CLASS, [node for node in checked if self._is_measured_class(node)])):
            for node in nodes:
                file = self._files[node.source.file]
                self._measure(node, of, {_LANGUAGE_OF[file.suffix]: (file,)})
        self._measure_linked_again()
        modules = in_graph.nodes("Module")
        # Only the modules whose folder holds a checked file are asked which modules they nest, each of which asks every
        # module.
        for module in (module for module in modules if any(is_under(relative, module.source.file or "") for relative in self._files)):
            nested = self._nested_in(module, modules)
            if any(self._holds(module, relative, nested) for relative in self._files):
                self._measure_module(module, nested)

    def _measure_linked_again(self) -> None:
        """Take again the measures read from edges (``_READ_FROM_EDGES``) of each class linked again that the files read
        do not hold and that is measured at all, production code in a language with a tool: what it depends on and the
        methods it can set off changed with its edges, though its own text did not."""
        for node in self._linked_again:
            relative = node.source.file or ""
            file = self._root / relative
            if relative in self._files or not self._is_measured_class(node) or not self._reading.in_graph.holds_this(node) or not self._is_production_code(relative, file):
                continue
            for measure in (measure for measure in _READ_FROM_EDGES if self._chosen.supplied_by_a_tool(measure)):
                self._measure_as_one(node, measure, {_LANGUAGE_OF[file.suffix]: (file,)})

    def _is_production_code(self, relative: str, file: Path) -> bool:
        return file.suffix in _LANGUAGE_OF and not self._reading.test_code.is_test_code(relative)

    def _is_measured_class(self, node: "Node") -> bool:
        """A class read from code: neither one only a model document describes, nor the holder of a file's functions."""
        return node.type == "OoadClass" and not node.get_fact(DESCRIBED_FACT) and node.name != MODULE_FUNCTION_HOLDER

    def _nested_in(self, module: "Node", modules: list["Node"]) -> list[str]:
        """The folders of the modules inside module's own, each measured on its own."""
        held = module.source.file or ""
        others = (other.source.file for other in modules if other is not module)
        return [other for other in others if other and other != held and is_under(other, held)]

    def _is_function(self, node: "Node") -> bool:
        """An operation, or a property a getter backs, whose node holds the getter's code."""
        return node.type == "Operation" or bool(node.get_fact("is_property"))

    def _holds(self, module: "Node", relative: str, nested: list[str]) -> bool:
        """Whether the file is the module's: in its folder or in a package inside it, whose folder owns no module card,
        and not in one of nested, the folders of the modules inside it."""
        return is_under(relative, module.source.file or "") and not any(is_under(relative, inner) for inner in nested)

    def _measure_module(self, module: "Node", nested: list[str]) -> None:
        """Keep the module's measures, each taken over all its production code files on disk, whether or not the graph
        read them. A measure of one file is asked only of the files the read names, and each answer is kept
        (``FILES_MEASURED_FACT``): a check of one file measures that file, and a validate of the module's folder, or a
        hardening validate, names every file of it. A measure read from every file is taken once each has an answer,
        kept or taken now; until then none is kept (``MEASURES_TAKEN_FACT``), never the one taken before the file
        changed, but one its answered files already put past the limit, which the rest cannot bring back. A measure the
        graph counts, such as the modules importing it, is taken at each read."""
        files = self._files_of(module, nested)
        kept = module.get_fact(FILES_MEASURED_FACT) if module.has_fact(FILES_MEASURED_FACT) else {}
        answered = {relative: {} if relative in self._files else dict(kept.get(relative) or {}) for relative in files}
        measures = [measure for measure in MEASURES if measure.of == MODULE and self._chosen.supplied_by_a_tool(measure)]
        by_file = [measure for measure in measures if measure.combined is not None]
        for relative in self._files.keys() & files.keys():
            self._measure_file(module, files[relative], by_file, answered[relative])
        module.set_fact(FILES_MEASURED_FACT, {relative: answers for relative, answers in answered.items() if answers})
        whole = all(measure.name in answers for answers in answered.values() for measure in by_file)
        for measure in measures:
            if measure in by_file:
                self._keep_combined(module, measure, self._answers_to(measure, answered), whole)
            elif self._is_taken(measure, whole):
                self._measure_as_one(module, measure, self._by_language(files.values()))
            else:
                self._forget(module, measure)
        module.set_fact(MEASURES_TAKEN_FACT, [measure.name for measure in measures if self._is_taken(measure, whole)])

    def _is_taken(self, measure: CodeMeasure, whole: bool) -> bool:
        """Whether the module's measure is taken now: one read from every file of it once each has an answer, whole;
        one comparing it with every other production file by a read naming them all; any other at each read."""
        waits_on_files = measure.combined is not None or measure.over_module_files
        return (whole or not waits_on_files) and (not measure.over_every_file or self._names_whole_working_copy)

    def _answers_to(self, measure: CodeMeasure, answered: dict[str, dict]) -> dict[str, float | int]:
        """Each file's answer to measure, by its path from the source root, of the files that answered it."""
        return {relative: answers[measure.name] for relative, answers in answered.items() if answers.get(measure.name) is not None}

    def _forget(self, module: "Node", measure: CodeMeasure) -> None:
        module.forget_fact(measure.name)
        module.forget_fact(measure.file_fact)

    @property
    def _names_whole_working_copy(self) -> bool:
        """Whether the rules run next on every production code file of the working copy, as a hardening validate of the
        repository's top folder names them: only then is a measure that compares a module's files with every other
        production file taken (``CodeMeasure.over_every_file``)."""
        if self._whole is None:
            self._whole = self._checking and self._reading.production_files_under("").keys() <= self._files.keys()
        return self._whole

    def _files_of(self, module: "Node", nested: list[str]) -> dict[str, Path]:
        """The module's production code files, by path from the source root: those on disk and those the read names."""
        found = {**self._reading.production_files_under(module.source.file or ""), **self._files}
        return {relative: found[relative] for relative in sorted(found) if self._holds(module, relative, nested)}

    def _measure_file(self, module: "Node", file: Path, measures: list[CodeMeasure], answers: dict[str, float | int | None]) -> None:
        """Keep in answers each of measures, taken of the module's one file, that it holds no answer to."""
        for measure in measures:
            if measure.name not in answers:
                answers[measure.name] = self._answer(measure, _LANGUAGE_OF[file.suffix], MeasuredNode(module, self._reading, (file,)))

    def _by_language(self, files) -> dict[str, tuple[Path, ...]]:
        found: dict[str, tuple[Path, ...]] = {}
        for file in files:
            language = _LANGUAGE_OF[file.suffix]
            found[language] = (*found.get(language, ()), file)
        return found

    def _keep_combined(self, module: "Node", measure: CodeMeasure, answers: dict[str, float | int], whole: bool) -> None:
        """Keep on the module the measure its files' answers make one, and the first file that answered it. Answered by
        some of its files alone, it is kept only when already past the limit: the longest of some files can only grow,
        and the least only fall, as the rest are measured, so the module is past the limit whatever the rest hold."""
        value = measure.combine(list(answers.values())) if answers else None
        limit = self._chosen.limit(measure)
        if value is None or not (whole or (limit is not None and measure.is_past(value, limit))):
            self._forget(module, measure)
            return
        module.set_fact(measure.file_fact, next(relative for relative, answer in answers.items() if answer == value))
        self._keep(module, measure, value)

    def _measure(self, node: "Node", of: str, files: dict[str, tuple[Path, ...]]) -> None:
        """Keep each measure taken of this kind of node: the answers of the languages its files are written in, each
        asked of the tool chosen for the measure in that language, made one as the measure combines them."""
        for measure in (measure for measure in MEASURES if measure.of == of and self._chosen.supplied_by_a_tool(measure)):
            self._measure_as_one(node, measure, files)

    def _measure_as_one(self, node: "Node", measure: CodeMeasure, files: dict[str, tuple[Path, ...]]) -> None:
        """Keep the measure of node, asked of the tool chosen in each language its files are written in, the answers
        made one as the measure combines them. A measure taken of one of a module's files keeps the file of the answer
        it took."""
        given: list[tuple[float | int, object]] = []
        for language, held in files.items():
            answer = self._answer(measure, language, MeasuredNode(node, self._reading, held))
            if answer is not None:
                given.append((answer, node.get_fact(measure.file_fact, None)))
        if not given:
            return
        value = measure.combine([answer for answer, _file in given])
        file = next((file for answer, file in given if answer == value), None)
        if file:
            node.set_fact(measure.file_fact, file)
        self._keep(node, measure, value)

    def _keep(self, node: "Node", measure: CodeMeasure, value: float | int) -> None:
        """Keep value through the node, on its parsed object's field or among its facts, so a refresh's reach notes it."""
        node.keep_fact(measure.name, value)

    def _answer(self, measure: CodeMeasure, language: str, measured: MeasuredNode) -> float | int | None:
        """The measure of the node, from the tool chosen for it in language; none when the project says it is not
        measured there, when the tool finds nothing to measure, and when no tool could take it, which the node keeps."""
        try:
            name = self._chosen.tool_name(measure, language)
            return self._tool(name, measure).value(measure, measured) if name is not None else None
        except MeasureNotTaken as reason:
            if (measure.name, measured.files) not in self._not_taken:
                self._not_taken.add((measure.name, measured.files))
                measured.node.set_fact(measure.not_taken_fact, str(reason))
            return None

    def _tool(self, name: str, measure: CodeMeasure) -> MeasuringTool:
        if name not in self._tools:
            if name not in self._tool_types:
                raise ToolDoesNotTakeMeasure(name, measure, [])
            self._tools[name] = self._tool_types[name]()
        return self._tools[name]

    def _from_root(self, file: Path, root: Path) -> str:
        """file as a node's source names it, from the source root; empty for a file outside it."""
        resolved = file.resolve()
        return resolved.relative_to(root).as_posix() if root in resolved.parents else ""
