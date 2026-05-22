# Self-Evolution Model Compatibility Notes

## Context
Running `hermes-agent-self-evolution` requires DSPy-compatible models. Not all providers expose models that work with DSPy's structured output adapters.

## Provider: OpenCode Go (opencode.ai)

**Base URL:** `https://opencode.ai/zen/go/v1`

**Working models (verified):**
- `glm-5` — works as optimizer
- `deepseek-v4-flash` — works as evaluator
- `glm-5.1` — should work (same family)
- `qwen3.6-plus`, `qwen3.5-plus` — untested but likely compatible

**Non-working models:**
- `qwen3-next:80b` — `Model is not supported` error
- `gpt-4o`, `gpt-4o-mini`, `gpt-4.1` — `Model is not supported` error (these are OpenAI names, not mapped by provider)
- `minimax-m2.7`, `minimax-m2.5` — untested, avoid for evolution

## How to check before running

```bash
export OPENAI_API_KEY=<key>
export OPENAI_BASE_URL=https://opencode.ai/zen/go/v1
curl "$OPENAI_BASE_URL/models" -H "Authorization: Bearer $OPENAI_API_KEY"
```

Use only IDs returned by this endpoint.

## GEPA fallback behavior

If GEPA optimizer fails with:
```
GEPA.__init__() got an unexpected keyword argument 'max_steps'
```

The script automatically falls back to **MIPROv2**. This is normal — GEPA is experimental. MIPROv2 is slower but more stable.

## Rate limits

OpenCode Go enforces session quotas. If you see:
```
RateLimitError: 429 — you have reached your session usage limit
```

Switch providers or wait. Do not retry immediately — it will fail again.

## Background execution

Evolution runs take 5–15 minutes per iteration. Always use `terminal(background=true)`:

```python
# In Hermes terminal tool
terminal(background=true, watch_patterns=["Iteration", "Best variant"])
```

Then poll logs:
```bash
tail -f /tmp/evolve.log
```

## Dry run first

Always validate setup before burning API quota:
```bash
python -m evolution.skills.evolve_skill \
  --skill <name> --iterations 2 --eval-source synthetic --dry-run
```

## Required environment

```bash
export HERMES_AGENT_REPO=/usr/local/lib/hermes-agent
export OPENAI_API_KEY=<key>
export OPENAI_BASE_URL=<provider_base>
```

`HERMES_AGENT_REPO` must point to the running Hermes installation so the evolution tool can find skills to optimize.
