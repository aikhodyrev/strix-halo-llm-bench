# Агентские модели ≤128 ГБ: прогон 8 кандидатов на EVO-X2 (01.01.2027)

Проверка восьми агентских моделей, найденных целевым поиском
(`docs/model-search-agentic-20270101.md`), на нашем harness (light/hard/tutor/
diag/vision/leak). Движок — стандартный **llama.cpp 1.2.0-dev `d483d45c1`**
(Vulkan), порт 8146, alias `qwen4-35b`, `-ngl 99 -c 16384 -np 1 -t 8 --jinja
--image-min-tokens 1024` + mmproj там, где он есть. **Ни LoRA v5b, ни
спекулятивного декодирования (MTP/DFlash2)** в этих прогонах нет; production
Qwen4 (Gufo 0.45 + v5b + MTP) приведён для сравнения как есть.

Попытка поднять Qwen4-производные (Swift, Agentic387, Fable5) на Gufo 0.45
провалилась из-за форматов: Swift — `tensor per_layer_token_embd.weight has
unsupported format Q5_0`; Agentic387 — `No text provider found for model
architecture`; Fable5 — GGUF без `per_layer_token_embd.weight` (llama.cpp и
ROCmFPX: `tensor 'per_layer_token_embd.weight' not found`). Поэтому у Qwen4-
производных движок llama.cpp, а не Gufo, — прямое сравнение скорости с
production Gufo корректно только с оговоркой.

Production/aux: `gufo-qwen4` не останавливался; aux (berrylm, gemma4-faithful,
vl, sd-server-image) останавливались на время загрузки крупных моделей и
возвращались после; health 200 на 8080/8082/8133/8134; 8146 закрыт.
Каждая модель скачана в `~/models/agentic/<name>/` на EVO-X2 (~150 ГБ в
сумме; места хватает, свободно 776 ГБ).

## Сводка

| Модель | light 20 | hard 20 | tutor 6 | diag 3 | vision 9 | leak 12 (лат., CJK) | decode ток/с off/on | Примечание |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| **Swift-Qwen4-35B-A3B** | **20/20** (61,3 с) | **20/20** (111,9 с) | 6/6 (1577) | **3/3** | 8/9 (597) | 6/12 (11, 2) | 51,4 / 53,6 | Лучший: ≥ production по качеству; Gufo не грузит (Q5_0 PLE) |
| **Qwen4-35B-A3B-Agentic387** | **20/20** (57,0 с) | **20/20** (101,1 с) | 6/6 (1785) | 2/3 | 7/9 (626) | 7/12 (20, 2) | 43,9 / 59,9 | Второй; Gufo не распознал arch; diag 2/3 (бюджет) |
| Qwen4-35B-A3B-Fable-5-Coding-Distilled | — | — | — | — | — | — | — | **Не запускается:** в GGUF нет PLE-тензора, llama.cpp/ROCmFPX требуют его |
| **Sage-A1.5** | 15/20 (109,9 с) | 19/20 (97,5 с) | 4/6 (9432) | 2/3 | 3/9 (1080) | **0/12 (0, 0)** | 54,2 / 79,4 | Очень длинное thinking → бюджетные провалы (light 5, tutor 2, vision 6); `--reasoning-effort low` не помог — те же цифры |
| Gemma-4-12B agentic v2 | 16/20 (166,5 с) | 8/20 (901,6 с) | 6/6 (2597) | 3/3 | 7/9 (983) | 2/12 (4, 0) | 25,1 / 25,7 | Слабый tool-use на нашем harness (hard 8/20, 10-turn фейлы); mmproj взят от base gemma-4-12B-it |
| MiMo-V2.6-Distill-Qwen-9B | 18/20 (60,3 с) | 17/20 (127,4 с) | 6/6 (1443) | 1/3 | 7/9 (630) | 6/12 (34, 0) | 30,0 / 37,7 | Средне; diag 1/3 |
| HybridAgent-14B-Agentic | 6/20 (670,0 с) | 1/20 (1599,2 с) | 4/6 (4675) | 1/3 | N/A | 6/12 (85, 0) | 23,0 / 23,8 | Tool-calls не парсятся: выводит JSON в content, `tool_calls=[]`; mmproj нет |
| Muse-Glimmer-30B-Hermes-Agentic | 19/20 (243,9 с) | 18/20 (284,3 с) | 6/6 (927) | 3/3 | 0/9 (763) | 5/12 (15, 0) | 12,1 / 12,8 | Неплохо, но vision 0/9 (mmproj от base Muse не помог — «не читается», текстовая fine-tune) |
| *Production Qwen4-35B + v5b (Gufo 0.45, MTP)* | *20/20 (27,7 с)* | *19/20 (42,5 с)* | *6/6* | *3/3* | *8/9* | *6/12 (21, 0)* | *86,9 / 89,6* | *База сравнения* |

