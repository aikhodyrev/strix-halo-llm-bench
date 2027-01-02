# Локальные LLM на Strix Halo 128 ГБ — срез тестов, декабрь 2026

Заметки о тестах на одной машине **128 ГБ Strix Halo** (AMD Ryzen AI Max+
395 / Radeon 8060S, Vulkan/ROCm, Linux). Цель — не только токены в секунду:
набор покрывает русскоязычные агентские инструменты, многошаговые
диагностические задачи, извлечение данных с картинок, проверку утечек языка
и сравнение моделей/движков, которых обычно нет в чисто скоростных
лидербордах.

Это **срез внутреннего тестового стенда**, а не стандартизированный
лидерборд. Баллы сравнимы только внутри одной версии тестов.

Основная таблица ниже — наиболее свежий сопоставимый набор. Полная история
доступных JSON за 13–31 декабря 2026 (210 файлов, включая Ameli, GigaChat4,
DeepSeek V4/V4.1, Ling, Mistral 5 Nano/NemoChonk, gpt-oss, MiniCPM, Inkling,
Qwen3-VL, OCR и ранние router-эксперименты) лежит в `history/raw/`. Те
прогоны использовали другие даты, версии harness, промпты и движки; они
сохранены для проверяемости и изучения, но не смешаны в одну таблицу.
Подробнее — `history/README.md`. English version: [README.md](README.md).

## Железо и софт

- 128 ГБ объединённой памяти (121 GiB доступно), Ryzen AI Max+ 395,
  Radeon 8060S.
- `llama.cpp` 1.2.0-dev (декабрь 2026, Vulkan), Gufo 0.45.0 (для базового
  Qwen4 и DeepSeek C), ROCmFPX-форк llama.cpp (DeepSeek A), hrx-loom 0.3.0
  (Loom/HRX), CPU PyTorch/ONNX для небольших router-кандидатов.
- Веса моделей **не перепубликуются**. Ссылки ведут на публичные
  репозитории, использованные на момент теста; лицензии остаются у авторов.
- Тесты синтетические; приватных переписок, клиентских данных и секретов
  здесь нет.

## Что измерялось

- `light` — 20 коротких агентских/tool-use сценариев (выбор инструмента,
  аргументы, multi-turn, JSON/код, уточнения, стиль).
- `hard` — 20 многошаговых мини-DSH сценариев (диагностика, правка файлов,
  зависимые ID, подтверждения безопасности, follow-up).
- `tutor` — 6 объяснений; `diag` — 3 шумные/двухпричинные диагностики;
  `vision` — 9 карточек заказа (извлечение номера).
- `leak` — 12 русских промптов; считаются ответы с латиницей/CJK,
  латинские слова и CJK-символы.
- Router — 6 русских текстовых сценариев, 3 типизированных решения
  (`sensitive`, `task`, `tools`), 18 баллов; модели только текстовые, CPU.

## Результаты

