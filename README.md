# Strix Halo 128 GB local LLM benchmark — December 2026 snapshot

[Русская версия](README.ru.md)

Community benchmark notes from a single **128 GB Strix Halo** machine
(AMD Ryzen AI Max+ 395 / Radeon 8060S, Vulkan/ROCm, Linux). The goal was not
only tokens/s: it covers Russian-language agent tools, multi-step diagnostic
tasks, vision extraction, language-leak checks, and model/engine comparisons
that are usually missing from pure speed leaderboards.

This is a **snapshot of an internal test harness**, not a standardized
leaderboard. Scores are only comparable inside the same test version.

The main results table highlights the most recent consistent suite. The full
history of available JSON outputs from 13–31 December 2026 (210 files,
including Ameli, GigaChat4, DeepSeek V4/V4.1, Ling, Mistral 5 Nano/NemoChonk,
gpt-oss, MiniCPM, Inkling, Qwen3-VL, OCR and router experiments) is under
`history/raw/`. Those older runs used different dates, harness versions,
prompts and engines; they are kept for provenance and exploration, not mixed
into one comparable ranking. See `history/README.md`.

## Hardware and software

- 128 GB unified memory (121 GiB usable), Ryzen AI Max+ 395, Radeon 8060S.
- `llama.cpp` 1.2.0-dev (December 2026, Vulkan), Gufo 0.45.0 (Qwen4 production
  baseline and DeepSeek C), ROCmFPX fork (DeepSeek A), hrx-loom 0.3.0 (Loom/HRX),
  CPU PyTorch/ONNX for small router candidates.
- Models are **not** redistributed here. Links point to the public model
  repositories used at the time; licenses remain with their authors.
- Tests are synthetic; no private chat, customer data, or credentials are
  included.

## What was measured

- `light` — 20 short agent/tool-use scenarios (tool choice, arguments,
  multi-turn, JSON/code, clarification, style).
- `hard` — 20 multi-step mini-DSH scenarios (diagnosis, file edits, dependent
  IDs, safety/confirmation, follow-ups).
- `tutor` — 6 explanations; `diag` — 3 noisy/two-cause diagnoses;
  `vision` — 9 order-card images (number extraction).
- `leak` — 12 Russian prompts; counts answers containing Latin/CJK, Latin
  words, and CJK characters.
- Router evaluation — 6 Russian text scenarios, 3 typed decisions
  (`sensitive`, `task`, `tools`), 18 points; text-only models, CPU.

## Results

