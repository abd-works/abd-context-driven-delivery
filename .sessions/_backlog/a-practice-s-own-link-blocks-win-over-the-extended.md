# A practice's own link blocks win over the extended

From the review of card b07003d2abfb (f59c1b32e). WrittenBlocks.of puts a practice's own written: blocks over those of the practice it extends (DDD over Clean Engineering), but no spec proves an override wins where both declare one relation; no such overlap exists today. Also the extension is reached two ways, KindSchema.extending (class folders in the method order) and WrittenBlocks.of_practice (working_set.extended), which agree now but could drift: make it one. Level 5.
