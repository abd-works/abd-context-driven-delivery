# Change Log budget counts the edit line's kept text

Near miss (16% over), failing before card 4a59321f0013 too. harness/graph/story_map_budgets_heavy_spec.py "should keep each change in the Change Log within its budget": 173,302 bytes against 150,000. The over-size line is an edit line that keeps the story map's text from before the edit, which 4ae3fe97a and 72ae2cfbd (card 8821c7a75dd6) started keeping. Decide whether the budget counts edit lines or only change lines, or keep less text on the edit line. Budget not raised.
