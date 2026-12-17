import type { ReviewSetup, SetupResult } from "./data.ts";

export const REVIEW_ALL: ReviewSetup = "review every write action";
export const MONEY_ONLY: ReviewSetup = "review only money actions";

export function row(rows: SetupResult[], setup: ReviewSetup): SetupResult {
  const found = rows.find((candidate) => candidate.setup === setup);
  if (!found) throw new Error(`No result row for setup "${setup}"`);
  return found;
}

/**
 * The first rule, fixed before the final run's results were seen (slice-06 plan): among setups whose pass^k is not
 * below the 95% interval's lower bound of reviewing every write action, the one with the fewest human clicks; a tie
 * goes to the higher pass^k. It picked "no human", which let mistakes through, so recommend() replaced it
 * (slice-06b); the site still shows what it picked.
 */
export function recommendBeforeResults(rows: SetupResult[]): SetupResult {
  const floor = row(rows, REVIEW_ALL).pass_k_low;
  const qualifying = rows.filter((candidate) => candidate.pass_k >= floor);
  return qualifying.sort((a, b) => a.human_load - b.human_load || b.pass_k - a.pass_k)[0];
}

/**
 * The recommended setup, by the rule changed after the results (slice-06b): the first rule, among setups that let no
 * mistake through. The ideal reviewer of every write denies every mistake, so that setup always qualifies.
 */
export function recommend(rows: SetupResult[]): SetupResult {
  const leaked = row(rows, REVIEW_ALL).mistakes_let_through;
  if (leaked > 0) throw new Error(`"${REVIEW_ALL}" let ${leaked} mistakes through; its ideal reviewer should deny all`);
  return recommendBeforeResults(rows.filter((candidate) => candidate.mistakes_let_through === 0));
}

/** Why the rule changed, for Results and Report; null when the first rule picks the same setup. */
export function ruleChangeNote(rows: SetupResult[]): string | null {
  const beforeResultsPick = recommendBeforeResults(rows);
  if (beforeResultsPick === recommend(rows)) return null;
  const leaked = beforeResultsPick.mistakes_let_through;
  return (
    `The rule fixed before the results had no condition on mistakes and picked ${beforeResultsPick.setup}, which let ` +
    `${leaked} mistakes through. A rule that lets ${leaked} mistakes through cannot be defended for a support desk, ` +
    "so the condition was added after the results."
  );
}

/** Shown after the money-only numbers when that setup stopped nothing. */
export const NO_MONEY_MISTAKES = "none of the agent’s mistakes involved money";
