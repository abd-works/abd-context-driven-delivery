// The connectors a person chose in a graph view, as the graph's filter takes them; none chosen narrows nothing.
export function connectorFilter(connectors: string[]): Record<string, string[]> {
  return connectors.length ? { relationships: connectors } : {};
}