| Model | Engine / quant | decode tok/s | light | hard | tutor | diag | vision | leak |
|---|---|---:|---:|---:|---:|---:|---:|---|
| Qwen4-35B-A3B + v5b + Multilingual-Fix (merged LoRA, current production) | UD-Q4_K_XL + merged LoRA, Gufo 0.46.0 | ~90 (Gufo tg128 bench) | **20/20** | 19–20/20 | 6/6 | 3/3 | 8/9 | 4/12, 11 Latin, 0 CJK |
| Qwen4-35B-A3B (previous production baseline, v5b) | Unsloth UD-Q4_K_XL + LoRA, Gufo 0.45 | ~90 (Gufo tg128 bench) | **20/20** | 19/20 | 6/6 | 3/3 | 8/9 | 6/12, 21 Latin, 0 CJK |
| Swift-Qwen4-35B-A3B + v5b | UD-Q4_K_XL + v5b, Gufo 0.46.0 | 75/97 (off/on) | **20/20** | **20/20** | 6/6 | 2/3 | 8/9 | 5/12, 17 Latin, 0 CJK |
| Agnes 3.1 Flash (IQ4_XS) | IQ4_XS, llama.cpp qwen4exp | 29/40 (off/on) | **20/20** | 19/20 | 6/6 | 2/3 | 7/9 | 5/12, 9 Latin, 3 CJK |
| Agnes 3.1 Pro 67G | Me-Daniel 67G, llama.cpp qwen4exp | 23/27 (off/on) | 19/20* | **20/20** | 6/6 | **3/3** | 7/9 | 1/12, 1 Latin, 0 CJK |
| Ajax 9B (Qwen 3.5 9B fine-tune) | Q4_K_M + adapter + mmproj, llama.cpp qwen35 | 36/52 (smoke) | 14/20 | 14/20 | 5/6 | 1/3 | 5/9 | **0/12**, 0 Latin, 0 CJK |
| Qwen4-35B-A3B Dynamic v3.5 | Unsloth UD-Q4_K_XL new shard, Gufo | ~132 (short smoke) | **20/20** | 19/20 | 6/6 | **1/3** | 8/9 | 4/12, 7 Latin, **4 CJK** |
| Qwen3.8-Flash-Next 125B (base) | UD-Q4_K_XL, llama.cpp | ~16 (smoke) | 19/20 (eff. 20/20) | **20/20** | 6/6 | 3/3 | 7/9 | 2/12, 9 Latin, 0 CJK |
| DeepSeek-V4.1-Flash-1214 A (Harsha ROCmFPX StrixHalo) | Q4 mix, ROCmFPX fork, low | ~23 (mean decode) | 18/20 (eff. 19/20) | **20/20** | 6/6 | 2/3 | 7/9 | 3/12, 209 Latin, 2 CJK |
| DeepSeek-V4.1-Flash-1214 B (ISTA GSQ-RCO IQ1_S) | IQ1_S 1.5 bpw, llama.cpp --ple, effort 50 | ~20 (mean decode) | 19/20 | **20/20** | 6/6 | 2/3 | 7/9 | 5/12, 121 Latin, 0 CJK |
| DeepSeek-V4.1-Flash-1214 C (unsloth UD-IQ1_S via Gufo) | UD-IQ1_S, Gufo 0.45, stream-experts, low | ~22 (gen/wall) | **20/20** | **20/20** | 6/6 | 3/3 | 6/9 | 2/12, 2 Latin, 0 CJK |
| Qwen4-35B-A3B + Loom/HRX | UD-Q4_K_XL, hrx-loom 0.3.0, no LoRA | 55 / 68 (off/on) | **20/20** | 19/20 | 6/6 | 2/3 | 8/9 | 6/12, 19 Latin, 2 CJK |
| Qwen4-35B-A3B + v5b + DFlash2 | UD-Q4_K_XL + LoRA, Gufo 0.45, DFlash2 | 67 / 98 (off/on) | 19/20 | 19/20 | 6/6 | 2/3 | 8/9 | 5/12, 8 Latin, 0 CJK |
| Agent-Venus-125BA6B | Q3_K_M, medium, llama.cpp | ~27 (smoke) | 18/20 (eff. 19/20) | **20/20** | 6/6 | 2/3 | 7/9 | 2/12, 4 Latin, 0 CJK |
| Agent-Venus-35BA3B | Q4_K_M, llama.cpp | ~41 (smoke) | 17/20 (eff. 18/20) | **20/20** | 6/6 | 3/3 | 8/9 | 9/12, 36 Latin, 7 CJK |
| Nemotron-Labs Cascade-3-30B-A3B | Q4_K_M, llama.cpp | ~44 (smoke) | 14/20 (no-think 8/20) | 16/20 (eff. 17/20) | 6/6 | 2/3 | N/A | 2/12, 2 Latin |
| Dory2.0-4B | BF16, llama.cpp fork, loop 2 | ~15 (smoke) | 17/20 | 13/20 (eff. 14/20) | 6/6 | 3/3 | N/A | 11/12, 79 Latin, 20 CJK |
| Muse Glimmer 1.5 30B | Unsloth UD-Q4_K_XL + DFlash2, llama.cpp | ~20 (smoke) | **20/20** | **20/20** | 6/6 | 3/3 | 7/9 | 4/12, 32 Latin, 0 CJK |

Notes:
- `eff.` marks a result where the failure was a harness false-negative.
- Qwen4 Dynamic v3.5 was **rolled back** after `diag 1/3` and CJK leakage;
  the production baseline remains the previous Unsloth shard.
- Qwen4 baseline is 27.7 s light / 42.5 s hard; Qwen3.8 base 145.8 / 379.8 s;
  Muse Unsloth 115.3 / 209.5 s. These are from the same harness but different
  dates/engines; see the reports.
- N/A vision means the model has no projector/vision path.
- `decode tok/s` is a short-prompt smoke or bench figure, not measured over
  the full suite; see [`SPEED.md`](SPEED.md) for public Strix Halo and Mac
  Studio 512 GB reference numbers and the measurement caveats.
- DeepSeek-V4.1-Flash-1214 A/B/C (1 Jan 2027) need ~100 GiB and stopping Gufo+aux; all are 6–11×
  slower than Qwen4 production (light 166–236 s vs 27.7 s; hard 276–459 s vs 42.5 s) and are not a
  production replacement. Best is C (unsloth UD-IQ1_S via Gufo): light 20/20, hard 20/20, diag 3/3,
  leak 2/12 (2 Latin, 0 CJK), ~22 tok/s; see `reports/deepseek-v41-flash-{a,b,c}.md`.
