/** 0.4567 -> "46%". Every rate in setup_results is a 0-1 fraction. */
export function pct(fraction: number, digits = 0): string {
  return `${(fraction * 100).toFixed(digits)}%`;
}

/** human_load is human clicks per conversation; the site shows clicks per 100 conversations. */
export function clicksPer100(humanLoad: number): string {
  return (humanLoad * 100).toFixed(0);
}
