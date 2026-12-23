# Offline evaluation report

- Benchmark: 10 analytical questions over the seeded demo database (~2.5k orders, deterministic RNG).
- Planner: deterministic mock LLM (`LLM_PROVIDER=mock`). Re-run with a live provider (anthropic/openai) for your own latency/quality numbers.

## Baseline pass (no fault injection)

- Success rate: **100%** (10/10)
- Retries needed: **0**
- Average duration: **278 ms** per question

## Fault-injection pass (first aggregation deliberately malformed)

- Malformed pipelines blocked by the guard: **10**
- Success rate after self-correction: **100%**
- Retries needed: **10**

| # | Question | Pass | Guard blocked | Retries | Duration (ms) |
|---|----------|------|---------------|---------|---------------|
| 1 | What was our total completed revenue in 2025? | ✅ | 1 | 1 | 250 |
| 2 | What was our total completed revenue in 2026? | ✅ | 1 | 1 | 254 |
| 3 | Which product category generated the most revenue? | ✅ | 1 | 1 | 427 |
| 4 | Show revenue by category | ✅ | 1 | 1 | 411 |
| 5 | Which city placed the most orders? | ✅ | 1 | 1 | 255 |
| 6 | What is the average order value by channel? | ✅ | 1 | 1 | 241 |
| 7 | What are the top 5 products by revenue? | ✅ | 1 | 1 | 452 |
| 8 | How many orders are there by status? | ✅ | 1 | 1 | 193 |
| 9 | How did orders trend per month in 2026? | ✅ | 1 | 1 | 241 |
| 10 | How many customers do we have in each segment? | ✅ | 1 | 1 | 8 |

## Interpretation

The baseline pass measures the happy path: correct answers with zero retries.
The fault-injection pass simulates an LLM that sometimes writes unsafe or broken pipelines. Every injected violation must be **rejected by the pipeline guard before reaching MongoDB**, fed back to the planner as a structured error, and corrected on the next attempt - i.e. safety enforcement and self-correction work end-to-end.

*(Numbers in this report come from the deterministic offline planner. For resume metrics against a live LLM, set `LLM_PROVIDER` + API key and re-run this script.)*