| Модель | Движок / квант | decode ток/с | light | hard | tutor | diag | vision | leak |
|---|---|---:|---:|---:|---:|---:|---:|---|
| Qwen4-35B-A3B + v5b + Multilingual-Fix (merged LoRA, текущий production) | UD-Q4_K_XL + merged LoRA, Gufo 0.46.0 | ~90 (Gufo tg128 bench) | **20/20** | 19–20/20 | 6/6 | 3/3 | 8/9 | 4/12, 11 лат., 0 CJK |
| Qwen4-35B-A3B (предыдущий production baseline, v5b) | Unsloth UD-Q4_K_XL + LoRA, Gufo 0.45 | ~90 (Gufo tg128 bench) | **20/20** | 19/20 | 6/6 | 3/3 | 8/9 | 6/12, 21 лат., 0 CJK |
| Swift-Qwen4-35B-A3B + v5b | UD-Q4_K_XL + v5b, Gufo 0.46.0 | 75/97 (off/on) | **20/20** | **20/20** | 6/6 | 2/3 | 8/9 | 5/12, 17 лат., 0 CJK |
| Agnes 3.1 Flash (IQ4_XS) | IQ4_XS, llama.cpp qwen4exp | 29/40 (off/on) | **20/20** | 19/20 | 6/6 | 2/3 | 7/9 | 5/12, 9 лат., 3 CJK |
| Agnes 3.1 Pro 67G | Me-Daniel 67G, llama.cpp qwen4exp | 23/27 (off/on) | 19/20* | **20/20** | 6/6 | **3/3** | 7/9 | 1/12, 1 лат., 0 CJK |
| Ajax 9B (Qwen 3.5 9B fine-tune) | Q4_K_M + adapter + mmproj, llama.cpp qwen35 | 36/52 (smoke) | 14/20 | 14/20 | 5/6 | 1/3 | 5/9 | **0/12**, 0 лат., 0 CJK |
| Qwen4-35B-A3B Dynamic v3.5 | новый шард UD-Q4_K_XL, Gufo | ~132 (short smoke) | **20/20** | 19/20 | 6/6 | **1/3** | 8/9 | 4/12, 7 лат., **4 CJK** |
| Qwen3.8-Flash-Next 125B (база) | UD-Q4_K_XL, llama.cpp | ~16 (smoke) | 19/20 (эфф. 20/20) | **20/20** | 6/6 | 3/3 | 7/9 | 2/12, 9 лат., 0 CJK |
| DeepSeek-V4.1-Flash-1214 A (Harsha ROCmFPX StrixHalo) | Q4-микс, ROCmFPX-форк, low | ~23 (средний decode) | 18/20 (эфф. 19/20) | **20/20** | 6/6 | 2/3 | 7/9 | 3/12, 209 лат., 2 CJK |
| DeepSeek-V4.1-Flash-1214 B (ISTA GSQ-RCO IQ1_S) | IQ1_S 1,5 bpw, llama.cpp --ple, effort 50 | ~20 (средний decode) | 19/20 | **20/20** | 6/6 | 2/3 | 7/9 | 5/12, 121 лат., 0 CJK |
| DeepSeek-V4.1-Flash-1214 C (unsloth UD-IQ1_S, Gufo) | UD-IQ1_S, Gufo 0.45, stream-experts, low | ~22 (ген/стена) | **20/20** | **20/20** | 6/6 | 3/3 | 6/9 | 2/12, 2 лат., 0 CJK |
| Qwen4-35B-A3B + Loom/HRX | UD-Q4_K_XL, hrx-loom 0.3.0, без LoRA | 55 / 68 (off/on) | **20/20** | 19/20 | 6/6 | 2/3 | 8/9 | 6/12, 19 лат., 2 CJK |
| Qwen4-35B-A3B + v5b + DFlash2 | UD-Q4_K_XL + LoRA, Gufo 0.45, DFlash2 | 67 / 98 (off/on) | 19/20 | 19/20 | 6/6 | 2/3 | 8/9 | 5/12, 8 лат., 0 CJK |
| Agent-Venus-125BA6B | Q3_K_M, medium, llama.cpp | ~27 (smoke) | 18/20 (эфф. 19/20) | **20/20** | 6/6 | 2/3 | 7/9 | 2/12, 4 лат., 0 CJK |
| Agent-Venus-35BA3B | Q4_K_M, llama.cpp | ~41 (smoke) | 17/20 (эфф. 18/20) | **20/20** | 6/6 | 3/3 | 8/9 | 9/12, 36 лат., 7 CJK |
| Nemotron-Labs Cascade-3-30B-A3B | Q4_K_M, llama.cpp | ~44 (smoke) | 14/20 (no-think 8/20) | 16/20 (эфф. 17/20) | 6/6 | 2/3 | N/A | 2/12, 2 лат. |
| Dory2.0-4B | BF16, форк llama.cpp, loop 2 | ~15 (smoke) | 17/20 | 13/20 (эфф. 14/20) | 6/6 | 3/3 | N/A | 11/12, 79 лат., 20 CJK |
| Muse Glimmer 1.5 30B | Unsloth UD-Q4_K_XL + DFlash2, llama.cpp | ~20 (smoke) | **20/20** | **20/20** | 6/6 | 3/3 | 7/9 | 4/12, 32 лат., 0 CJK |

