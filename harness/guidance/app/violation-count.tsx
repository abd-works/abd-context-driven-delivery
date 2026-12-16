// How many violations a count names, as a person says it: "1 violation", "3 violations".
export const violationsSaid = (count: number): string => `${count} ${count === 1 ? 'violation' : 'violations'}`;

// One count of violations, the one look every count wears across the interface, in the Knowledge Graph's tree, the
// File Explorer's graph list, each practice's chip and each collection of rules (the person, 2026-12-16: "stay
// consistent with branding guidelines and across interface"): the number a person sees, in the error colour while it
// is more than none, and the words a screen reader reads in its place. Its look is the page's stylesheet's alone
// (.violation-count in guidance-page.css), from the brand's tokens.
export function ViolationCount({ count, title, testId }: { count: number; title?: string; testId?: string }) {
  return (
    <span className={count ? 'violation-count has-violations' : 'violation-count'} title={title} data-testid={testId}>
      <span aria-hidden="true">{count}</span>
      <span className="visually-hidden">{violationsSaid(count)}</span>
    </span>
  );
}