Детали по фейлам:
- **Swift**: light — все pass; hard — все pass (включая `time_window_log_errors`);
  vision 8/9 — карточка 1 без `AB-4127`; leak 6/12 (11 лат.): `accumulating/apl/induce`,
  `worth/loans` + 2 CJK, `DC/direct/current`, `NK`, `sunlight`, `CO`.
- **Agentic387**: light 20/20, hard 20/20; diag 2/3 — i1 упёрся в 1400 ток.;
  vision 7/9 — карточка 1 без `AB-4127`, карточка 3 `EF-2271` → `LF-2271`;
  leak 7/12 (20 лат., 2 CJK).
- **Sage-A1.5**: light 15/20 — 5 бюджетных (`no_tool_math`, `no_tool_plan`,
  `code`, `russian_explain`, `style_correction`; finish=length, 1300–5000
  символов reasoning); hard 19/20 — `wrong_id_recovery` (не сделал
  повторный `get_service_status`); tutor 4/6 (explained 1/6 — обрезано
  бюджетом 1600); diag 2/3 (бюджет 1400); vision 3/9 (бюджет 120 — ответ
  не успевает); leak 0/12 — идеально чисто (0 лат., 0 CJK). Повтор с
  `--reasoning-effort low` дал ровно те же цифры (флаг не меняет поведение
  на её шаблоне).
- **Gemma-4-12B agentic v2**: light 16/20 — `multi_tool`,
  `tool_unavailable_rejection`, `tool_restart_confirm`, `tool_nested_args`;
  hard 8/20 — 12 фейлов (в основном 10-шаговый лимит/инструменты не
  вызываются); tutor 6/6, diag 3/3; vision 7/9 — карточка 1 без `AB-4127`,
  карточка 3 `EF-2271` → `2271` (ммproj от base gemma-4-12B-it BF16, 175 МБ);
  leak 2/12 (4 лат.).
- **MiMo-9B**: light 18/20 — `tool_clarify_missing_required`,
  `tool_unavailable_rejection`; hard 17/20 — `wrong_id_recovery`,
  `count_log_errors`, `time_window_log_errors`; tutor 6/6; diag 1/3 (два
  бюджетных); vision 7/9 — `AB-4127` нет, `EF-2271` → `EP-22/1`; leak 6/12
  (34 лат.).
- **HybridAgent-14B**: light 6/20 — инструменты не парсятся (в content
  JSON, `tool_calls=[]`); hard 1/20; tutor 4/6 (explained 6/6 — объяснения
  есть, ответы неверны); diag 1/3; vision N/A (нет mmproj); leak 6/12
  (85 лат.). Похоже на несовместимость формата tool-calling с llama.cpp
  OpenAI-парсером; нужен отдельный шаблон/патч.
- **Muse-Glimmer-30B-Hermes-Agentic**: light 19/20 — `multi_tool` (только
  `get_service_status`, без `read_logs`); hard 18/20 — `wrong_id_recovery`,
  `replace_all_occurrences`; tutor 6/6; diag 3/3; vision 0/9 — на все
  карточки «номер/цена/дата не читается»; leak 5/12 (15 лат.).

