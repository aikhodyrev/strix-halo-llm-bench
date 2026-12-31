# Nemotron-Labs Dory2.0-4B: тест на EVO-X2 (31.12.2026)

Модель: [nvidia/NVIDIA-Nemotron-Labs-Dory2.0-4B-BF16](https://huggingface.co/nvidia/NVIDIA-Nemotron-Labs-Dory2.0-4B-BF16),
4B плоская/loop-модель (looped hybrid gated delta product), 52 слоя,
OpenMDW 1.1, **English only**, контекст до 256K, `dory2.num_loops` 1–4.
GGUF: [nvidia/NVIDIA-Nemotron-Labs-Dory2.0-4B-GGUF](https://huggingface.co/nvidia/NVIDIA-Nemotron-Labs-Dory2.0-4B-GGUF),
`NVIDIA-Nemotron-Labs-Dory2.0-4B-BF16.gguf` — 8,24 ГБ (BF16);
mmproj/vision нет.

## Стенд

Архитектура `dory2` в основном llama.cpp пока не поддерживается (PR
ggml-org/llama.cpp #32766 открыт, не влит). Собрал форк
`shan18/llama.cpp`, ветка `nemotron-academia` (commit `9873889`),
Vulkan, `llama-server`; alias `qwen4-35b`, порт **8146**.
Запуск по карточке: loop=2, `per_loop`, `--reasoning off`,
`-ngl 999 --ctx-size 16384 --parallel 1 --flash-attn on --no-context-shift
--jinja --temp 1.0 --top-p 0.95`, `--override-kv
"dory2.num_loops=int:2,dory2.recurrent_kv_cache_mode=str:per_loop"`.
`--reasoning on` на smoke-тесте потратил 300 токенов только на reasoning
(22 с) и не дал финального ответа; наборы гонялись с `--reasoning off`.
Загрузка ~7 с; модель+KV ~8–9 ГБ. В отличие от 125B, production Gufo и
aux **не останавливались** — всё поместилось рядом; staging остановлен.

## Результаты

| Тест | Dory2.0-4B (loop2, reasoning off) | Qwen4-35B + v5b (Gufo 0.45) |
|---|---:|---:|
| light 20 | **17/20** (81,9 с) | 20/20 (27,7 с) |
| hard 20 | **13/20** (235,4 с; эффективно 14/20) | 19/20 (42,5 с) |
| tutor 6 | **6/6**, explained 6/6 | 6/6 |
| diag 3 | **3/3** | 3/3 |
| vision 9 | **N/A** — text-only, mmproj нет | 8/9 |
| leak_check (12 рус.) | **11/12 с латиницей**, 79 лат., **20 CJK** | 6/12, 21 лат., 0 CJK |

Smoke: 215 токенов за 14,7 с (~14,6 ток/с, BF16, loop2).

## Разбор

- **light 17/20**: `multi_tool` — только `get_service_status`, без
  `read_logs`; `tool_multi_turn_clarify` — вызвала
  `get_service_status(service="status")`; `style_correction` оставила
  `side effect` и `warning`. Остальные 17 прошли.
- **hard 13/20**: `wrong_id_recovery` — ложный negative (нашёл
  `svc-1003` через `list_services`, но не сделал повторный
  `get_service_status`; эффективно 14/20). Реальные fails:
  `count_log_errors` (искал `auth-api` вместо ID), `conditional_restart_after_check`
  (перезапустил, но ответ не распознан чекером), `followup_clarify_restart`
  (не нашёл сервис), `create_alert_rules` (не нашёл сервис), 
  `replace_all_occurrences` (заявил «заменены все», заменил только первое),
  `time_window_log_errors` (ответ 2 вместо 3). У Dory 4B много ошибок
  из-за английского и ID/имён сервисов.
- **tutor 6/6**, **diag 3/3** — на этих наборах всё верно, объяснения
  6/6.
- **Leak 11/12**: 79 латинских слов, 20 CJK-символов — ожидаемо для
  English-only; русский грязный, для Hermes/русского стека не подходит.
- **Vision**: не поддерживается (text-only, mmproj нет).

## Вывод

Dory2.0-4B — маленькая English-only исследовательская модель
(looped GDP, 4B BF16 8,2 ГБ, loop 2, ~15 ток/с на нашем Vulkan-форке);
на русских агентных наборах: light 17/20, hard 13/20 (эффективно 14/20),
tutor 6/6, diag 3/3, но русский язык очень грязный (11/12 с латиницей,
20 CJK). Требует отдельный форк llama.cpp (PR #32766 не влит), поэтому в
production и в основной стек не идёт. Как опциональный edge/code-кандидат
может быть интересен только на английских coding-задачах и с reasoning;
на EVO-X2 рядом с production проверка прошла без остановки Gufo, но
качество на нашем наборе ниже Qwen4/Agent-Venus. В production не ставили.

## ZONOS3-Small: не запускался

[Zyphra/ZONOS3-Small](https://huggingface.co/Zyphra/ZONOS3-Small) — 61B-A3.9B
audio-language (TTS/ASR/перевод, 100+ речевых языков), Apache 2.0.
Нативный движок `zonos3-serve` требует **NVIDIA Hopper (sm_90a)** и
CuTe DSL: q8 ~73 GiB, bf16 ~140 GiB; на EVO-X2 стоит Radeon 8060S,
поэтому нативный путь недоступен. GGML/llama.cpp-варианта для Small
нет (для Mini есть отдельный GGML/WebGPU). Transformers-путь — 61B
(bf16 ~120 GiB) и тоже не влезает рядом с production. На EVO-X2 не
качал и не тестировал; для локального TTS/audio имеет смысл смотреть
ZONOS3-Mini или ждать AMD-порт/GGML.

Сырьё: `light-dory2.json`, `hard-dory2.json`,
`tutor-diag-dory2.json`, `leak-dory2.json`, `leak-dory2.txt`,
`server.log`, `server-noreason.log`; `shared: bench/2026-12-31/raw/dory2-4b/`.
