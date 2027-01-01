# DeepSeek-V4.1-Flash-1214 (unsloth UD-IQ1_S, вариант C) через Gufo на EVO-X2 (01.01.2027)

Модель: **unsloth/DeepSeek-V4.1-Flash-1214-GGUF**, `UD-IQ1_S` (233 ГБ):
4 шарда backbone (122,4 ГБ: 49,1 + 48,9 + 24,4) + Engram 110,6 ГБ (5-й шард)
+ mmproj BF16, все эксперты, 64K, MIT. Это **вариант C** плана в
`docs/backlog.md` — последний из трёх.

Стенд: **Gufo runtime 0.45.0** (`3b440f2`), расширение `deepseek41flash 0.7.0`
(встроено), контейнер `ghcr.io/gufo-org/toolboxes/gufo-runtime:latest`,
порт 8146, alias `qwen4-35b`:

```
gufo serve --host 0.0.0.0 --port 8146 llm \
  --model /models/deepseek-v41-flash-C/UD-IQ1_S/DeepSeek-V4.1-Flash-1214-UD-IQ1_S-00001-of-00005.gguf \
  --mmproj /models/deepseek-v41-flash-C/mmproj-BF16.gguf \
  --served-model-name qwen4-35b --context 65536 --sessions 1 \
  --reasoning-effort low --stream-experts
```

Gufo сам нашёл 4 backbone-шарда (113,47 GiB device-eligible) и Engram-шард 5;
загрузка `load_completed` **29,8 с**, затем посев кэша экспертов: 13 206 из
14 593 экспертов (91,42 GiB) за 26,4 с. Памяти: до загрузки свободно 119 GiB,
после — 13 GiB (кэш экспертов 91,51 GiB, остальное — dense + sessions).
Контейнер запускается **от обычного пользователя** (rootless podman, как
production-сервис): из-под root podman — «no ROCm-capable device is detected».
`--stream-experts` включает поточный кэш экспертов с SSD (93,7% попаданий
маршрутов, 54,54 MiB чтения/токен, 29,53 мс ожидания хоста/токен).
На время теста **остановлены `gufo-qwen4` и все aux**; после теста production
поднят первым, затем aux, health `ok` на 8080/8082/8133/8134; Gufo+aux не
работали ~20 мин (13:41–14:03 MSK), окно maintenance зарегистрировано и снято.

Скорость: 23 037 сгенерированных токенов на 125 запросов за 1067,3 с времени
запросов — **≈21,6 ток/с** (включая prefill, т.е. нижняя оценка); smoke:
83 токена за 5,2 с.

| Тест | DeepSeek-V4.1-Flash C (UD-IQ1_S, Gufo, low) | DeepSeek B (ISTA IQ1_S) | DeepSeek A (Harsha Q4) | Qwen4-35B + v5b |
|---|---:|---:|---:|---:|
| light 20 | **20/20** (165,7 с) | 19/20 (207,1 с) | 18/20, эфф. 19/20 (235,6 с) | 20/20 (27,7 с) |
| hard 20 | **20/20** (275,7 с) | 20/20 (353,7 с) | 20/20 (459,4 с) | 19/20 (42,5 с) |
| tutor 6 | **6/6** (explained 6/6, 1293 ток.) | 6/6 (1328) | 6/6 (2107) | 6/6 |
| diag 3 | **3/3** (4200 ток.) | 2/3 | 2/3 | 3/3 |
| vision 9 | **6/9** (1004 ток.) | 7/9 | 7/9 | 8/9 |
| leak_check (12 рус.) | **2/12, 2 лат., 0 CJK** | 5/12, 121 лат., 0 CJK | 3/12, 209 лат., 2 CJK | 6/12, 21 лат., 0 CJK |

Детали:

- **light 20/20** — впервые в серии DeepSeek: прошли и `tool_unavailable_rejection`
  (не вызывает инструмент для «weather»), и `russian_explain` (26,5 с).
- **hard 20/20** (275,7 с — быстрее A/B) — все многошаговые сценарии.
- **tutor 6/6** (1293 ток.), объяснения у всех 6.
- **diag 3/3** — единственный из трёх DeepSeek проходит третий двухпричинный
  диагноз в лимит 1400 токенов (A/B — 2/3).
- **vision 6/9**: карточка 1 — `AB-4127` не найден (ответ про Казань/склад),
  карточка 3 — `EF-2271` прочитан как `EP-2271`, карточка 3 — дата отгрузки
  `28.09.2026` не найдена (ответ про цену/количество). Хуже A/B (7/9).
- **leak 2/12**: только 2 латинских слова (`DC` в ответе 6, `CO` в ответе 11),
  0 CJK — лучший результат серии DeepSeek и лучше production Qwen4 (6/12, 21 лат.).
- Заявленный в backlog риск (баг Gufo 0.45 с первым длинным промптом, исправлен
  в 0.46) на наших наборах не проявился.

Вывод: **C — лучший из трёх вариантов DeepSeek-V4.1-Flash**: light 20/20
(против 19/20 у B и 18/20 у A), hard 20/20, tutor 6/6, diag 3/3 (A/B 2/3),
самый быстрый прогон (165,7/275,7 с против 207/354 у B и 236/459 у A), лучший
leak (2/12, 2 лат., 0 CJK); уступает A/B только по vision (6/9 против 7/9).
Но **не production-замена Qwen4**: требует ~100 GiB и остановки Gufo+aux,
в 6–6,5 раза медленнее Qwen4 (light 165,7 с против 27,7 с, hard 275,7 с против
42,5 с), vision 6/9 против 8/9; IQ1_S (1,5 bpw) — риск качества. Все три
варианта проверены; файлы A/B/C (~662 ГБ) лежат на EVO-X2 — решение (удалить
или оставить) за владельцем.

Сырьё: `light-deepseek-c.json`, `hard-deepseek-c.json`,
`tutor-diag-vision-deepseek-c.json`, `leak-deepseek-c.json`,
`leak-deepseek-c.txt`, `server.log`, `server-command.txt`.
`shared: bench/2027-01-01/raw/deepseek-v41-flash-c/`.
