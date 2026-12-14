# Free or near-free strong models for the tau2 airline run

Checked 14 Dec 2026. Workload: ~2,000-2,500 agent calls, ~13-15M input tokens (mostly a repeated
system prompt + 14 tools), low output, OpenAI-compatible tool calling, over ~5 days, plus a small live demo.
Not counted below: tau2's **user simulator** also makes model calls, so the real total is higher.

Rules used: every number was read on the official page linked. "unverified" means seen only on a
forum, aggregator or third-party blog. Rs/$ conversions assume Rs 90 per $1 (assumption, not checked).

## Options

| Option | Models | What you get | Eligibility | Card? | Limits | Tool calling? | Eval/benchmark use allowed? | Source (checked 14 Dec 2026) | Conf. |
|---|---|---|---|---|---|---|---|---|---|
| **NVIDIA API catalog (build.nvidia.com)** | kimi-k3.1-pro, glm-5.3-flash, minimax-m3.1-flash, many others | Free hosted endpoints "for prototyping" (Developer Program) | Anyone with an NVIDIA Developer account | No (unverified) | Official: limits "vary per model", not published; credits "may" be deducted. 40 RPM stated by an NVIDIA forum moderator (forum, not docs). Whether credits still run out: unverified, check your account page | Yes, `tools` param on kimi-k3.1-pro API reference | Yes for "internal testing and evaluation purposes, not in production" (Trial ToS 1.4). Sec 4.2 forbids making Generated Content "available to others", so **not for the public live demo**. Sec 3.3: prompts/outputs may be used to improve NVIDIA products | docs.api.nvidia.com/nim/docs/product; assets.ngc.nvidia.com/products/api-catalog/legal/NVIDIA%20API%20Trial%20Terms%20of%20Service.pdf (v. 19 Sep 2025); build.nvidia.com/moonshotai/kimi-k3_1-pro/apireference; forums.developer.nvidia.com/t/368420 | High on terms, Med on limits |
| **Sarvam AI (India)** | sarvam-105b (128K ctx); also GLM-5.3 Flash, GLM-5.3, Kimi K3.1 Pro, Qwen 3.8 27B, DeepSeek V4.1 Flash (paid) | Rs 100 free credit per verified user, never expires | Verified user (verification method not checked) | Unverified | sarvam-105b: 60 req/min. Price Rs 10 in / **Rs 0.25 cached in** / Rs 25 out per 1M, "introductory pricing through the end of 2026" | Yes (`tools`, `tool_choice`, chat completions) | Commercial paid API; ToS not read (unverified) | docs.sarvam.ai/api-reference-docs/getting-started/pricing; docs.sarvam.ai/api/token-factory/models/sarvam-105b.md (self-reported "68.3 on Tau2 (avg.)") | High on price, Med on fit |
| DeepSeek official API | deepseek-v4-pro, deepseek-flash (V4.1) | Paid, very cheap; free credit not mentioned | Anyone | Prepaid top-up; minimum and Indian payment methods unverified | Off-peak per 1M: Pro $0.022 cache hit / $0.66 miss / $1.98 out; Flash $0.003 / $0.15 / $0.60. Peak hours cost double | Yes ("tool calls") | Normal paid API; ToS not read | api-docs.deepseek.com/quick_start/pricing | High on price |
| OpenRouter free models | GLM 5.3 :free, Nemotron 3 Ultra :free, Gemma 4 31B :free, others with tools | Free `:free` endpoints | Anyone | Only for top-up | 20 RPM; 50 req/day if under 10 credits bought, **1,000 req/day once 10 credits bought** (one-time, all-time) | Yes (filtered list by `tools`) | Not checked; free providers may train on prompts (separate free-model data setting) | openrouter.ai/docs/api/reference/limits; openrouter.ai/models?max_price=0&supported_parameters=tools | High |
| Google AI Studio free tier | Free tier: Gemini 4 Hydrogen, 3.8 Flash, 3.6 Flash, Flash-Lite models. No free tier: Gemini 4 Carbon, 4 Neon, 3.1 Pro Preview | Free tier per model | Any active project | No | Per-model RPD **not published in docs**; only visible in your AI Studio rate-limit page. Tier 1 needs $5 prepay | Yes | Free tier: content "used to improve our products" = Yes | aistudio.google.com/docs/pricing; aistudio.google.com/docs/rate-limits | High |
| Google Cloud free trial | Vertex AI | $300, 90 days | New Google Cloud customers | Yes | Credit "can't pay for Gemini platform services" for sign-ups on/after 16 Nov 2026, nor AI Studio, nor partner models as managed API | n/a | n/a | docs.cloud.google.com/free/docs/free-cloud-features | High: **useless for this** |
| Azure free account | Azure OpenAI / Foundry | $200, 30 days | New customers | Yes (non-prepaid card, temporary $1 hold) | Free-trial LLM quota reportedly 0 until pay-as-you-go (community answer, unverified) | n/a | n/a | azure.microsoft.com/en-us/pricing/purchase-options/azure-account | Med |
| Azure for Students | Azure services | $100 | **Needs academic email (active student)** | No | - | - | - | azure.microsoft.com/en-us/pricing/free-services | High: not eligible |
| AWS Free plan | Amazon Bedrock | $100 + up to $100 earned, 6 months | New customers | "Not required for most new customers" | Bedrock "available on both plans"; whether credits cover third-party/marketplace models: unverified | Bedrock Converse supports tools (not checked) | Not checked | aws.amazon.com/free; aws.amazon.com/free/free-tier-faqs | Med |
| GitHub Models / Student Pack | - | **GitHub Models retired 30 Jul 2026**; Student Pack needs active student status | - | - | - | - | - | docs.github.com/en/github-models/use-github-models/prototyping-with-ai-models | High: dead |
| Cerebras | gpt-oss-120b, qwen-3.8-27b, inkling-2-small | $5 trial credit, expires in 30 days | Anyone | Unverified | gpt-oss-120b: 5 RPM, 1M TPD. qwen-3.8-27b: 300 RPM, no daily cap while credit lasts | Not checked | Not checked | inference-docs.cerebras.ai/support/rate-limits | High on limits |
| Groq free | gpt-oss-120b, qwen3.8-27b | Free plan | Anyone | No | 10 RPM, 100 RPD, 200K tokens/day: 15M tokens would take ~75 days | - | - | console.groq.com/docs/rate-limits | High: too small |
| SambaNova free | gpt-oss-120b, gemma-4-31B-it | Free tier (no card) | Anyone | No (card = paid Developer tier) | 20 RPM, 20 RPD, 200K TPD | - | - | docs.sambanova.ai/docs/en/models/rate-limits | High: too small |
| Cohere trial key | Command models | Free trial key | Anyone | No | 20 RPM chat, 1,000 calls/month; not for production | - | - | docs.cohere.com/docs/rate-limits | High: too small |
| Mistral | - | Free mode has "no API usage" | - | - | - | - | - | docs.mistral.ai/deployment/ai-studio/tier | High: none |
| Together AI | many open models | No free trial; first purchase min $15 | - | Yes | - | - | - | docs.together.ai/docs/billing-credits | High: over budget-ish |
| OpenAI Researcher Access | OpenAI models | Up to $1,000, 12 months | **Needs academic/research-org affiliation** | - | - | - | - | help.openai.com/en/articles/10139500 | High: not eligible |
| Gemini Academic Program | Gemini | Credits + higher limits | **Faculty/researchers at an academic institution only** | - | - | - | - | aistudio.google.com/docs/gemini-for-research | High: not eligible |
| Anthropic AI for Science | Claude | API credits | Academic/nonprofit researchers (page not opened, search snippet only) | - | - | - | - | support.claude.com/en/articles/11199177 | Low: likely not eligible |