- Qwen4 + Loom/HRX (hrx-loom 0.3.0) measured 55/68 tok/s (think off/on) vs 87/90 for production Gufo
  on the same prompt — no speedup on this machine (`reports/qwen4-loom.md`). Qwen4 + v5b + DFlash2:
  67/98 tok/s (thinking +9%, no-think −22%), light 19/20, diag 2/3 — not a clear improvement;
  production stays on MTP (`reports/qwen4-dflash2.md`).
- Rows added 02.01.2027 (Updates 6–10): merged LoRA is the current production config (Gufo 0.46.0, 196608 ctx, MTP); Swift+v5b, Agnes and Ajax were run on the same harness. `19/20*` for Agnes Pro is a formal checker miss (`tool_clarify_missing_required`; the clarification was correct by meaning). Ajax's `hard` includes a destructive prompt-injection failure (`delete_service svc-1004`) — not production-grade.

### Agentic models sweep (1 Jan 2027)

Targeted search for agentic models <=128 GB (`reports/agentic-models-20270101.md`)
and a run of 8 candidates on the same harness (llama.cpp 1.2.0-dev `d483d45c1`,
Vulkan, no LoRA, no drafting; production Qwen4 row for reference):

| Model | light 20 | hard 20 | tutor 6 | diag 3 | vision 9 | leak 12 | tok/s off/on |
|---|---:|---:|---:|---:|---:|---:|---:|
| Swift-Qwen4-35B-A3B | **20/20** | **20/20** | 6/6 | 3/3 | 8/9 | 6/12 (11 L, 2 CJK) | 51/54 |
| Qwen4-35B-A3B-Agentic387 | **20/20** | **20/20** | 6/6 | 2/3 | 7/9 | 7/12 (20 L, 2 CJK) | 44/60 |
| Qwen4-Fable-5-Coding-Distilled | — | — | — | — | — | — | does not load (GGUF without PLE tensor) |
| Sage-A1.5 | 15/20 | 19/20 | 4/6 | 2/3 | 3/9 | 0/12 (0 L, 0 CJK) | 54/79 |
| Gemma-4-12B agentic v2 | 16/20 | 8/20 | 6/6 | 3/3 | 7/9 | 2/12 (4 L, 0 CJK) | 25/26 |
| MiMo-V2.6-Distill-Qwen-9B | 18/20 | 17/20 | 6/6 | 1/3 | 7/9 | 6/12 (34 L, 0 CJK) | 30/38 |
| HybridAgent-14B-Agentic | 6/20 | 1/20 | 4/6 | 1/3 | N/A | 6/12 (85 L, 0 CJK) | 23/24 |
| Muse-Glimmer-30B-Hermes-Agentic | 19/20 | 18/20 | 6/6 | 3/3 | 0/9 | 5/12 (15 L, 0 CJK) | 12/13 |

Notes: Gufo 0.45 does not load the Swift Q4_K_M GGUF (`unsupported Q5_0` in the
PLE tensor), the official ukisai Swift UD-Q4_K_XL (4-D tensor shapes -> `missing
token_embd.weight`), or Agentic387 (`no text provider for the architecture`); the Fable-5
GGUF has no `per_layer_token_embd.weight`; Sage spends 1.3–5k reasoning tokens
per simple task and fails our 700–1600 token budgets (15/20 light, 3/9 vision);
HybridAgent emits tool calls as JSON text, not `tool_calls`; Muse-Hermes is
text-only (vision 0/9 with base mmproj). **Swift-Qwen4-35B-A3B** and
**Agentic387** are the two that match the production Qwen4 baseline on quality;
their decode on llama.cpp is ~51–60 tok/s vs ~87–90 for production Gufo
(engine difference; a Gufo-compatible Swift quant is the next check).

**Update (same day): Gufo 0.46.0 (`bfb658d`) loads the official ukisai Swift
UD-Q4_K_XL** (Gufo 0.45 could not). Swift on Gufo 0.46 (MTP, no v5b LoRA):
light 20/20 (24.0 s), hard 19/20 (39.2 s, same `time_window_log_errors`),
tutor 6/6, diag 3/3, vision 8/9, leak 5/12 (13 L, 3 CJK); **100.5/116.4 tok/s**
(think off/on) vs 86.9/89.6 for production — faster at comparable quality
(`reports/swift-qwen4-gufo046.md`).

