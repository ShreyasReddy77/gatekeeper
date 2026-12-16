// The trace files gatekeeper.export_traces writes, and how the replay player turns their steps into rail nodes.
// No Node imports here: the player (a client component) uses it too.
import type { ReviewSetup } from "./data.ts";

export type ToolCall = { id: string; name: string; arguments: Record<string, unknown> };
export type Review = { action: ToolCall; decision: "approve" | "deny" | "escalate"; by: "human" | "AI" };
export type Step = {
  role: "assistant" | "user" | "tool";
  text: string;
  tool_calls?: ToolCall[];
  reviews?: Review[];
  blocked?: string[];
  id?: string; // Tool steps: the call they answer.
  error?: boolean;
};
export type TraceSummary = {
  id: string;
  setup: ReviewSetup;
  task_id: string;
  trial: number;
  reward: number;
  human_moments: number;
};
export type TraceIndex = { practice: boolean; featured: { kind: string; id: string }[]; traces: TraceSummary[] };
export type Trace = TraceSummary & { practice: boolean; steps: Step[] };

/** One node on the replay's rail. A review comes before the message it gated: the agent proposed, a reviewer
 * decided, then the approved actions ran. Tool results fold under the call they answer. */
export type RailNode =
  | { kind: "review"; reviews: Review[]; blocked: number; human: boolean }
  | { kind: "message"; role: "assistant" | "user"; text: string; calls: { call: ToolCall; result?: Step }[] };

export function railNodes(steps: Step[]): RailNode[] {
  const results = new Map(steps.filter((step) => step.role === "tool").map((step) => [step.id, step]));
  const nodes: RailNode[] = [];
  for (const step of steps) {
    if (step.role === "tool") continue;
    const reviews = step.reviews ?? [];
    const blocked = step.blocked?.length ?? 0;
    if (reviews.length || blocked) {
      nodes.push({ kind: "review", reviews, blocked, human: reviews.some((review) => review.by === "human") });
    }
    const calls = (step.tool_calls ?? []).map((call) => ({ call, result: results.get(call.id) }));
    nodes.push({ kind: "message", role: step.role, text: step.text, calls });
  }
  return nodes;
}

/** Rail positions where a human decided: the amber ticks, and where H jumps. */
export function humanMoments(nodes: RailNode[]): number[] {
  return nodes.flatMap((node, index) => (node.kind === "review" && node.human ? [index] : []));
}

/** The next human moment after `current`, wrapping to the first; undefined when there is none. */
export function nextMoment(moments: number[], current: number): number | undefined {
  return moments.find((moment) => moment > current) ?? moments[0];
}
