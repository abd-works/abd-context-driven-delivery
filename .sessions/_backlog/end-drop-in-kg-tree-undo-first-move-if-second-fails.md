# End drop in KG tree: undo first move if second fails

From Mover's card 85ef451324b4 (6dd402631): a drop at the end of a list is two moves; when the second fails, nothing undoes the first, so the entry is left one place off (the error now says where). Also the drop line may flicker in Safari and Firefox. Level 5: rare, and the error says what happened. Code: space/guidance_panel/app/knowledge-graph/graph/node-graph-view.tsx movedBackBefore.
