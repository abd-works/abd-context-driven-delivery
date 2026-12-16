# Top-level + uses the first story map; looked up 3x per tree

From the review of card 38fd22cd4daa: StoriesReading.explorer_creations calls StoryMapFiles.nearest() on every answer (root, Story Map area, Increments area), three disk walks per tree, and with several story maps in one folder always picks the first by name (cdd_guidance/practices/stories/model/story_map_files.py line 146). Cache it once per tree answer and decide which map a folder with several offers.
