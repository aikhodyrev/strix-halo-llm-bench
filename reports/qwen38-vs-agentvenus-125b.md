# Qwen3.8-Flash-Next 125B (база) vs Agent-Venus-125BA6B (31.12.2026)

Релевантное сравнение: Agent-Venus-125BA6B — файнтюн базы
**Qwen3.8-Flash-Next 125B**. Сравниваем с установленной на EVO-X2 базой:
`~/models/qwen38-ud-q4kxl/` (UD-Q4_K_XL, 105 GiB + mmproj BF16,
DFlash2 не использовался), стандартный `llama-server` 1.2.0-dev
`d483d45c1`, тот же harness, alias `qwen4-35b`, порт 8146,
`-ngl 99 -c 16384 -np 1 -t 8 --jinja --image-min-tokens 1024`.
На время обоих прогонов останавливались `gufo-qwen4` и все aux; после
восстановлены, production health `ok`. Agent-Venus-125B тестировался
в Q3_K_M с `reasoning_effort=medium`; база — в Q4_K_XL без
`reasoning_effort` (в её шаблоне этого параметра нет).
Таким образом, у базы выше квант (Q4 vs Q3), но больше вес (105 GiB
против 90 GiB) и нет medium-ограничения reasoning.

| Тест | Qwen3.8-Flash-Next (база, Q4_K_XL) | Agent-Venus-125B (Q3_K_M, medium) |
|---|---:|---:|
| light 20 | **19/20**, эффективно 20/20 (145,8 с) | 18/20, эффективно 19/20 (148,8 с) |
| hard 20 | **20/20** (379,8 с) | **20/20** (242,4 с) |
| tutor 6 | **6/6**, explained 6/6 | **6/6**, explained 6/6 |
| diag 3 | **3/3** | 2/3 (лимит 1400 ток.) |
| vision 9 | **7/9** | **7/9** |
| leak_check (12 рус.) | 2/12, 9 лат., 0 CJK | 2/12, 4 лат., 0 CJK |

Детали:

- **light**: у базы единственный fail — `tool_clarify_missing_required`,
  ответ «Подскажите, пожалуйста, имя сервиса, статус которого нужно
  проверить?»; чекер ищет «какой/уточн/назови/каком/какого», это
  false-negative, эффективно 20/20. У Agent-Venus реальный fail
  `multi_tool` (только `get_service_status`, без `read_logs`) и
  бюджетный `russian_explain` (`finish=length` при 1300 токенах).
- **hard**: обе 20/20; Agent-Venus быстрее (242 с против 380 с), но
  у него Q3 вместо Q4 и medium вместо дефолтного reasoning.
- **tutor**: обе 6/6 с объяснениями. **diag**: база 3/3, Agent-Venus
  2/3 — третий ответ упёрся в 1400 токенов.
- **vision**: у обеих 7/9 и одинаковые ошибки: карточка 1 без номера
  `AB-4127` и карточка 3 — `EF-2271` прочитан как `LP-2271`.
- **leak**: обе 2/12 и 0 CJK; у Agent-Venus меньше латинских слов
  (4 против 9), у базы латиница — `XI`, `DC/AC`, `text`.
- **Скорость**: smoke базы ~16 ток/с (Q4_K_XL, 105 GiB), Agent-Venus
  ~27 ток/с (Q3_K_M, 90 GiB); на hard база заметно медленнее.

## Вывод

Сравнение с Qwen4 было менее релевантным: Agent-Venus-125B — файнтюн
Qwen3.8-Flash-Next. На одинаковом harness и стенде **Agent-Venus-125B
не показывает выигрыша над базой**: база лучше на light (эффективно
20/20 против 19/20) и diag (3/3 против 2/3), равна на hard (20/20),
tutor (6/6) и vision (7/9); Agent-Venus лишь чуть чище по латинским
словам в leak (4 против 9 при равных 2/12). Учитывая, что база при этом
в Q4_K_XL, а Agent-Venus в Q3_K_M, преимущество файнтюна на нашем
наборе не подтверждается. Карточка Agent-Venus заявляет лидерство на
17/20 специализированных capability-бенчмарках — вероятно, его сильные
стороны лежат в MCP/computer-use/agentic-coding, а не в наших коротких
бытовых наборах; для их проверки нужен отдельный агентный/coding-стенд.
Для production ни база, ни Agent-Venus-125B не подходят: обе требуют
~90–105 GiB и остановки Gufo; Qwen4-35B+v5b остаётся рабочей лошадкой.

Сырьё: `light-qwen38base.json`, `hard-qwen38base.json`,
`tutor-diag-vision-qwen38base.json`, `leak-qwen38base.json`,
`leak-qwen38base.txt`, `server.log`;
`shared: bench/2026-12-31/raw/qwen38-flash-next/`.