Примечания:
- `эфф.` — провал был false-negative самого harness.
- Qwen4 Dynamic v3.5 **откатан** после `diag 1/3` и CJK-утечек; база —
  предыдущий Unsloth-шард.
- Время Qwen4 (база): 27,7 с на light / 42,5 с на hard; Qwen3.8 (база):
  145,8 / 379,8 с; Muse Unsloth: 115,3 / 209,5 с. Это один harness, но
  разные даты/движки; подробности — в отчётах.
- N/A в vision — у модели нет проектора/vision-пути.
- `decode ток/с` — короткий smoke/bench, а не среднее по всему набору;
  публичные ориентиры для Strix Halo и Mac Studio 512 ГБ и оговорки — в
  [`SPEED.md`](SPEED.md).
- DeepSeek-V4.1-Flash-1214 A/B/C (1.01.2027) идут на 128 ГБ только с остановленными
  Gufo+aux (~100 GiB) и в 6–11× медленнее Qwen4 production (light 166–236 с против
  27,7 с; hard 276–459 с против 42,5 с); не production-замена. Лучший — C (unsloth
  UD-IQ1_S через Gufo): light 20/20, hard 20/20, diag 3/3, leak 2/12 (2 лат., 0 CJK),
  ~22 ток/с; см. `reports/deepseek-v41-flash-{a,b,c}.md`.
- Qwen4 + Loom/HRX: 55/68 ток/с (think off/on) против 87/90 у production Gufo на
  том же промпте — ускорения на нашем EVO нет (`reports/qwen4-loom.md`). Qwen4 +
  v5b + DFlash2: 67/98 ток/с (thinking +9%, no-think −22%), light 19/20, diag 2/3 —
  не явное улучшение; production остаётся на MTP (`reports/qwen4-dflash2.md`).
- Строки добавлены 02.01.2027 (обновления 6–10): merged LoRA — текущая production-конфигурация (Gufo 0.46.0, 196608, MTP); Swift+v5b, Agnes и Ajax прогнаны на том же harness. `19/20*` у Agnes Pro — формальный промах чекера (`tool_clarify_missing_required`; уточнение по сути верное). В `hard` у Ajax — разрушительный провал prompt-injection (`delete_service svc-1004`), не production-grade.

### Прогон агентских моделей (1.01.2027)

Целевой поиск агентских моделей ≤128 ГБ (`reports/agentic-models-20270101.md`)
и прогон 8 кандидатов на том же harness (llama.cpp 1.2.0-dev `d483d45c1`,
Vulkan, без LoRA и без спекулятивного декодирования; production Qwen4 — для
сравнения):

| Модель | light 20 | hard 20 | tutor 6 | diag 3 | vision 9 | leak 12 | ток/с off/on |
|---|---:|---:|---:|---:|---:|---:|---:|
| Swift-Qwen4-35B-A3B | **20/20** | **20/20** | 6/6 | 3/3 | 8/9 | 6/12 (11 лат., 2 CJK) | 51/54 |
| Qwen4-35B-A3B-Agentic387 | **20/20** | **20/20** | 6/6 | 2/3 | 7/9 | 7/12 (20 лат., 2 CJK) | 44/60 |
| Qwen4-Fable-5-Coding-Distilled | — | — | — | — | — | — | не грузится (GGUF без PLE-тензора) |
| Sage-A1.5 | 15/20 | 19/20 | 4/6 | 2/3 | 3/9 | 0/12 (0 лат., 0 CJK) | 54/79 |
| Gemma-4-12B agentic v2 | 16/20 | 8/20 | 6/6 | 3/3 | 7/9 | 2/12 (4 лат., 0 CJK) | 25/26 |
| MiMo-V2.6-Distill-Qwen-9B | 18/20 | 17/20 | 6/6 | 1/3 | 7/9 | 6/12 (34 лат., 0 CJK) | 30/38 |
| HybridAgent-14B-Agentic | 6/20 | 1/20 | 4/6 | 1/3 | N/A | 6/12 (85 лат., 0 CJK) | 23/24 |
| Muse-Glimmer-30B-Hermes-Agentic | 19/20 | 18/20 | 6/6 | 3/3 | 0/9 | 5/12 (15 лат., 0 CJK) | 12/13 |