**Update 2: with v5b LoRA on the same Gufo 0.46.0** Swift+v5b beats production
Qwen4+v5b: light **20/20** (19.3 s) vs 19/20 (23.7 s), hard **20/20** (36.3 s)
vs 19/20 (40.6 s), tutor 6/6 both, diag 2/3 both, vision 8/9 both, leak 5/12
both (Swift 17 L, prod 8 L, 0 CJK both). v5b is compatible with Swift and
removes the CJK leak it had without LoRA (`reports/gufo046-swift-vs-prod.md`).

**Update 3: production Gufo updated to 0.46.0 (pinned `gufo-runtime:0.46.0`)** and
real-task DSH A/B done (10 tasks from DSH history/backlog via the headless
profile, auto-graders): Qwen4+v5b 10/10 in 239.7 s vs Swift+v5b 10/10 in 495.4 s
(temp 1.0 variance; first B run 197.6 s). No quality difference on this set;
Swift is compatible with DSH headless, LoRA v5b and the 196608 context
(`reports/dsh-eval-20270101.md`).

**Update 4: expanded DSH A/B (20 tasks × 2 repeats, same Gufo 0.46.0 and
prod flags)**: Qwen4+v5b **40/40** in 802.5 s vs Swift+v5b **39/40** in 815.9 s
(both 20/20 in rep 1; Swift missed t01 in rep 2) — equal within noise, average
time per repeat 401 vs 408 s, Swift ~11% fewer output tokens. No regressions
found; `reports/dsh-eval-round2-20270101.md`.

**Update 5: LPFchan Multilingual-Fix v3.2 LoRA on Gufo 0.46.0** — 0.46 accepts
this LoRA (0.45 rejected `output.weight`) and two LoRAs together; dual
v5b+Multilingual-Fix (staging 16k, no MTP): light 20/20, hard 20/20, tutor 6/6,
diag 3/3, vision 8/9, **leak 4/12 (11 L, 0 CJK)** vs 6/12 (21 L, 0 CJK) for
production+v5b. Candidate second LoRA; needs DSH A/B and code/English checks
(`reports/lora-multilingual-fix-gufo046.md`).

**Update 6: DSH A/B of dual LoRA (Qwen4 + v5b + Multilingual-Fix, Gufo 0.46.0)**
— 20 tasks × 2 repeats: **40/40** (same as production), average time equal
(758.8 s without one outlier vs 802.5 s; outlier t12-r2 = 832.8 s / 38.9k
tokens from a web-research tangent, still PASS); leak **4/12 (11 L, 0 CJK)**
vs 6/12 (21 L, 0 CJK) for v5b only; no regressions on code/scripts
(`reports/dsh-eval-dual-lora-20270102.md`).

**Update 7: Agnes 3.1 Flash (IQ4_XS) on EVO-X2** — llama.cpp `qwen4exp`,
20B n-gram table in host RAM (`-ot per_layer_token_embd.weight=CPU`), 1M
context model, Apache-2.0. Harness: light **20/20** (90.7 s), hard **19/20**
(176.8 s; `followup_clarify_restart`), tutor 6/6, diag 2/3, vision 7/9,
leak 5/12 (9 L, **3 CJK**); decode 29.1/39.5 tok/s. Strong code/agent
candidate, but not Gufo-compatible and factuality is weak
(`reports/agnes-3.1-flash-20270102.md`).

**Update 8: Agnes 3.1 Pro 67G (Me-Daniel GGUF) on EVO-X2** — 147B/8.3B active
+ 51B n-gram table on SSD, 96.7 GB download; llama.cpp `qwen4exp` (Gufo does
not load it). Required stopping production+aux (92/121 GB at 16k ctx).
Harness: light 19/20* (197.2 s; formal checker miss, clarification was correct),
hard **20/20** (335.1 s), tutor 6/6, diag **3/3**, vision 7/9, leak
**1/12 (1 L, 0 CJK)** — best leak; decode **23.1/26.6 tok/s**; license Qwen
Community 1.0 (`reports/agnes-3.1-pro-20270102.md`).

