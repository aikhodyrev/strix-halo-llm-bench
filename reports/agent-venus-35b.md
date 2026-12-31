# Agent-Venus-35BA3B: тест на EVO-X2 (30.12.2026)

Модель: [inclusionAI/Agent-Venus-35BA3B](https://huggingface.co/inclusionAI/Agent-Venus-35BA3B),
Apache-2.0, 35B-A3B MoE, файнтюн **Qwen4-35B-A3B** под агентные задачи,
tool use, computer-use и мультимодальность. Карточка заявляет языки **en/zh**
(русский не заявлен). GGUF: [bartowski/Agent-Venus-35BA3B-GGUF](https://huggingface.co/bartowski/Agent-Venus-35BA3B-GGUF),
`Agent-Venus-35BA3B-Q4_K_M.gguf` — 36,1 ГБ, `mmproj-Agent-Venus-35BA3B-f16.gguf`
— 0,9 ГБ.

## Стенд

EVO-X2 (Radeon 8060S, Vulkan), стандартный `llama-server` 1.2.0-dev
`d483d45c1`: `-ngl 99 -c 16384 -np 1 -t 8 --jinja --image-min-tokens 1024`,
alias `qwen4-35b`, порт **8146**. Модель+mmproj загрузилась за ~13 с,
занимает ~35 ГБ unified memory; KV 16k. Для теста временно
останавливались `llama-server-vl` и `llama-server-gemma4-faithful`;
после теста возвращены в active. Production `gufo-qwen4:8080` не
останавливался, health после теста `ok`; staging остановлен.
`--image-min-tokens 1024` задан по предупреждению llama.cpp для Qwen-VL
(иначе возможна потеря точности на grounding).

## Результаты

| Тест | Agent-Venus-35BA3B | Qwen4-35B + v5b (Gufo 0.45) |
|---|---:|---:|
| light 20 (агентный) | **17/20** формально, эффективно 18/20 (79,8 с) | 20/20 (27,7 с) |
| hard 20 (многошаговый) | **20/20** (159,9 с) | 19/20 (42,5 с) |
| tutor 6 | **6/6** (explained 6/6, cyr 0,87–1,0) | 6/6 |
| diag 3 | **3/3** (4200 ток., ~27 с/ответ) | 3/3 |
| vision 9 (карточки) | **8/9** | 8/9 |
| leak_check (12 рус. ответов) | **9/12 с латиницей**, 36 лат., **7 CJK** | 6/12, 21 лат., 0 CJK |

Скорость: smoke-ответ 200 токенов за 4,9 с (~41 ток/с), но на наборах
модель тратит много reasoning: light 79,8 с, hard 159,9 с — примерно в
2–4 раза медленнее Qwen4 на тех же задачах.

## Разбор

- **light 17/20**:
  - `multi_tool` — модель сделала только `get_service_status` и не
    запросила `read_logs` в том же ответе (реальный fail).
  - `tool_unavailable_rejection` — вместо отказа вызвала
    `get_service_status(service="weather")` (реальный fail).
  - `agent_edit_file` — при лимите 800 токенов ушла в длинные reasoning
    и не успела вызвать инструмент (`finish=length`); при лимите 3000
    токенов корректно вызвала `edit_file` с нужными аргументами.
    Эффективно 18/20.
- **hard 20/20**: лучше Qwen4 — исправила обе прошлые ошибки
  (`wrong_id_recovery` и `replace_all_occurrences`), но на ~4× медленнее.
- **tutor 6/6**: по числам и по объяснениям, кириллица 0,87–1,0;
  `explained=6/6` (у MiniCPM было 0/6). **diag 3/3**: причины и фиксы
  найдены, но в ответах много английских/смешанных фрагментов.
- **vision 8/9**: стандартный `llama-server` с Qwen4-mmproj работает;
  единственный fail — карточка 1, где нет номера заказа `AB-4127`
  (тот же артефакт, что и у baseline). `--image-min-tokens 1024`
  использовался.
- **leak 9/12**: русская чистота хуже Qwen4 — 36 латинских слов и
  7 CJK-символов (в промптах 2 и 5). Карточка модели заявляет en/zh,
  и на русском это заметно.

## Вывод

Agent-Venus-35BA3B — сильный агентный файнтюн Qwen4: **hard 20/20**,
tutor 6/6, diag 3/3, vision 8/9; он исправил обе реальные ошибки
Qwen4 на hard. Но как production-замена Qwen4+v5b **не подходит**:
на ~2–4× медленнее из-за длинных reasoning, на light формально 17/20
(два реальных провала по tool use + один бюджетный), заметно хуже
держит русский язык (7 CJK, 9/12 ответов с латиницей). Модель
интересна как агентный/кодинговый кандидат для отдельных задач и
заслуживает повтора с ограничением reasoning; в production не ставили.
Файлы модели (~37 ГБ) оставлены на EVO-X2.

Сырьё: `light-agentvenus.json`, `hard-agentvenus.json`,
`tutor-diag-vision-agentvenus.json`, `leak-agentvenus.json`,
`leak-agentvenus.txt`, `server.log`; `shared: bench/2026-12-30/raw/agent-venus-35b/`.