## Ranked top 3 for this workload

1. **NVIDIA NIM, kimi-k3.1-pro (or glm-5.3-flash) for the measured eval run. Expected cost: Rs 0.**
   Key already works, has strong open models, tool calling, and the Trial ToS explicitly allows "internal
   testing and evaluation". At 40 RPM (forum figure) 2,500 calls need about 1 hour of request budget, so
   5 days is plenty even with retries. Before the full run, check on build.nvidia.com whether your
   account shows a credit balance that drops per call (unverified either way). Do **not** use NIM for the
   public live demo (ToS 4.2, and production use needs a paid subscription). Prompts may be used by NVIDIA
   (3.3); fine here, since tau2 data is public.
2. **Sarvam sarvam-105b for the live demo (and backup eval). Expected cost: about Rs 0-70 net.**
   Estimate: 15M input with ~80% cache hits = 12M x Rs 0.25 + 3M x Rs 10 + ~0.75M output x Rs 25 = about
   Rs 52; with zero caching about Rs 170. The Rs 100 free credit covers most or all of it. It is a normal
   paid API, so a public demo is not a trial-terms problem (ToS still to read). Self-reported Tau2 68.3.
   Catch: the price is "introductory through the end of 2026", so a run after 31 Dec may cost more.
3. **DeepSeek official API, deepseek-v4-pro (off-peak). Expected cost: about Rs 300-600.**
   Estimate at Rs 90/$: 85% cache hits = 12.75M x $0.022 + 2.25M x $0.66 + 0.75M out x $1.98 = about
   $3.3 (Rs 300); 50% hits = about $6.6 (Rs 600). Run off-peak (peak 01:00-04:00 and 06:00-10:00 UTC,
   Mon-Fri, is double). Fallback if 1 and 2 fail on quality. Alternative: a one-time $10 OpenRouter top-up
   (about Rs 900) unlocks 1,000 req/day on GLM 5.3 :free at 20 RPM, but free endpoints may be slow or busy.

Before any spend: ask Shreyas. Option 1 needs no money; option 2 needs Sarvam sign-up and verification.

## Leads not confirmed

- build.nvidia.com is now "unlimited, only 40 RPM, no credit deduction" (forum users, 2026). Official
  docs only say limits vary and credits may apply.
- NVIDIA sign-up gives 1,000 credits, +4,000 with a business email (old FAQ / search snippets).
- Fireworks dropped its $1 sign-up credit in Oct 2026 (third-party tracker).
- DeepInfra $5 sign-up credit, 90 days; DeepInfra DeepStart startup credits (aggregators).
- Hyperbolic $1 + $1 after phone verification (aggregators).
- Chutes has no free tier; plans from $3/month for 300 req/day (third-party blog).
- SambaNova $5 sign-up credit, 30 days, no card (aggregators; official rate-limit page does not say).
- Azure free trial subscriptions have 0 Azure OpenAI quota (Microsoft Q&A, community answer, not staff).
- Sarvam startup programme (Rs 10 Cr pool) is for startups, not individuals (news articles).
