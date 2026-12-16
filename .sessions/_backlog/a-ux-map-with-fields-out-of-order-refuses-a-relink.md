# A UX map with fields out of order refuses a relink

From card cc66f0fcb3bc (386cc39dd). Level 5: a UX map whose JSON fields are not in the order the adapter writes them refuses a relink edit with OwnLinesNotWritten, because the render it compares against does not match the file. Only hand-written fixtures hit this. Reproduce: put domain_terms before shows in a screen record, then relink it.
