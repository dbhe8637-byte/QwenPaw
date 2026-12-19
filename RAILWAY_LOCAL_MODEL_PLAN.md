# QwenPaw Railway: local inference feasibility (2026-12-19)

## Observed facts
- Railway service memory limit: 1,000,000,000 bytes (~954 MiB).
- QwenPaw runtime memory: approximately 851–874 MB after startup.
- Available headroom: approximately 126–149 MB, before model weights, KV cache, and runtime overhead.
- Service runs but has no public domain, volume, or configured environment variables.
- Runtime logs explicitly warn QwenPaw authentication is disabled.

## Decision
Do **not** download or launch QwenPaw-Flash 2B or any other LLM inside this 1 GB service: it cannot be expected to fit. Do not expose the web UI publicly until authentication is enabled and credentials are set in Railway variables (never in Git).

## Next steps
1. Choose a separate compute host with sufficient RAM (suggest >=4 GB for a small quantized model, >=8 GB for more practical coding tasks; benchmark actual workload). A free 24/7 host with these resources is **not guaranteed**.
2. Configure a private inference endpoint (Ollama or llama.cpp server). Avoid publishing the endpoint without authentication and TLS.
3. Configure QwenPaw's model backend using its Console and official model documentation; test one simple prompt and one safe read-only code task.
4. Enable QWENPAW_AUTH_ENABLED and set QWENPAW_AUTH_USERNAME and QWENPAW_AUTH_PASSWORD using Railway secret variables before adding a public domain. Do not use a default or committed password.
5. Add persistent storage for /app/working and secret data before relying on memory or credentials across redeployments.
6. Connect Telegram with a bot token stored only in Railway secrets. Limit allowed user IDs; require approval for writes and deploys; use PR branches for GitHub edits.

Reference: https://qwenpaw.agentscope.io/docs/models
