# Two sub-epic bars of one name may stop a story map draw

From Mover's card bc3891711224 (79d9c32ae): two sub-epic bars with the same name under one epic would likely fail the whiteboard draw the same way, on the sub-epic id ("The board already holds an element ..."). No board here holds that case. DiagramStoryMap._place_stories, cdd_guidance/practices/stories/model/diagram_story_map.py about line 438.
