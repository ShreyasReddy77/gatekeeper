import type { ReviewSetup, SetupResult } from "./data.ts";

export const REVIEW_ALL: ReviewSetup = "review every write action";

function row(rows: SetupResult[], setup: ReviewSetup): SetupResult {
  const found = rows.find((candidate) => candidate.setup === setup);
  if (!found) throw new Error(`No result row for setup "${setup}"`);
  return found;
}

/**
 * The recommended setup, by a rule fixed before the final run's results were seen (slice-06 plan): among setups whose
 * pass^k is not below the 95% interval's lower bound of reviewing every write action, the one with the fewest human
 * clicks; a tie goes to the higher pass^k. Reviewing every write always qualifies, so there is always an answer.
 */
export function recommend(rows: SetupResult[]): SetupResult {
  const floor = row(rows, REVIEW_ALL).pass_k_low;
  const qualifying = rows.filter((candidate) => candidate.pass_k >= floor);
  return qualifying.sort((a, b) => a.human_load - b.human_load || b.pass_k - a.pass_k)[0];
}

export type Hero = { kind: "fewer clicks"; value: number } | { kind: "reliability"; value: number };

/** The Home page's one number: how many fewer human clicks the recommended setup needs than reviewing every write,
 * or, when reviewing every write is the recommendation, its pass^k. */
export function hero(rows: SetupResult[]): Hero {
  const best = recommend(rows);
  if (best.setup === REVIEW_ALL) return { kind: "reliability", value: best.pass_k };
  return { kind: "fewer clicks", value: 1 - best.human_load / row(rows, REVIEW_ALL).human_load };
}
