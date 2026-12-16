# description.new_context writes context without importing it

Level 5, from card 8407562ace23 (2d76b0360). description.new_context wrote a `with context(...)` block in harness/graph/links_some_types_write_spec.py without adding `context` to the file's mamba import, so the spec failed to import until the robot added it by hand. The tool should add the import when the file lacks it.
