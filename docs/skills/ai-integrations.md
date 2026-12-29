---
name: ai-integrations
description: Use DeepSeek and Cloudflare Workers AI safely and predictably.
applies_to:
  - src/index.js
  - agent.py
---

# AI integrations

Two providers are already wired:

- **Cloudflare Workers AI** (`env.AI.run(...)`) for fast, in-edge classification
  and Arabic text cleanup.
- **DeepSeek** for drafting change summaries and PR descriptions in `agent.py`.

## Rules

1. AI output is untrusted input. Validate it against a closed set of labels or a
   schema before acting on it.
2. Never send secrets, full account numbers, or customer-identifying data to a
   model.
3. Always implement a deterministic fallback when the model is unavailable.
4. Cap tokens and truncate input; log the provider and latency, not the prompt.
5. AI never posts journal entries directly. It proposes; a human-reviewed pull
   request or an explicit confirmation flow applies the change.

## Review checklist

- [ ] Fallback path exists and is tested.
- [ ] Model name and binding are correct (`env.AI`, `DEEPSEEK_API_KEY`).
- [ ] No prompt or completion content written to logs.
