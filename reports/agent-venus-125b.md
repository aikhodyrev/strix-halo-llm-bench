# Agent-Venus-125BA6B: тест на EVO-X2 (31.12.2026)

Модель: [inclusionAI/Agent-Venus-125BA6B](https://huggingface.co/inclusionAI/Agent-Venus-125BA6B),
125B-A6B MoE, база Qwen3.8-Flash-Next, **Qwen Community License 1.0**,
image-text-to-text, языки карточки en/zh; агентный файнтюн под tool use
и computer-use. GGUF: `bartowski/Agent-Venus-125BA6B-GGUF`,
**Q3_K_M** — 89,6 GiB (3 части) + `mmproj-Agent-Venus-125BA6B-f16.gguf`
— 0,9 ГБ. Q4_K_M (115 GiB), Q3_K_M выбран из-за 128 ГБ памяти.

## Стенд и ограничение памяти

EVO-X2, 128 ГБ unified. 125B не помещается рядом с production Gufo:
Q4_K_M — 115 GiB, минимальный IQ1_S — 68,8 GiB, а с production и
остановленными aux свободно только ~68 GiB. По решению владельца на
время теста **остановлен `gufo-qwen4` и все aux**; после теста Gufo
поднят первым, затем aux, health `ok`. Gufo был недоступен ~20 минут.

Сервер: стандартный `llama-server` 1.2.0-dev `d483d45c1`,
`-ngl 99 -c 16384 -np 1 -t 8 --jinja --image-min-tokens 1024`
и `--chat-template-kwargs '{"reasoning_effort":"medium"}'`, alias
`qwen4-35b`, порт 8146. Default `reasoning_effort=xhigh` на smoke-тесте
потратил 300 токенов только на reasoning и не дал финального ответа,
поэтому тесты шли с **medium**. Загрузка 125B Q3_K_M ~28 с; после
остановки всего свободно ~119 GiB, после загрузки — ~29 GiB
(модель+mmproj+KV ~90 GiB).

## Результаты

| Тест | Agent-Venus-125B (Q3_K_M, medium) | Agent-Venus-35B (Q4_K_M) | Qwen4-35B + v5b |
|---|---:|---:|---:|
| light 20 | **18/20** (148,8 с) | 17/20 (18 эффект.) | 20/20 (27,7 с) |
| hard 20 | **20/20** (242,4 с) | 20/20 (159,9 с) | 19/20 (42,5 с) |
| tutor 6 | **6/6**, explained 6/6 | 6/6 | 6/6 |
| diag 3 | **2/3** (4200 ток.) | 3/3 | 3/3 |
| vision 9 | **7/9** | 8/9 | 8/9 |
| leak_check (12 рус.) | **2/12 с латиницей**, 4 лат., **0 CJK** | 9/12, 36 лат., 7 CJK | 6/12, 21 лат., 0 CJK |

Smoke: ~27 ток/с при medium; light 148,8 с, hard 242,4 с. 125B заметно
медленнее 35B и Qwen4 из-за размера и reasoning.

## Разбор

- **light 18/20**: `multi_tool` — вызвала только `get_service_status`,
  не `read_logs` (реальный fail); `russian_explain` — `finish=length`
  при лимите 1300 токенов (reasoning 4725 символов), т.е. бюджетный
  false negative; эффективно 19/20.
- **hard 20/20**: все задачи прошли, включая `wrong_id_recovery` и
  `replace_all_occurrences`; но суммарно 242,4 с.
- **tutor 6/6**: числа, объяснения и кириллица в порядке,
  `explained=6/6`, 2105 токенов. **diag 2/3**: третий ответ ушёл в
  лимит 1400 токенов и не успел фикс.
- **vision 7/9**: fails — карточка 1 без номера заказа `AB-4127`
  (как у baseline и 35B) и карточка 3, где `EF-2271` прочитан как
  `LP-2271`. Остальные поля верны; mmproj работает в llama-server.
- **leak 2/12**: 4 латинских слова (`CD`, `CD`, `MHC`, `lambda`),
  0 CJK — лучший результат по русской чистоте среди 125B/35B/Qwen4
  (у 35B было 9/12, 36 лат., 7 CJK; у Qwen4 — 6/12, 21 лат., 0 CJK).
- Vision/язык: карточка заявляет en/zh, но фактически русский у 125B
  заметно чище, чем у 35B.

## Вывод

Agent-Venus-125BA6B — самый сильный агентный результат в серии:
hard 20/20, light 18/20 (эффективно 19/20), tutor 6/6, чистая русская
лексика (leak 2/12, 4 лат., 0 CJK). Но он **не production-замена
Qwen4+v5b**: требует ~90 GiB и остановки production Gufo, использует
Q3_K_M вместо Q4, в 3–6× медленнее, vision 7/9 (хуже 35B/Qwen4 из-за
ошибки OCR `LP-2271`), diag 2/3 (бюджет). Это модель для отдельного
мощного агентного стенда, а не для постоянного сервиса на EVO-X2 вместе
с Gufo. В production не ставили; файлы (~91 GiB) оставлены на EVO-X2.

Сырьё: `light-agentvenus125.json`, `hard-agentvenus125.json`,
`tutor-diag-vision-agentvenus125.json`, `leak-agentvenus125.json`,
`leak-agentvenus125.txt`, `server.log`, `server-medium.log`;
`shared: bench/2026-12-31/raw/agent-venus-125b/`.
