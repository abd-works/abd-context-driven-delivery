// What a failure says of itself: an error's message, or anything else thrown, as text.
export const reasonOf = (failure: unknown): string => (failure instanceof Error ? failure.message : String(failure))

// What a cdd answer that is no result says: its own text, the error it names, or the whole answer as JSON.
export const saidBy = (answer: unknown): string => {
  if (typeof answer === 'string') return answer
  const error = (answer as { error?: unknown } | null)?.error
  return error !== undefined ? String(error) : JSON.stringify(answer)
}

// The list a tool answered: none is an empty list, and anything else, such as the text or error a server lane answers
// for a call it cannot run, is that tool's failure, so the page shows it rather than drawing it as a list.
export function listAnswered<Item>(tool: string, answer: unknown): Item[] {
  if (answer === null || answer === undefined) return []
  if (Array.isArray(answer)) return answer as Item[]
  throw new Error(`${tool} answered no list: ${saidBy(answer)}`)
}
