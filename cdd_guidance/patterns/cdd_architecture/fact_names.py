"""The name of each fact the CDD architecture overlay records on a node and its rules read, written once so a writer and
a reader cannot spell one differently."""

# The tools a route or a node tier calls, whether a node tier reaches cdd, extends a generated adapter, and imports a
# store of its own.
TOOL_CALLS = "tool_calls"
REACHES_CDD = "reaches_cdd"
EXTENDS_ADAPTER = "extends_adapter"
STORE_IMPORTS = "store_imports"
# An annotated toolset's MCP operations that answer an open `dict[str, Any]`.
OPEN_RESULTS = "open_results"
# A practice's document, from the working copy's root, and the `## ` sections it holds; no document when it has none.
DOCUMENT = "document"
DOCUMENT_SECTIONS = "document_sections"
# The document of the practice a practice builds on, and its `## ` sections, where a practice with none of its own
# finds its fidelities.
BASE_DOCUMENT = "base_document"
BASE_DOCUMENT_SECTIONS = "base_document_sections"
# Each [line, code] of a file outside a practice's reading, model, and formats that reads a model's text itself.
PARSER_CALLS = "parser_calls"
# Whether a file among a practice's generated files was written by hand, carrying no header of the installer's.
WRITTEN_BY_HAND = "written_by_hand"
# Each [line, code] of a base component that imports an app or a practice's presentation, which are built on it.
IMPORTS_ABOVE = "imports_above"
# Each [line, code] of a presentation or an app that reads a node, names a tool, or reads again on a timer.
NODE_LOGIC = "node_logic"
# Each [line, code] of an app that imports from a practice's generated folder.
GENERATED_IMPORTS = "generated_imports"
# Each [line, code] of an app that calls an operation on a node's generated client, keeps nodes in a field, a map, a set
# or a React state, reads again on a timer or on the window's return, or posts a route by hand.
NODE_CLIENT_CALLS = "node_client_calls"
NODE_STORES = "node_stores"
READS_AGAIN = "reads_again"
ROUTES_POSTED = "routes_posted"
# What an app's node says when the working copy has no generated model to read which types carry nodes; nothing when
# it has them.
MODELS_MISSING = "models_missing"
# Each [line, class] of a base component whose class sub-types a generated class.
GENERATED_SUB_TYPES = "generated_sub_types"
# Where a TypeScript file outside the apps belongs, said to the person, when it sits outside its package's web package.
MISPLACED = "misplaced"
