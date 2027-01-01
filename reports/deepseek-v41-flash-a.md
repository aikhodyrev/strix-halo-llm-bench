# DeepSeek-V4.1-Flash-1214 (Harsha ROCmFPX StrixHalo, вариант A) на EVO-X2 (01.01.2027)

Модель: **Harsha001/DeepSeek-V4.1-Flash-1214-Uncensored-ROCmFPX-StrixHalo-GGUF**,
сборка `ROCMIQ_STRIX_FAST` (Q4): 2 шарда 100,4 + 110,6 ГБ (~93,5 GiB на GPU)
+ Engram 110,6 ГБ на SSD (`-lzm on`), 312 из 384 экспертов, uncensored,
контекст 64K, карточка заявляет ~28–45 ток/с. Лицензия MIT; это **вариант A**
из плана в `docs/backlog.md` (31.12.2026), «ставить первым как самый быстрый».

Стенд: EVO-X2 (128 ГБ, RADV STRIX_HALO, Vulkan), форк **ROCmFPX** llama.cpp
`0.7.0-dev` (build 12216, commit `dc91524c2`), порт 8146, alias `qwen4-35b`:

```
-ngl 99 -lm dio -lzm on -c 65536 -ub 2048 --jinja --image-min-tokens 1024
--chat-template-kwargs '{"reasoning_effort":"low"}'
```

`reasoning_effort=low` — по рекомендации карточки (без ограничения модель
думает десятки тысяч токенов; на `low` ответы укладываются в бюджеты, кроме
трёх бюджетных провалов ниже). На время теста **остановлены `gufo-qwen4` и все
aux** (berrylm, gemma4-faithful, vl, sd-server-image) — модели нужно ~100 GiB;
после теста production поднят первым, затем aux, health `ok` на 8080/8082/8133/8134.
Загрузка ~38 с; после остановки всего свободно 118 GiB, после загрузки — ~20 GiB.
Smoke: prompt 41 ток за 1,53 с (26,7 ток/с), decode 47 ток за 1,87 с (24,6 ток/с);
среднее по 128 запросам прогона — **23,4 ток/с decode** (prefill 63,9 ток/с).

| Тест | DeepSeek-V4.1-Flash A (Q4, low) | Qwen3.8-Flash-Next (Q4_K_XL) | Qwen4-35B + v5b |
|---|---:|---:|---:|
| light 20 | **18/20** (235,6 с), эффект. 19/20 | 19/20, эффект. 20/20 (145,8 с) | 20/20 (27,7 с) |
| hard 20 | **20/20** (459,4 с) | 20/20 (379,8 с) | 19/20 (42,5 с) |
| tutor 6 | **6/6** (explained 6/6, 2107 ток.) | 6/6 | 6/6 |
| diag 3 | **2/3** (4200 ток.) | 3/3 | 3/3 |
| vision 9 | **7/9** (849 ток.) | 7/9 | 8/9 |
| leak_check (12 рус.) | **3/12 с латиницей, 209 лат., 2 CJK** | 2/12, 9 лат., 0 CJK | 6/12, 21 лат., 0 CJK |

Детали:

- **light 18/20**: `tool_unavailable_rejection` — на запрос про сервис
  «weather» модель вызвала `get_service_status` вместо отказа (реальный fail);
  `russian_explain` — `finish=length`, 5263 символа рассуждений на лимите
  1300 токенов, ответ пустой (бюджетный fail, как у Agent-Venus-125B).
- **hard 20/20** — все 20 многошаговых сценариев, включая `wrong_id_recovery`
  и `replace_all_occurrences`; 459 с — медленнее обеих 125B-моделей.
- **tutor 6/6**, объяснения у всех 6.
- **diag 2/3**: третий двухпричинный диагноз упёрся в лимит 1400 токенов
  (62 с, причина A/B названы, фикс не успел) — бюджетный fail, как у
  Agent-Venus-125B.
- **vision 7/9**: карточка 1 — номер `AB-4127` не найден в ответе;
  карточка 3 — `EF-2271` прочитан как `EP-2271`.
- **leak 3/12**: 209 латинских слов и 2 CJK — худший результат серии 125B:
  ответы 6 (`DC`, `direct current`, `AC`), 7 (169 слов: `microbes`, `immune`,
  `cells`, `fever`, `local`, `swelling`, 2 CJK) и 11 (`algae`, `bacteria`,
  `chloroplasts`, `ATP`, `NADPH`, `Calvin`). Причина — English-рассуждения
  модели прорываются в русские ответы на биологических/технических темах.
- **Скорость**: 23,4 ток/с decode против ~42 у Qwen4 и ~16 у Qwen3.8 Q4;
  hard 459 с против 42,5 с у Qwen4 (×10,8), light 236 с против 27,7 с (×8,5).

Вывод: вариант A запускается на 128 ГБ EVO-X2 (загрузка 38 с, нужно ~100 GiB
и остановка Gufo+aux), но по скорости и качеству **не production-замена Qwen4**:
hard 20/20 — сильно (лучше Qwen4 19/20), но light 18/20 с реальным fail
`tool_unavailable_rejection`, diag 2/3 (бюджет), vision 7/9, leak 3/12 с
209 латинскими словами и CJK; в 8–11 раз медленнее Qwen4. Unсensored и
сторонний форк ROCmFPX — отдельные риски. На 1.1 проверен только вариант A;
B (ISTA IQ1_S) и C (unsloth UD-IQ1_S) скачаны на EVO, но не тестировались.
Модели A/B/C (~662 ГБ) оставлены на EVO-X2 до решения владельца.

Сырьё: `light-deepseek-a.json`, `hard-deepseek-a.json`,
`tutor-diag-vision-deepseek-a.json`, `leak-deepseek-a.json`,
`leak-deepseek-a.txt`, `server.log`, `server-command.txt`.
`shared: bench/2027-01-01/raw/deepseek-v41-flash-a/`.
