# Models

All free tiers; spend is zero (D47). Every call goes through `src/gatekeeper/llm.py`, which pins exact model
names and refuses any model with a price (budget cap $0). **Pilot result (14 Dec 2026, G14):** agent NIM kimi-k3.1-pro
(eval only; the live demo needs a commercial API, G14), AI reviewer to be chosen in #4 (not the agent's own
model), customer simulator NIM nemotron.

| Model | Provider | Free limits | Tool calling | Where from |
|---|---|---|---|---|
| `nvidia/nemotron-3.5-lightning-30b-a3b` | NVIDIA NIM (build.nvidia.com) | 40 req/min; daily cap and token limit not shown | Works (pilot: ~6 calls per conversation, no 429 seen) | Customer simulator. Key OK 14 Dec 2026: "ready" cost 23 in / 140 out tokens, so it likely reasons before answering (slower, more tokens) |
| `gemini-3.5-flash-lite` | Google AI Studio, `gatekeeper` project, Free tier | 15 req/min, 250,000 tokens/min, **500 req/day** | Works: 95% of tool-call turns valid; needs each call's thought signature sent back | AI Studio Rate limit page, 14 Dec 2026 (his screenshot). Gemma 4 26B/31B on the paid project showed 30 RPM / 16K TPM / 14.4K RPD; free-tier Gemma numbers not seen |
| `openai/gpt-oss-120b` | Groq, free plan | 10 req/min, **100 req/day**, 8,000 tokens/min, 200,000 tokens/day | Works (95%, 1 of 3 solved); one request of 8,236 tokens got 413 once, then went through on a re-run | console.groq.com/docs/rate-limits, fetched 14 Dec 2026 |
| `moonshotai/kimi-k3.1-pro` | NVIDIA NIM, trial | No published limit; in practice 429/503 at ~1-2 req/min when busy | Works: 100% of tool-call turns valid, **2 of 3 solved** (pilot runs 7-9) | Agent candidate. Slow: 48.8 s per call on average, 17 of 36 calls needed a retry. NIM trial terms: evaluation only, not the live demo (docs/research/free-strong-models.md). **#3 practice run (15 Dec, tasks 12/15/17, k=3, no human): pass^1 0.556 (5/9), pass^3 0.000, 0 tool errors, 67,758 tokens per conversation** (`data/runs/no-human-practice.jsonl`). NIM 503s paused it several times; the resume loop needed ~4 h of wall time for 9 conversations |
| `qwen/qwen3.8-27b` | Groq, free plan | Same as above | Unverified | Insider's MODELS.md; Groq marks it "preview"; not wired |

Cerebras was dropped: it needs a card (NOTES.md, 14 Dec). Other ids this NIM key can use include
`moonshotai/kimi-k3.1-pro`, `z-ai/glm-5.3-flash`, `minimaxai/minimax-m3.1-flash`, `google/gemma-3-12b-it`;
the AI Studio key also has `gemma-4-26b-a4b-it` and `gemma-4-31b-it` (fallback simulator). Listed 14 Dec 2026.

## Notes

- `llm.py` pacing uses the per-minute numbers above (`RATE_LIMITS`); the pilot checks them against real 429s.
- Daily quotas stop a run (`DailyQuotaUsed`); the same command re-run later replays from the cache.
- pass^3 (G14) needs 3 real answers per request, so the cache key holds the trial number (0-2).
- The full eval (k=3, 3 setups, ~2,000 kimi calls) needs ~30-50 h of wall time on NIM (no daily cap; G14). With
  Gemini it would have needed ~4.1 days of its 500 req/day. The 2-day rule of D48 is replaced.
- Groq's 200,000 tokens/day is the tightest known limit: one airline conversation is many calls with the
  policy (~8k characters) and 14 tool definitions in every prompt.
- AI reviewer (G17) = `gemini-3.5-flash-lite`: practice run 15 Dec, 10 reviews, 57,558 tokens in, 20 out
  (~5,800 in per review: policy + conversation; one word out). Well inside 500 req/day.
- Gemini's free tier may use prompts to improve Google's products; only public tau2 data is sent.
