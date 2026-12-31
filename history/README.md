# Historical raw JSON

This directory contains the OpenAI-compatible harness outputs that were
available in `shared/bench/` at the 31.12.2026 snapshot: 210 JSON files from
13–31 December 2026. They are kept to make the history inspectable; they are
not a single comparable benchmark.

- Dates and raw input layouts follow the original `YYYY-MM-DD/raw/...` folders.
- Harness versions, prompts, token limits, thinking settings and engines varied
  across the month. Read the corresponding `reports/` notes or the run's
  generated JSON before comparing numbers.
- Files include aggregated summaries and per-case rows, not server logs.
- No model weights, secrets, internal host addresses or usernames are included;
  internal paths were replaced with neutral ones.
- The main `README.md` table highlights the most recent consistent suite
  (Q4/December runs); older runs include Qwen4/GSQ, Qwen3.8, Ameli, GigaChat4,
  DeepSeek V4/V4.1, Ling, Mistral 5 Nano/NemoChonk, gpt-oss, MiniCPM, Inkling,
  router and OCR experiments, and others.

If you need a clean, comparable table, use the main results; use this directory
as provenance and exploration material.