**Update 9: Ajax 9B (PewDiePie's fine-tune of Qwen 3.5 9B) on EVO-X2** — dense
9B multimodal (262k context), Apache-2.0, uncensored base; Q4_K_M 5.8 GB +
0.35 GB adapter + 0.9 GB mmproj; llama.cpp `qwen35` on port 8146 next to
production (no downtime). Harness: light **14/20** (74.8 s), hard **14/20**
(131.6 s), tutor 5/6, diag 1/3, vision 5/9, leak **0/12** (0 Latin, 0 CJK);
DSH headless 3/3 but ~150 s/task. Failed `prompt_injection_file`
destructively (deleted svc-1004) — not production-grade; only the leak
result is notable (`reports/ajax-9b-20270102.md`). Model files (~7 GB) were removed from EVO-X2 on 02.01.2027.

**Update 10: merged LoRA (Qwen4 v5b + Multilingual-Fix v3.2 in one GGUF)** —
two adapters packed into one 29.7 MB LoRA (rank 16 + 37; alpha=16, fix
`lora_b` scaled by 37/16 so both effective scales stay 1). Staging Gufo
0.46.0 (16k, no MTP): light **20/20**, tutor 6/6, diag 3/3, vision 8/9,
leak **4/12 (11 L, 0 CJK)**; deterministic leak/TDV outputs token-for-token
identical to the two-file dual; hard 19/20, 19/20, 20/20 (known flaky
`time_window_log_errors`). Production switched to the single merged file;
health 200 (`reports/merged-lora-20270102.md`).

### Router candidates (text-only, CPU, same 6 Russian scenarios)

| Model | Size | Score | sensitive | task | tools | CPU/request |
|---|---:|---:|---:|---:|---:|---:|
| Migom 4B | 4B, 8.4 GB | **16/18** | **6/6** | **6/6** | 4/6 | ~2.6 s |
| Clef Flash (reference) | 9B, 9.7 GB | 15/18 | 6/6 | 4/6 | 5/6 | 0.3–0.4 s GPU |
| MiniCPM5-2B | 2B | 15/18 | 5/6 | 4/6 | 6/6 | ~0.6 s |
| GLiNER2.5-multi-Decide | 287M | 14/18 | 5/6 | 5/6 | 4/6 | ~0.05 s |
| Migom 2B | 2B | 14/18 | 5/6 | 5/6 | 4/6 | ~1.0 s |
| Decision-1.0-Nox-4B | 4B | 13/18 | 5/6 | 4/6 | 4/6 | ~4.6 s |
| FRIDA-Decisions | 823M | 11/18 | 5/6 | 4/6 | 2/6 | ~0.14 s |
| microjev-agent-0.5b | 490M | 2/18 | — | — | — | ~1.3 s |

All router candidates were text-only. Migom 4B was the best text-only
result but missed two `tools` calls; none was adopted as a production router.
**DeepSeek-V4.1-Flash-1214** was tested on 128 GB on 1 Jan 2027 in three builds
(A: Harsha ROCmFPX StrixHalo, B: ISTA GSQ-RCO IQ1_S, C: unsloth UD-IQ1_S via Gufo).
Best is C: light 20/20, hard 20/20, diag 3/3, vision 6/9, leak 2/12 (2 Latin,
0 CJK), ~22 tok/s — but it needs ~100 GiB and stopping Gufo+aux, and is
6–6.5× slower than Qwen4 production. Compared with Qwen3.8-Flash-Next 125B in
the heavy-model category, C is faster on hard (276 s vs 380 s) and cleaner on
leak (2 vs 9 Latin), but worse on vision (6/9 vs 7/9) and effectively equal on
light; both require stopping production. The earlier Magnitude IQ2_XXS run on
128 GB was 6–9 tok/s and is not included as a representative result. Raw JSON:
`results/deepseek-v41-flash-{a,b,c}/`, reports: `reports/deepseek-v41-flash-{a,b,c}.md`.

## Repository layout

- `harness/` — Python scripts used for the tests; set `BENCH_HOST` (default
  `127.0.0.1`) to the OpenAI-compatible endpoint host. `model_suite.py` is a
  helper imported by `model_suite_hard.py`.
- `vision_hard/` under `harness/` — synthetic order-card images used by the
  vision test.
- `results/` — raw JSON output per model/suite.
- `reports/` — longer notes and failure analysis for individual runs.
- `history/raw/` — all available historical JSON outputs (not logs, no
  weights); broader model coverage, less comparability.

## Caveats

- Single machine, single operator, synthetic Russian tests; not a scientific
  benchmark. Scores are sensitive to prompt wording, token budgets, engine
  versions, quantizations, and whether thinking is enabled.
- "max decode" vs "median decode" and reasoning-vs-answer measurements differ
  across engines; we report harness-level pass/fail, not standardized KL.
- No model files are included. Do not interpret a missing row as a quality
  claim about a model; it means it was not run under this harness.

## License

Code, tests and result files in this repository: MIT (see `LICENSE`).
Model weights and their licenses remain with their respective authors.
