// The site's one way to its data, read once, at build time. Result rows: from Supabase's setup_results (the rows
// gatekeeper.final writes), or, with GATEKEEPER_PRACTICE=1, from the practice rows gatekeeper.export_traces writes.
// Traces: the files gatekeeper.export_traces writes to web/data/traces.
import { readFile } from "node:fs/promises";
import path from "node:path";

import type { Trace, TraceIndex } from "./replay.ts";

export const SETUPS = ["no human", "review only money actions", "review every write action", "AI reviewer"] as const;
export type ReviewSetup = (typeof SETUPS)[number];

// gatekeeper.final.SetupResult's number fields.
const NUMBER_FIELDS = [
  "tasks",
  "k",
  "conversations",
  "pass_1",
  "pass_1_low",
  "pass_1_high",
  "pass_k",
  "pass_k_low",
  "pass_k_high",
  "tool_accuracy",
  "human_load",
  "mistakes_stopped",
  "mistakes_let_through",
  "correct_actions_denied",
  "escalation_rate",
  "tokens_per_conversation",
  "cost_usd_per_conversation",
  "seconds_per_conversation",
] as const;

export type SetupResult = { setup: ReviewSetup } & Record<(typeof NUMBER_FIELDS)[number], number>;

export const PRACTICE = process.env.GATEKEEPER_PRACTICE === "1";

/** Checks the rows at the edge: exactly one per setup, every field a number. Returns them in SETUPS order. */
export function parseRows(data: unknown): SetupResult[] {
  if (!Array.isArray(data) || data.length !== SETUPS.length) {
    throw new Error(`Expected ${SETUPS.length} result rows, got ${JSON.stringify(data).slice(0, 200)}`);
  }
  return SETUPS.map((setup) => {
    const row: unknown = data.find((candidate) => candidate?.setup === setup);
    if (typeof row !== "object" || row === null) throw new Error(`No result row for setup "${setup}"`);
    for (const field of NUMBER_FIELDS) {
      if (typeof (row as Record<string, unknown>)[field] !== "number") {
        throw new Error(`Result row "${setup}": ${field} is not a number`);
      }
    }
    return row as SetupResult;
  });
}

export async function getResults(): Promise<SetupResult[]> {
  if (PRACTICE) {
    const file = path.join(process.cwd(), "data", "practice-results.json");
    return parseRows(JSON.parse(await readFile(file, "utf8")));
  }
  const url = process.env.SUPABASE_URL;
  const key = process.env.SUPABASE_ANON_KEY;
  if (!url || !key) {
    throw new Error("Set SUPABASE_URL and SUPABASE_ANON_KEY, or GATEKEEPER_PRACTICE=1 to build with practice data.");
  }
  const response = await fetch(`${url}/rest/v1/setup_results?select=*`, {
    headers: { apikey: key, Authorization: `Bearer ${key}` },
  });
  if (!response.ok) throw new Error(`Supabase setup_results: HTTP ${response.status}`);
  return parseRows(await response.json());
}

const TRACES = path.join(process.cwd(), "data", "traces");

/** The trace index. Practice traces only build with GATEKEEPER_PRACTICE=1, and final ones only without it. */
export async function getTraceIndex(): Promise<TraceIndex> {
  const index: TraceIndex = JSON.parse(await readFile(path.join(TRACES, "index.json"), "utf8"));
  if (index.practice !== PRACTICE) {
    throw new Error(`web/data/traces holds ${index.practice ? "practice" : "final"} traces; rerun export_traces.`);
  }
  return index;
}

export async function getTrace(id: string): Promise<Trace> {
  return JSON.parse(await readFile(path.join(TRACES, `${id}.json`), "utf8"));
}
