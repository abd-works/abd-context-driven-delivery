"""Source code as several practices read it: an operation's body in its language, the brackets of a brace-language span,
a call graph written in a document, the imports of a script, a span of source measured for the rules, and which files
are test code. It depends on nothing in the practices, so Stories, BDD, DDD, the patterns, and space/session read code
without loading Clean Engineering's class model."""

from cdd_guidance.practices.source_code.bracket_structure import BracketStructure, quotes_filled, split_top_level
from cdd_guidance.practices.source_code.call_graph import CallGraph, CallGraphEntry, parse_arrow_line
from cdd_guidance.practices.source_code.code_read_with import CodeReadWith
from cdd_guidance.practices.source_code.code_body import (
    CODE_LANGUAGES,
    JAVASCRIPT,
    PYTHON,
    TYPESCRIPT,
    BraceCall,
    CodeBody,
    CodeLanguage,
    CodeSpelling,
    InsideLines,
    WrittenBlock,
    WrittenKey,
)
from cdd_guidance.practices.source_code.import_roots import ImportRoots, module_name
from cdd_guidance.practices.source_code.script_imports import SCRIPT_SUFFIXES, STAR, ClassReference, ScriptImports, files_importing, imported_files, relative_imports_moved
from cdd_guidance.practices.source_code.script_paths import aliased, configs_not_read, path_aliases
from cdd_guidance.practices.source_code.script_prose import Prose, ScriptProse
from cdd_guidance.practices.source_code.source_text import MeasuredBody, SourceText, SpanCollaborators, SpanFailures
from cdd_guidance.practices.source_code.statement_translation import BodyTranslation, TranslatedBody
from cdd_guidance.practices.source_code.test_files import HoldsProjectTestCode, ProjectTestCode, TestFileName

__all__ = [
    "BodyTranslation",
    "BraceCall",
    "BracketStructure",
    "CODE_LANGUAGES",
    "CallGraph",
    "CallGraphEntry",
    "ClassReference",
    "CodeBody",
    "CodeReadWith",
    "CodeLanguage",
    "CodeSpelling",
    "HoldsProjectTestCode",
    "ImportRoots",
    "InsideLines",
    "JAVASCRIPT",
    "MeasuredBody",
    "PYTHON",
    "ProjectTestCode",
    "Prose",
    "SCRIPT_SUFFIXES",
    "STAR",
    "ScriptImports",
    "ScriptProse",
    "SourceText",
    "SpanCollaborators",
    "SpanFailures",
    "TYPESCRIPT",
    "TestFileName",
    "TranslatedBody",
    "WrittenBlock",
    "WrittenKey",
    "aliased",
    "configs_not_read",
    "files_importing",
    "imported_files",
    "module_name",
    "parse_arrow_line",
    "path_aliases",
    "quotes_filled",
    "relative_imports_moved",
    "split_top_level",
]
