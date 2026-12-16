# Each increment looks for its story map on every tree read

From the review of card 8b9213ee7496 (297bf1559): Increment.file_named_by_tools (cdd_guidance/practices/stories/model/story_map.py line 1660) calls StoryMapFiles(...).nearest() and from_graph_node for every increment in every explorer tree answer, which may search the disk, and since each Knowledge Graph edit reads the trees again, on every edit. Not measured. Fix: keep each increment's story map once per read. Parked with the other speed work.
