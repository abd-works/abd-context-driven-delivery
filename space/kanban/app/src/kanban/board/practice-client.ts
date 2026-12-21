import type { BoardFidelityData, BoardPracticeData } from '../../../../web/generated/board'

// A practice as the board shows it: its name and colour, and its fidelities, which Python sends each with its practice,
// so the page finds a fidelity's practice without taking the slug apart. Its guidance text is read through its help.
export class PracticeClient {
  constructor(
    private readonly shown: BoardPracticeData,
    private readonly fidelities: BoardFidelityData[],
  ) {}

  get key(): string {
    return this.shown.practice.key
  }

  get name(): string {
    return this.shown.short_name
  }

  get color(): string {
    return this.shown.colour
  }

  has(slug: string): boolean {
    return this.fidelities.some(shown => shown.fidelity.slug === slug)
  }
}
