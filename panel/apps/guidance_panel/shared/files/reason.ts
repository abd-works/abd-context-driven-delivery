// What a failure says of itself: an error's message, or anything else thrown, as text.
export const reasonOf = (failure: unknown): string => (failure instanceof Error ? failure.message : String(failure))