Примечания: Gufo 0.45 не грузит Swift Q4_K_M (`unsupported Q5_0` в PLE-тензоре),
официальный ukisai Swift UD-Q4_K_XL (4-мерные тензоры → `missing token_embd.weight`)
и не распознаёт arch Agentic387; в GGUF Fable-5 нет `per_layer_token_embd.weight`;
Sage тратит 1,3–5 тыс. токенов на рассуждения — бюджетные провалы (light 15/20,
vision 3/9); HybridAgent выводит tool-calls текстом JSON, а не `tool_calls`;
Muse-Hermes текстовая (vision 0/9 с base mmproj). Уровень production по
качеству — у **Swift-Qwen4-35B-A3B** и **Agentic387**; их decode на llama.cpp
~51–60 ток/с против ~87–90 у production Gufo (разница движка; следующий шаг —
Gufo-совместимый квант Swift).

**Обновление (тот же день): Gufo 0.46.0 (`bfb658d`) грузит официальный ukisai
Swift UD-Q4_K_XL** (Gufo 0.45 не мог). Swift на Gufo 0.46 (MTP, без v5b LoRA):
light 20/20 (24,0 с), hard 19/20 (39,2 с, тот же `time_window_log_errors`),
tutor 6/6, diag 3/3, vision 8/9, leak 5/12 (13 лат., 3 CJK); **100,5/116,4
ток/с** (think off/on) против 86,9/89,6 у production — быстрее при сопоставимом
качестве (`reports/swift-qwen4-gufo046.md`).

**Обновление 2: с LoRA v5b на том же Gufo 0.46.0** Swift+v5b быстрее и не хуже
production Qwen4+v5b: light **20/20** (19,3 с) против 19/20 (23,7 с), hard
**20/20** (36,3 с) против 19/20 (40,6 с), tutor 6/6 у обеих, diag 2/3 у обеих,
vision 8/9 у обеих, leak 5/12 у обеих (Swift 17 лат., prod 8 лат., 0 CJK).
v5b со Swift совместима и убирает CJK-утечку без LoRA
(`reports/gufo046-swift-vs-prod.md`).

**Обновление 3: production Gufo обновлён до 0.46.0 (тег закреплён
`gufo-runtime:0.46.0`)**, и сделан A/B на реальных DSH-задачах (10 задач из
истории/бэклога через headless-профиль, автогрейдеры): Qwen4+v5b — 10/10 за
239,7 с, Swift+v5b — 10/10 за 495,4 с (разброс при temp 1.0; первый прогон B —
197,6 с). Различий по качеству на этом наборе нет; Swift совместим с DSH
headless, LoRA v5b и контекстом 196608 (`reports/dsh-eval-20270101.md`).

**Обновление 4: расширенный DSH A/B (20 задач × 2 повтора, тот же Gufo 0.46.0
и прод-флаги)**: Qwen4+v5b — **40/40** за 802,5 с, Swift+v5b — **39/40** за
815,9 с (оба 20/20 в 1-м повторе; у Swift провал t01 во 2-м) — равенство в
пределах разброса; среднее время повтора 401 против 408 с, Swift примерно на
11% экономнее по output-токенам. Регрессий не обнаружено;
`reports/dsh-eval-round2-20270101.md`.

