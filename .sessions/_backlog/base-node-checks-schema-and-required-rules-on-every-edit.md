# Base node checks schema and required rules on every edit

The person, 2026-12-15: "if we did this right you would validate all crud actions through the schema first in the base node, then required rules, then perform the action, then return any violations".

One order for every create, update, remove, move, rename and link of any node in any practice, in the base node (harness/graph/persistent_node.py), with no per-practice code:
1. Check the action against the practice's model/schema.yaml: the kind may hold that child, the relationship is declared, its target kind is allowed, and the field it is written at exists.
2. Run the rules the schema marks as required for that kind, on the result the action would leave, and refuse the action when one fails.
3. Perform the action and write its files.
4. Return the other violations the edited nodes now have, in the tool's answer.

What happens today, on main at ee53a5f14: PersistentNode checks some schema facts before writing. Those are the types a kind may add, the move targets, the editable fields, and the relationship targets (lines ~548-566, 756, 794, 942-946). It runs no rules and returns no violations: rules run later, in the check of changed files or the whole check. The schemas have no "required rule" mark; required-ness lives in rule prose (e.g. stories schema.yaml lines 155, 169, 195).

Builds on the current cards that make the schema say where each link is written (0b14034d3d3b and 553fc9c6c837).
