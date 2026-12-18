// Keys pressed one after another, as VS Code's and Cursor's keybindings.json write a chord: `ctrl+m ctrl+0`.
export class ChordPresses {
  private first = ''

  // Whether event ends the chord key: its last part, pressed right after the parts before it. Any other press starts
  // again.
  ends(key: string, event: Pick<KeyboardEvent, 'key' | 'ctrlKey' | 'metaKey' | 'shiftKey' | 'altKey'>): boolean {
    const parts = key.trim().toLowerCase().split(/\s+/)
    const pressed = partOf(event)
    if (!parts[0]) return false
    if (parts.length === 1) return pressed === parts[0]
    if (this.first === parts[0] && pressed === parts[1]) {
      this.first = ''
      return true
    }
    this.first = pressed
    return false
  }
}

// A press as a part of a key is written: its modifiers, then the key, as `ctrl+m`; cmd on a Mac is ctrl, as Monaco reads it.
function partOf(event: Pick<KeyboardEvent, 'key' | 'ctrlKey' | 'metaKey' | 'shiftKey' | 'altKey'>): string {
  const mods = [event.ctrlKey || event.metaKey ? 'ctrl' : '', event.shiftKey ? 'shift' : '', event.altKey ? 'alt' : ''].filter(Boolean)
  return [...mods, event.key.toLowerCase()].join('+')
}
