# Qwen4-35B-A3B + DFlash2 через Gufo на EVO-X2 (01.01.2027)

Кандидат №2 из публичных замеров Strix Halo (см. `backlog.md`, публичный
`SPEED.md`): замена MTP-драфтера на **DFlash2** для production-модели Qwen4.
Стенд: **Gufo runtime 0.45.0** (`3b440f2`), расширение `qwen4_35b_a3b 0.1.0`,
rootless podman от обычного пользователя, порт 8146; модель и LoRA — как в production:
`Gufo Qwen4-35B-A3B UD-Q4_K_XL` + `mmproj-BF16` + `v5b` LoRA, `--context 65536
--sessions 1 --speculative dflash2 --dflash-model ...DFlash2-Q4_K_M.gguf`.

Важно: DFlash2-драфтер из Loom-пакета (`loom-fun/Qwen4-35B-A3B-dflash2-GGUF`
Q8_0) Gufo **не принимает** — «not a DFlash GGUF». Нужен файл из
`gufo-org/Qwen4-35B-A3B-DFlash2-GGUF` (`Qwen4-35B-A3B-DFlash2-Q4_K_M.gguf`,
240,4 МБ, rev `66d7eb47`). С ним `load_completed` **8,5 с**,
`speculative=dflash2 draft_limit=7`. Останавливались `gufo-qwen4` и все aux
(~10 мин, 14:22–14:32 MSK), после теста production и aux подняты, health `ok`
на 8080/8082/8133/8134; окно maintenance зарегистрировано и снято.

Скорость (тот же промпт «эссе о чтении», `max_tokens=300`, temp 0.2):

| Движок | think off, ток/с | think on, ток/с |
|---|---:|---:|
| **Gufo Qwen4 + v5b + DFlash2** | **67,3** (206 ток. за 3,19 с; драфт 257, принято 71) | **98,0** (300 ток. за 3,14 с; драфт 332, принято 170) |
| Production Gufo Qwen4 + v5b (MTP) | 86,9 (219 ток. за 2,69 с) | 89,6 (300 ток. за 3,43 с) |
| Loom/HRX (base, без LoRA) | 54,9 | 67,9 |

| Тест | Qwen4+v5b+DFlash2 | Qwen4 production + v5b (MTP, Gufo) |
|---|---:|---:|
| light 20 | **19/20** (21,9 с) | 20/20 (27,7 с) |
| hard 20 | **19/20** (50,5 с) | 19/20 (42,5 с) |
| tutor 6 | **6/6** (explained 6/6, 1756 ток.) | 6/6 |
| diag 3 | **2/3** (4200 ток.) | 3/3 |
| vision 9 | **8/9** (481 ток.) | 8/9 |
| leak_check (12 рус.) | **5/12, 8 лат., 0 CJK** | 6/12, 21 лат., 0 CJK |

Детали:

- **light 19/20**: fail `tool_unavailable_rejection` — вызвал
  `get_service_status` для «weather» вместо отказа (у production на этом же
  наборе — 20/20; вероятно, вариативность сэмплирования при DFlash2).
- **hard 19/20**: fail `time_window_log_errors` — ответил «4» вместо 3; ровно
  тот же известный fail production Qwen4+v5b (см. `model-upgrades.md`).
- **tutor 6/6** (1756 ток.), **diag 2/3** (второй двухпричинный диагноз упёрся
  в 1400 токенов), **vision 8/9** (карточка 1 — `AB-4127` не найден).
- **leak 5/12, 8 лат., 0 CJK** — лучше production по числу латинских слов
  (8 против 21), но ответов с утечкой больше (5 против 6? production 6/12) —
  на уровне; CJK 0.

Вывод: DFlash2 **даёт прирост на thinking-режиме** (98,0 против 89,6 ток/с,
+9%) и ускоряет light-прогон (21,9 с против 27,7 с), но **медленнее без
thinking** (67,3 против 86,9) и на hard (50,5 с против 42,5 с); по качеству
equal-ish: тот же fail `time_window_log_errors`, но новый fail
`tool_unavailable_rejection` на light и diag 2/3 против 3/3. Это не явное
улучшение production; можно рассмотреть для сценариев с длинным thinking
(там выигрыш ~10%), но нужно следить за регрессом light/diag. Production
остаётся на Gufo+MTP.

Сырьё: `light-dflash2.json`, `hard-dflash2.json`,
`tutor-diag-vision-dflash2.json`, `leak-dflash2.json`, `leak-dflash2.txt`,
`server.log`, `server-command.txt`.
`shared: bench/2027-01-01/raw/qwen4-dflash2/`.