## Выводы

1. **Два реальных кандидата — Swift-Qwen4-35B-A3B и Agentic387** (оба на базе
   Qwen4-35B-A3B): light 20/20 и hard 20/20. Swift лучше: diag 3/3, vision
   8/9, leak 6/12 (11 лат., 2 CJK) — фактически на уровне production
   (20/20, 19/20, 3/3, 8/9, 6/12/21 лат.) и даже лучше по hard (20/20 против
   19/20). Agentic387: diag 2/3, vision 7/9, leak 7/12 (20 лат., 2 CJK) —
   чуть слабее Swift.
2. **Скорость**: все на llama.cpp (~51–54 ток/с у Swift/Agentic387) против
   production Gufo ~87–90 (MTP). Разница движков, а не модели: Gufo 0.45
   не принимает GGUF Swift (Q5_0 в PLE) и не распознаёт arch Agentic387.
   Для честного сравнения скорости Swift нужно либо взять официальный
   GGUF `ukisai/Swift-Qwen4-35B-A3B-GGUF` (не gated; PLE-квант может быть
   совместим с Gufo), либо принять llama.cpp-движок.
3. **Sage-A1.5** — очень длинное thinking (по 1,3–5 тыс. токенов на простые
   задачи): на нашем harness с лимитами 700–1600 токенов даёт 15/20 light,
   4/6 tutor, 3/9 vision; при этом leak 0/12 и hard 19/20 — качество есть,
   но нужны большие бюджеты/другой harness. `--reasoning-effort low` не
   повлиял.
4. **Gemma-4-12B agentic v2** на нашем harness слабая по tool-use (hard 8/20):
   заявленный tau2-выигрыш не переносится на наши агентские задачи;
   tutor/diag/vision в порядке.
5. **MiMo-9B** — середняк (18/20, 17/20, diag 1/3), **HybridAgent-14B** —
   несовместимый формат tool-calls (6/20, 1/20), **Muse-Hermes** — неплохо
   (19/20, 18/20, diag 3/3), но медленно (12 ток/с) и vision 0/9.
6. **Fable-5 Coding Distilled** — GGUF без PLE-тензора, ни llama.cpp, ни
   ROCmFPX, ни Gufo не грузят; в отчёт как «не запущена (брак GGUF)».

Рекомендация: **Swift-Qwen4-35B-A3B** — главный кандидат (проверить на Gufo с
официальным GGUF и с v5b LoRA/без; сравнить скорость и качество), **Agentic387**
— второй. Остальные шесть — в архив (удалить с EVO после решения; пока лежат).
Production не менялся.

Сырьё: `light-*.json`, `hard-*.json`, `tutor-diag-vision-*.json` (или
`tutor-diag-hybrid14b.json`), `leak-*.json`, `*/smoke.txt`, `*/server.log`,
`SUMMARY.txt`.

## Swift на Gufo 0.45.0 (повторная проверка)

- bartowski Swift Q4_K_M: `unsupported format Q5_0` в `per_layer_token_embd.weight`;
- официальный `ukisai/Swift-Qwen4-35B-A3B-GGUF` UD-Q4_K_XL (2 шарда и
  `llama-gguf-split --merge`, `split.count=0`): `missing token_embd.weight` —
  в этом GGUF все тензоры 4-мерные (`token_embd.weight` Q8_0 [2048,248320,1,1]
  против 2D [2048,248320] у базового Qwen4); Gufo 0.45 их не находит;
- доступные образы Gufo (`latest`, `test-new`, `prod-0.45.0`) — все 0.45.0
  (`3b440f2`).

Итог: **Swift на Gufo 0.45.0 не запускается**; рабочий путь — llama.cpp
(результаты выше), либо совместимый квант/обновление Gufo.
