# Nemotron-Labs Cascade-3-30B-A3B: тест на EVO-X2 (30.12.2026)

Модель: [nvidia/Nemotron-Labs-Cascade-3-30B-A3B](https://huggingface.co/nvidia/Nemotron-Labs-Cascade-3-30B-A3B),
30B-A3B MoE, база NVIDIA-Nemotron-3-Nano-30B-A3B-Base-BF16,
лицензия **OpenMDW 1.1**, text-only (vision нет), контекст до 1M,
агентный coding/tool-use, reasoning (thinking). GGUF:
[bartowski/Nemotron-Labs-Cascade-3-30B-A3B-GGUF](https://huggingface.co/bartowski/Nemotron-Labs-Cascade-3-30B-A3B-GGUF),
`Q4_K_M` — 24,7 ГБ; mmproj нет.

## Стенд

EVO-X2 (Radeon 8060S, Vulkan), стандартный `llama-server` 1.2.0-dev
`d483d45c1`: `-ngl 99 -c 16384 -np 1 -t 8 --jinja`, alias `qwen4-35b`,
порт **8146**. Загрузка ~7 с, модель+KV ~25 ГБ unified memory.
Основной прогон — в default thinking mode; отдельно проверен
`--chat-template-kwargs '{"enable_thinking":false}'` (instruct mode).
Временно останавливались `llama-server-vl` и
`llama-server-gemma4-faithful`; после теста возвращены в active.
Production `gufo-qwen4:8080` не останавливался, health `ok`; staging
остановлен.

## Результаты

| Тест | Cascade-3-30B-A3B (thinking) | Qwen4-35B + v5b (Gufo 0.45) |
|---|---:|---:|
| light 20 | **14/20** (105,2 с) | 20/20 (27,7 с) |
| light 20, instruct/no-think | 8/20 (55,3 с) | — |
| hard 20 | **16/20** (105,7 с; эффективно 17/20) | 19/20 (42,5 с) |
| tutor 6 | **6/6** (explained 6/6, cyr 0,89–1,0) | 6/6 |
| diag 3 | **2/3** (4200 ток.) | 3/3 |
| vision 9 | **N/A** — text-only, mmproj нет | 8/9 |
| leak_check (12 рус.) | **2/12 с латиницей**, 2 лат., **0 CJK** | 6/12, 21 лат., 0 CJK |

Smoke: 250 токенов за 5,7 с (~44 ток/с). На наборах много reasoning:
light ~105 с, hard ~106 с — медленнее Qwen4.

## Разбор

- **light 14/20 (thinking)**: `tool_multi_turn` — на втором ходу снова
  вызвала инструмент вместо ответа; `tool_unavailable_rejection` — вместо
  отказа вызвала `get_service_status("weather")`; `tool_multi_turn_clarify`
  — вывела `<|tool_call>call ...` как обычный content, парсер
  `llama-server` его не распознал; `tool_result_error` — `finish=length`
  на втором ходу; `russian_explain` — `finish=length` (4815 символов
  reasoning); `style_correction` — оставила английское `warning`.
  Часть падений — исчерпание reasoning-бюджета, часть — реальные проблемы
  tool use/языка. В instruct/no-think режиме tool calls почти не
  формируются (8/20): модель отвечает JSON/текстом вместо вызовов.
  Карточка рекомендует vLLM с `--tool-call-parser qwen3_coder`; в
  стандартном llama-server часть tool-вызовов не парсится.
- **hard 16/20**: `wrong_id_recovery` — ложный negative (модель сделала
  `list_services`, но не сделала повторный `get_service_status` с
  `svc-1003`; чекер требует отдельный вызов), эффективно 17/20.
  Реальные: `diagnose_auth_api` — пустой финальный ответ после tool calls;
  `followup_recall_config` — не вызвала `get_service_config`;
  `create_alert_rules` — неверные поля/правила алерта.
- **tutor 6/6**: числа и объяснения верны, кириллица 0,89–1,0,
  `explained=6/6`. **diag 2/3**: третий ответ упёрся в лимит 1400
  токенов и не успел фикс.
- **Leak 2/12**: лучшее число латинских слов среди протестированных
  (2 против 20 у Ameli-4B и 21 у Qwen4; 0 CJK), хотя по числу ответов с
  латиницей 2/12 — на уровне Ameli-4B. При этом `style_correction` всё
  равно оставила `warning`.
- **Vision**: не поддерживается (text-only, mmproj в GGUF-репозитории нет).

## Вывод

Cascade-3-30B-A3B — специализированная agentic-coding модель: tutor 6/6,
самая чистая русская лексика в leak_check (2/12, 0 CJK), но на наших
общих агентных наборах слабее Qwen4 и Agent-Venus: light 14/20, hard
16/20 (эффективно 17/20), diag 2/3. В стандартном llama-server
нестабильна совместимость tool-вызовов (часть уходит в `<|tool_call>`
текстом), а instruct/no-think режим для наших tool-тестов не подходит
(8/20). Для production-замены Qwen4 не годится; интересна как
кодинговый кандидат, но требует vLLM/qwen3_coder-парсера или отдельного
теста на реальных coding-задачах. В production не ставили; файлы модели
(~25 ГБ) оставлены на EVO-X2.

Сырьё: `light-cascade.json`, `light-cascade-nothink.json`,
`hard-cascade.json`, `tutor-diag-cascade.json`, `leak-cascade.json`,
`leak-cascade.txt`, `server.log`, `server-nothink.log`;
`shared: bench/2026-12-30/raw/cascade-3-30b/`.
