# DeepSeek-V4.1-Flash-1214 (ISTA-DASLab GSQ-RCO IQ1_S, вариант B) на EVO-X2 (01.01.2027)

Модель: **ISTA-DASLab/DeepSeek-V4.1-Flash-1214-GSQ-RCO-GGUF**, сборка `IQ1_S`
(1,50 bpw): backbone 103,84 ГБ в 5 шардах + Engram `IQ4_NL` 110,6 ГБ (`--ple`,
читается с SSD) + mmproj BF16, все 384 эксперта, без uncensored, 64K, MIT.
Карточка заявляет 98,9% качества базы на своих бенчмарках (уровень рассуждений
50). Это **вариант B** из плана в `docs/backlog.md` (31.12.2026).

Стенд: **стандартный llama.cpp** `1.2.0-dev` build 566, commit `d483d45c1`
(Vulkan), порт 8146, alias `qwen4-35b`:

```
-ngl 99 -lzm on -c 65536 -ub 2048 --jinja \
--reasoning on --reasoning-effort 50
```

`--reasoning-effort 50` — настройка, с которой меряла карточка ISTA (low=50).
`-lzm on` **обязателен**: с дефолтным `auto` Engram-тензоры читались в RAM и
загрузка падала в OOM (kill на ~50 с, `total-vm` 210 ГБ); с `-lzm on` таблица
Engram остаётся на диске (mmap), загрузка **~42 с**. На время теста
**остановлены `gufo-qwen4` и все aux** (berrylm, gemma4-faithful, vl,
sd-server-image) — свободно 119 GiB до загрузки, 18 GiB после. После теста
production поднят первым, затем aux, health `ok` на 8080/8082/8133/8134;
gufo+aux не работали ~23 мин (13:13–13:36 MSK), окно maintenance было
зарегистрировано. Smoke: prompt 41 ток за 2,2 с (18,6 ток/с), decode 23 ток
за 1,8 с (12,2 ток/с — короткий ответ); среднее по 125 запросам прогона —
**20,1 ток/с decode**, prefill 88,9 ток/с.

| Тест | DeepSeek-V4.1-Flash B (IQ1_S, 50) | DeepSeek-V4.1-Flash A (Q4, low) | Qwen4-35B + v5b |
|---|---:|---:|---:|
| light 20 | **19/20** (207,1 с) | 18/20, эффект. 19/20 (235,6 с) | 20/20 (27,7 с) |
| hard 20 | **20/20** (353,7 с) | 20/20 (459,4 с) | 19/20 (42,5 с) |
| tutor 6 | **6/6** (explained 6/6, 1328 ток.) | 6/6 (2107 ток.) | 6/6 |
| diag 3 | **2/3** (4200 ток.) | 2/3 | 3/3 |
| vision 9 | **7/9** (743 ток.) | 7/9 | 8/9 |
| leak_check (12 рус.) | **5/12, 121 лат., 0 CJK** | 3/12, 209 лат., 2 CJK | 6/12, 21 лат., 0 CJK |

Детали:

- **light 19/20**: единственный fail — `tool_unavailable_rejection`: на
  запрос про сервис «weather» модель вызвала `get_service_status` вместо отказа
  (реальный fail, тот же, что у A). `russian_explain` прошёл (38,8 с).
- **hard 20/20** — все 20 многошаговых сценариев (353,7 с).
- **tutor 6/6**, объяснения у всех 6 (1328 токенов — заметно короче, чем у A).
- **diag 2/3**: третий двухпричинный диагноз упёрся в лимит 1400 токенов
  (68,9 с, причины A/B названы, фикс не успел) — бюджетный fail.
- **vision 7/9**: карточка 1 — номер `AB-4127` не найден; карточка 3 —
  `EF-2271` прочитан как `LR-2271`.
- **leak 5/12**: 121 латинское слово, 0 CJK; ответы 1 (`pumped`, `storage`),
  3 (11 слов: `dynastic`, `marriages`, `consolidation`, `Kievan`, `Rus`),
  6 (22: `DC`, `HVDC`, `AC`), 7 (82: `microbes`, `molecules`, `complement`,
  `antigens`, `antibodies`, `neutralization`), 11 (4: `CO`, `text`,
  `rightarrow`). По числу ответов хуже A (5/12 против 3/12), но меньше
  латинских слов (121 против 209) и нет CJK (у A — 2).
- **Скорость**: 20,1 ток/с decode в среднем (A — 23,4); light 207 с против 236 с,
  hard 354 с против 459 с — прогоны быстрее A (короче рассуждения/ответы).
  Против Qwen4-35B: light ×7,5, hard ×8,3 медленнее.

Вывод: вариант B (ISTA IQ1_S, все 384 эксперта, без uncensored) лучше A:
light 19/20 против 18/20 (единственный fail — тот же `tool_unavailable_rejection`),
hard/tutor/diag/vision равны, прогоны быстрее; ценою более частой протечки
латиницы (5/12 против 3/12), но без CJK. Как и A, **не production-замена
Qwen4**: нужно ~100 GiB и остановка Gufo+aux, light с реальным fail, diag 2/3,
vision 7/9, в 7,5–8,3 раза медленнее Qwen4; IQ1_S (1,5 bpw) — заметный риск
качества на длинных задачах. Обязательный флаг `-lzm on` (иначе OOM при
загрузке). C (unsloth UD-IQ1_S) скачан, но не тестировался; файлы A/B/C
(~662 ГБ) лежат на EVO-X2.

Сырьё: `light-deepseek-b.json`, `hard-deepseek-b.json`,
`tutor-diag-vision-deepseek-b.json`, `leak-deepseek-b.json`,
`leak-deepseek-b.txt`, `server.log`, `server-command.txt`.
`shared: bench/2027-01-01/raw/deepseek-v41-flash-b/`.
