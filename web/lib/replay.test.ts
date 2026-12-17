import assert from "node:assert/strict";
import { test } from "node:test";

import { humanMoments, nextMoment, railNodes, type Step } from "./replay.ts";

const bags = { id: "b1", name: "update_reservation_baggages", arguments: { total: 2 } };
const denied = { id: "b0", name: "update_reservation_baggages", arguments: { total: 3 } };

const steps: Step[] = [
  { role: "user", text: "Please add 2 bags." },
  {
    role: "assistant",
    text: "",
    tool_calls: [bags],
    reviews: [
      { action: denied, decision: "deny", by: "human" },
      { action: bags, decision: "approve", by: "human" },
    ],
  },
  { role: "tool", id: "b1", text: "done", error: false },
  { role: "assistant", text: "Your bags are added.", blocked: ["x"] },
];

test("a review becomes its own node before the message it gated, and tool results fold under their call", () => {
  const nodes = railNodes(steps);
  assert.deepEqual(
    nodes.map((node) => node.kind),
    ["message", "review", "message", "review", "message"],
  );
  assert.equal(nodes[1].kind === "review" && nodes[1].reviews.length, 2);
  assert.equal(nodes[2].kind === "message" && nodes[2].calls[0].result?.text, "done");
  // A policy block alone is a review node, but no human acted there.
  assert.deepEqual(nodes[3], { kind: "review", reviews: [], blocked: 1, human: false });
  assert.deepEqual(humanMoments(nodes), [1]);
});

test("H jumps to the next human moment and wraps to the first", () => {
  assert.equal(nextMoment([2, 5], 0), 2);
  assert.equal(nextMoment([2, 5], 2), 5);
  assert.equal(nextMoment([2, 5], 5), 2);
  assert.equal(nextMoment([], 0), undefined);
});
