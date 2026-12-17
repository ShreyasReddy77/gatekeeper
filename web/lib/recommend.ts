import type { ReviewSetup, SetupResult } from "./data.ts";

export const REVIEW_ALL: ReviewSetup = "review every write action";

function row(rows: SetupResult[], setup: ReviewSetup): SetupResult {
  const found = rows.find((candidate) => candidate.setup === setup);
  if (!found) throw new Error(`No result row for setup "${setup}"`);
  return found;
}

/**
 * The first rule, fixed before the final run's results were seen (slice-06 plan): among setups whose pass^k is not
 * below the 95% interval's lower bound of reviewing every write action, the one with the fewest human clicks; a tie
 * goes to the higher pass^k. It picked "no human", which let 14 wrong actions through, so recommend() replaced it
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
  return recommendBeforeResults(rows.filter((candidate) => candidate.mistakes_let_through === 0));
}
