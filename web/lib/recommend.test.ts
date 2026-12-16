import assert from "node:assert/strict";
import { test } from "node:test";

import { SETUPS, type ReviewSetup, type SetupResult } from "./data.ts";
import { hero, recommend } from "./recommend.ts";

type Measured = { pass_k: number; pass_k_low: number; human_load: number };

function rows(measured: Record<ReviewSetup, Measured>): SetupResult[] {
  return SETUPS.map((setup) => {
    const zero = Object.fromEntries(["tasks", "k", "conversations", "pass_1", "pass_1_low", "pass_1_high", "pass_k_high", "tool_accuracy", "mistakes_stopped", "mistakes_let_through", "correct_actions_denied", "escalation_rate", "tokens_per_conversation", "cost_usd_per_conversation", "seconds_per_conversation"].map((field) => [field, 0]));
    return { ...zero, setup, ...measured[setup] } as SetupResult;
  });
}

const reviewAll = { pass_k: 0.6, pass_k_low: 0.4, human_load: 2 };

test("recommends the fewest human clicks among setups within review-all's interval", () => {
  const results = rows({
    "no human": { pass_k: 0.45, pass_k_low: 0.25, human_load: 0 },
    "review only money actions": { pass_k: 0.55, pass_k_low: 0.35, human_load: 0.5 },
    "review every write action": reviewAll,
    "AI reviewer": { pass_k: 0.5, pass_k_low: 0.3, human_load: 0.5 },
  });

  assert.equal(recommend(results).setup, "no human");
  assert.deepEqual(hero(results), { kind: "fewer clicks", value: 1 });
});

test("a setup below review-all's interval is not recommended, however few clicks it needs; ties go to higher pass^k", () => {
  const results = rows({
    "no human": { pass_k: 0.3, pass_k_low: 0.1, human_load: 0 },
    "review only money actions": { pass_k: 0.45, pass_k_low: 0.25, human_load: 0.5 },
    "review every write action": reviewAll,
    "AI reviewer": { pass_k: 0.55, pass_k_low: 0.35, human_load: 0.5 },
  });

  assert.equal(recommend(results).setup, "AI reviewer");
  assert.deepEqual(hero(results), { kind: "fewer clicks", value: 0.75 });
});

test("when only review-all qualifies, the hero number is its reliability", () => {
  const below = { pass_k: 0.2, pass_k_low: 0.1, human_load: 0 };
  const results = rows({
    "no human": below,
    "review only money actions": below,
    "review every write action": reviewAll,
    "AI reviewer": below,
  });

  assert.deepEqual(hero(results), { kind: "reliability", value: 0.6 });
});
