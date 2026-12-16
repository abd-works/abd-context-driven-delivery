# Removed scenario still drawn once per story test holding it

From card adc1cbb9b211 (Graph clean-up, f530bfe74). A scenario removal writes only the story-test languages the session chose; with only Python chosen, the Knowledge Graph tree draws the removed scenario once for each other-language story test that still holds it. It matches the files but confuses the reader. Also: renaming an epic, story or step leaves other-language story tests behind with no code_left message (the person decided only about scenarios).
