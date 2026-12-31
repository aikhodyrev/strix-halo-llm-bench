# Speed reference (tokens/s)

These are **reference points**, not one apples-to-apples benchmark. Engines,
quantizations, prompt lengths, sampling and whether reasoning is included all
differ. "max decode" is usually greedy/optimized; "median" is a mixed workload
measured by the author. Prefill is a cold prompt, and the prompt size is noted
where known.

## This repository (EVO-X2, 128 GB Strix Halo, Vulkan/Gufo)

Short-prompt smoke/bench figures from the runs in this repository:

| Model | Engine / quant | decode tok/s |
|---|---|---:|
| Qwen4-35B-A3B | Unsloth UD-Q4_K_XL + LoRA, Gufo 0.45 | ~90 (Gufo tg128 bench) |
| Qwen4-35B-A3B v3.5 | Unsloth UD-Q4_K_XL new shard, Gufo | ~132 (short smoke) |
| Qwen3.8-Flash-Next 125B | UD-Q4_K_XL, llama.cpp | ~16 (smoke) |
| Agent-Venus-125BA6B | Q3_K_M, medium, llama.cpp | ~27 (smoke) |
| Agent-Venus-35BA3B | Q4_K_M, llama.cpp | ~41 (smoke) |
| Cascade-3-30B-A3B | Q4_K_M, llama.cpp | ~44 (smoke) |
| Dory2.0-4B | BF16, llama.cpp fork, loop 2 | ~15 (smoke) |
| Muse Glimmer 1.5 30B | Unsloth UD-Q4_K_XL + DFlash2, llama.cpp | ~20 (smoke) |

Router models are zero-generation decision models; their speed is in
`README.md` as CPU/request (~0.05–4.6 s), not tok/s.

## Strix Halo / Radeon 8060S public figures

| Source / model | Setup | Result |
|---|---|---|
| [AMD Day-0 Qwen4-35B-A3B](https://www.amd.com/en/developer/resources/technical-articles/2026/day-0-qwen4-35b-a3b-on-amd-ryzen-ai-max.html) | Ryzen AI Max+ 395, HIP EP | 109.5 tok/s DFlash2, 95.9 MTP, 63.8 without speculation |
| [Loom / HRX Qwen4](https://huggingface.co/loom-fun/Qwen4-35B-A3B-UD-Q4_K_XL-loom) | EVO-X2, 123 W, ROCm, short/2k/32k | ~98 / ~93 / ~86–90 tok/s decode; prefill 3.2–4.2k tok/s; 4 streams ~202 tok/s aggregate |
| [DeepSeek V4 Flash 284B](https://huggingface.co/Lucebox/DeepSeek-V4-Flash-0731-ROCmFP3) | Strix Halo, ROCmFP3 | 18.1 tok/s default; 22.3 with speed flags |
| [DS4 Halo](https://devcommunity.amd.com/t/ds4-halo-455-tok-s-54-deepseek-v4-flash-prefill-on-strix-halo-with-bitwise-verification/1152/2) | Strix Halo, 128 GB, ROCm | 455 tok/s prefill on DeepSeek V4 Flash prefill (+54% vs reference) |
| [Harsha Strix Halo DeepSeek V4.1 Flash-1214](https://huggingface.co/Harsha001/DeepSeek-V4.1-Flash-1214-Uncensored-ROCmFPX-StrixHalo-GGUF) | 128 GB, ROCmFPX, 312/384 experts, uncensored | ~28–45 tok/s depending on workload; ~23 tok/s on older Q5; 64K context |
| [Backend asymmetry study](https://zenodo.org/records/20404467) | Strix Halo, Llama models | Vulkan +19–22% on Q4_K_M decode vs ROCm; ROCm +117–121% on BF16 decode |

## Mac Studio M5 Ultra 512 GB public figures

From [LazyLocalLLM/m5-ultra-512-benchmarks](https://github.com/LazyLocalLLM/m5-ultra-512-benchmarks)
(M5 Ultra, 80-core GPU, ~1.2 TB/s, 512 GB; community measurements, engines and
quants differ). `max` is greedy/new-code; `median` is the author's own sampler
on mixed text.

| Model / pack | Engine | decode max / median tok/s | Peak memory |
|---|---|---:|---:|
| Qwen4-35B-A3B, `oQ4e` (4-bit) | oMLX 0.8.5 | 252.7 / 207.5 | not measured (32.8 GiB pack) |
| Qwen4-35B-A3B, 8-bit | MTPLX 3.0.1 | 299.1 / 195.7 | 56.5 GiB |
| DeepSeek-V4.1-Flash-1214, maker's weights | Ciru RCS | 115.2 / 86.1 | 337.5 GiB |
| DeepSeek-V4.1-Flash-1214, maker's weights | TensorFold 1.4.9 | 105.0 / 81.0 | 321.1 GiB |
| DeepSeek-V4.1-Flash-1214, SiOQ L0 | gilby TensorFold fork | 105.9 / 81.2 | 334.6 GiB |
| DeepSeek-V4.1-Flash-1214, Lossless | mlx-serve fork / mlx-serve | 99.5 / 64.0 and 89.9 / 63.4 | 323.0 / 309.2 GiB |
| DeepSeek-V4.1-Flash-1214, `oQ4e-ngram-mtp` | oMLX 0.8.5 | 69.0 / 61.6 | 308.8 GiB |

The M5 Ultra 512 GB holds the full DeepSeek-V4.1-Flash-1214 at ~309–338 GiB
peak. Qwen4 4-bit is much smaller and benefits from the 1.2 TB/s memory
subsystem; the 512 GB size is mainly what makes DeepSeek-1214 practical.

## Interpretation

- On our 128 GB Strix Halo, Qwen4 + Vulkan/Gufo is already near the public
  AMD/Strix Halo figures (~90 tok/s vs 95.9 MTP / 109.5 DFlash2). Loom and
  DFlash2 are the obvious further speed experiments.
- DeepSeek-V4.1-Flash-1214 is not a 128 GB resident model; Harsha's
  expert-pruned/uncensored ROCmFPX build is the only public path that reports
  28–45 tok/s on 128 GB, at the cost of 312/384 experts and a separate runtime.
- Mac Studio 512 GB is 2.5–3× faster than our EVO on Qwen4 and roughly 10×
  faster on DeepSeek-1214 (~61–115 tok/s), but at a much higher price and with
  different engines/quantizations.