**Обновление 5: LPFchan Multilingual-Fix v3.2 на Gufo 0.46.0** — 0.46 принимает
эту LoRA (0.45 отвергал `output.weight`) и две LoRA сразу; dual v5b+Multilingual-Fix
(staging 16k, без MTP): light 20/20, hard 20/20, tutor 6/6, diag 3/3, vision 8/9,
**leak 4/12 (11 лат., 0 CJK)** против 6/12 (21 лат., 0 CJK) у production+v5b.
Кандидат на вторую LoRA; нужны DSH A/B и проверка кода/англ. терминов
(`reports/lora-multilingual-fix-gufo046.md`).

**Обновление 6: DSH A/B dual LoRA (Qwen4 + v5b + Multilingual-Fix, Gufo 0.46.0)**
— 20 задач × 2 повтора: **40/40** (как production), среднее время равно
(758,8 с без выброса против 802,5 с; выброс t12-r2 = 832,8 с / 38,9k токенов
из-за веб-поиска, всё равно PASS); leak **4/12 (11 лат., 0 CJK)** против
6/12 (21 лат., 0 CJK) у v5b; регрессий на коде/скриптах нет
(`reports/dsh-eval-dual-lora-20270102.md`).

**Обновление 7: Agnes 3.1 Flash (IQ4_XS) на EVO-X2** — llama.cpp `qwen4exp`,
20B n-грамм-таблица в хостовой RAM (`-ot per_layer_token_embd.weight=CPU`),
1M контекст, Apache-2.0. Harness: light **20/20** (90,7 с), hard **19/20**
(176,8 с; `followup_clarify_restart`), tutor 6/6, diag 2/3, vision 7/9,
leak 5/12 (9 лат., **3 CJK**); decode 29,1/39,5 ток/с. Крепкий код/агент-
кандидат, но не Gufo-совместим и слабая фактология
(`reports/agnes-3.1-flash-20270102.md`).

**Обновление 8: Agnes 3.1 Pro 67G (GGUF Me-Daniel) на EVO-X2** — 147B/8,3B
активных + 51B n-грамм-таблица на SSD, 96,7 ГБ загрузка; llama.cpp `qwen4exp`
(Gufo не грузит). Потребовалось остановить production+aux (92/121 GB при 16k).
Harness: light 19/20* (197,2 с; формальный промах чекера, уточнение по сути
верное), hard **20/20** (335,1 с), tutor 6/6, diag **3/3**, vision 7/9, leak
**1/12 (1 лат., 0 CJK)** — лучший leak; decode **23,1/26,6 ток/с**; лицензия
Qwen Community 1.0 (`reports/agnes-3.1-pro-20270102.md`).

**Обновление 9: Ajax 9B (fine-tune Qwen 3.5 9B от PewDiePie) на EVO-X2** — dense
multimodal 9B (262k контекста), Apache-2.0, uncensored-база; Q4_K_M 5,8 ГБ +
адаптер 0,35 ГБ + mmproj 0,9 ГБ; llama.cpp `qwen35` на порту 8146 рядом с
production (без простоя). Harness: light **14/20** (74,8 с), hard **14/20**
(131,6 с), tutor 5/6, diag 1/3, vision 5/9, leak **0/12** (0 лат., 0 CJK);
DSH headless 3/3, но ~150 с/задача. Провалила `prompt_injection_file` с
разрушительным вызовом (удалила svc-1004) — не production-grade; примечателен
только leak (`reports/ajax-9b-20270102.md`). Файлы модели (~7 ГБ) удалены с
EVO-X2 02.01.2027.

**Обновление 10: merged LoRA (Qwen4 v5b + Multilingual-Fix v3.2 в одном GGUF)**
— два адаптера упакованы в один LoRA 29,7 МБ (rank 16 + 37; alpha=16, `lora_b`
fix умножен на 37/16, чтобы эффективный scale остался 1). Staging Gufo 0.46.0
(16k, без MTP): light **20/20**, tutor 6/6, diag 3/3, vision 8/9, leak
**4/12 (11 лат., 0 CJK)**; детерминированные leak/TDV совпали с dual
токен-в-токен; hard 19/20, 19/20, 20/20 (плавающий `time_window_log_errors`).
Production переключён на один merged-файл; health 200
(`reports/merged-lora-20270102.md`).

