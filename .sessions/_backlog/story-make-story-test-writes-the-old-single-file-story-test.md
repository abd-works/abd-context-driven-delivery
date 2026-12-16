# story.make_story_test writes the old single-file story test

From card 220b5d5898d2 (Panel, 73f269c61). On open-violations-window, story.make_story_test wrote an old-style story test with every scenario failing, not the shared-plus-tier files (*.story.shared.py, *.story.domain.spec.py) the area uses. The robot deleted it and wrote the tier test by hand.
