# Gufo 0.46.0: Swift+v5b и production Qwen4+v5b (01.01.2027)

Один движок — **Gufo runtime 0.46.0** (`bfb658d`, Extension API 0.3.154),
rootless podman, порт 8146, alias `qwen4-35b`, `--context 16384 --sessions 1
--speculative mtp`, LoRA **v5b** (`qwen4-ru-stylev5b-f16.gguf`) подключалась
обеим моделям. Модели: Swift — официальный `ukisai` UD-Q4_K_XL (2 шарда,
36,6 ГБ) + mmproj; production — базовый Unsloth Qwen4 UD-Q4_K_XL + mmproj.
Загрузка 7,5 с (Swift) / 8,7 с (production). `gufo-qwen4` не останавливался;
aux останавливались на время прогонов и подняты; health `ok` на
8080/8082/8133/8134, 8146 закрыт.

Скорость (эссе-промпт, 300 ток., temp 0.2, think off/on):

| Модель | think off | think on |
|---|---:|---:|
| **Swift + v5b (Gufo 0.46)** | **75,3** | **97,1** |
| Production Qwen4 + v5b (Gufo 0.46) | 64,2 | 98,6 |
| Swift без LoRA (Gufo 0.46, §38) | 100,5 | 116,4 |
| Production Qwen4 + v5b (Gufo 0.45, ref) | 86,9 | 89,6 |

| Тест | Swift + v5b (0.46) | Prod Qwen4 + v5b (0.46) | Prod Qwen4+v5b (Gufo 0.45, ref) |
|---|---:|---:|---:|
| light 20 | **20/20** (19,3 с) | 19/20 (23,7 с; `tool_unavailable_rejection`) | 20/20 (27,7 с) |
| hard 20 | **20/20** (36,3 с) | 19/20 (40,6 с; `time_window_log_errors`) | 19/20 (42,5 с) |
| tutor 6 | **6/6** (1479 ток.) | **6/6** (1756 ток.) | 6/6 |
| diag 3 | 2/3 (1400 ток., i1) | 2/3 (1400 ток., i2) | 3/3 |
| vision 9 | **8/9** (537 ток.) | **8/9** (498 ток.) | 8/9 |
| leak_check (12 рус.) | 5/12, 17 лат., **0 CJK** | 5/12, 8 лат., **0 CJK** | 6/12, 21 лат., 0 CJK |

Детали: v5b LoRA с Swift совместима (`adapter_registered`, fingerprint
`39ec3b56…`). На одинаковом Gufo 0.46 Swift+v5b выигрывает у production
Qwen4+v5b: light 20/20 против 19/20 (и быстрее — 19,3 против 23,7 с), hard
20/20 против 19/20 (36,3 против 40,6 с; у production всё тот же
`time_window_log_errors`), tutor 6/6 у обеих (Swift короче — 1479 против 1756
ток.), diag 2/3 у обеих (разные бюджетные i1/i2), vision 8/9 у обеих, leak
по 5/12 и 0 CJK (у Swift больше латинских слов — 17 против 8). Без LoRA Swift
давал 3 CJK в leak; с v5b — 0 CJK.

Замечание по «чистоте»: production Qwen4+v5b на Gufo 0.46 показал light 19/20
и diag 2/3 против 20/20 и 3/3 у эталона на Gufo 0.45 (и скорость 64/99 против
87/90) — это может быть вариативностью сэмплирования (temp 0.2, один прогон)
плюс различием версии движка; для вывода «0.46 хуже 0.45» нужен повтор.
Для решения о production-замене важнее, что на **одном и том же** Gufo 0.46
Swift+v5b не хуже и быстрее production-модели.

Вывод: **Swift + v5b на Gufo 0.46.0 — рабочий кандидат на замену production
Qwen4+v5b** (light/hard 20/20 против 19/20, времена ниже, качество остальное
на уровне; leak 17 лат. против 8). Следующий шаг — A/B на реальных DSH-задачах
и пиновать образ `gufo-runtime:0.46.0` (тег `latest` пока 0.45.0).

Сырьё: `quality/swift-v5b-gufo046-20270101/`, `quality/prod-gufo046-20270101/`.