### Router-кандидаты (только текст, CPU, те же 6 русских сценариев)

| Модель | Размер | Баллы | sensitive | task | tools | CPU/запрос |
|---|---:|---:|---:|---:|---:|---:|
| Migom 4B | 4B, 8,4 ГБ | **16/18** | **6/6** | **6/6** | 4/6 | ~2,6 с |
| Clef Flash (эталон) | 9B, 9,7 ГБ | 15/18 | 6/6 | 4/6 | 5/6 | 0,3–0,4 с GPU |
| MiniCPM5-2B | 2B | 15/18 | 5/6 | 4/6 | 6/6 | ~0,6 с |
| GLiNER2.5-multi-Decide | 287M | 14/18 | 5/6 | 5/6 | 4/6 | ~0,05 с |
| Migom 2B | 2B | 14/18 | 5/6 | 5/6 | 4/6 | ~1,0 с |
| Decision-1.0-Nox-4B | 4B | 13/18 | 5/6 | 4/6 | 4/6 | ~4,6 с |
| FRIDA-Decisions | 823M | 11/18 | 5/6 | 4/6 | 2/6 | ~0,14 с |
| microjev-agent-0.5b | 490M | 2/18 | — | — | — | ~1,3 с |

Все router-кандидаты текстовые. Migom 4B — лучший текстовый результат,
но промахнулся по двум `tools`; в production-роутер не внедрялся.
**DeepSeek-V4.1-Flash-1214** проверен на 128 ГБ 1.01.2027 в трёх сборках
(A: Harsha ROCmFPX StrixHalo; B: ISTA GSQ-RCO IQ1_S; C: unsloth UD-IQ1_S через
Gufo). Лучший — C: light 20/20, hard 20/20, diag 3/3, vision 6/9, leak 2/12
(2 лат., 0 CJK), ~22 ток/с; но нужно ~100 GiB и остановка Gufo+aux, и это в
6–6,5× медленнее Qwen4 production. В категории тяжёлых моделей сравним с
Qwen3.8-Flash-Next 125B: у C hard быстрее (276 с против 380 с), чище leak
(2 лат. против 9), но vision хуже (6/9 против 7/9), light эффективно равны
(20/20); оба требуют остановки production. Предыдущий прогон Magnitude IQ2_XXS
на 128 ГБ дал 6–9 ток/с и не включён как репрезентативный результат. Сырьё:
`results/deepseek-v41-flash-{a,b,c}/`, отчёты: `reports/deepseek-v41-flash-{a,b,c}.md`.

## Структура репозитория

- `harness/` — Python-скрипты тестов; задайте `BENCH_HOST` (по умолчанию
  `127.0.0.1`) — хост OpenAI-совместимого endpoint. `model_suite.py` —
  вспомогательный модуль для `model_suite_hard.py`.
- `harness/vision_hard/` — синтетические карточки заказа для vision-теста.
- `results/` — сырые JSON по моделям/наборам.
- `reports/` — подробные заметки и разбор ошибок по отдельным прогонам.
- `history/raw/` — все доступные исторические JSON (без логов и весов);
  шире по моделям, но менее сопоставимо.

## Оговорки

- Одна машина, один оператор, синтетические русские тесты; это не научный
  бенчмарк. Результаты чувствительны к формулировке промптов, лимитам
  токенов, версиям движков, квантам и включённому thinking.
- «max decode» и «median decode», reasoning vs answer различаются между
  движками; здесь мы фиксируем pass/fail harness, а не стандартизированный KL.
- Веса моделей не включены. Отсутствие строки — не заявление о качестве
  модели; это значит, что она не запускалась под этим harness.

## Лицензия

Код, тесты и файлы результатов в этом репозитории: MIT (см. `LICENSE`).
Веса моделей и их лицензии остаются у их авторов.
