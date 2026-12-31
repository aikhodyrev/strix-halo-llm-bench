# Muse Glimmer 1.5 30B Unsloth UD-Q4_K_XL: полный прогон (31.12.2026)

Проверка Unsloth-кванта после вопроса «а Muse мы брали оригинал?»:
у нас был `ggml-org/Muse-Glimmer-1.5-30B-GGUF` Q4_K_M 19,2 ГБ.
Теперь — `unsloth/Muse-Glimmer-1.5-30B-GGUF`:

- `Muse-Glimmer-1.5-30B-UD-Q4_K_XL.gguf` — 15,69 ГБ (Dynamic, near-lossless
  из INT4/NVFP4 QAT по описанию Unsloth);
- `dflash-Muse-Glimmer-1.5-30B-Q4_K_M.gguf` — 1,88 ГБ;
- `mmproj-Muse-Glimmer-1.5-30B-Q8_0.gguf` — 2,06 ГБ.

Запуск: `llama-server` 1.2.0-dev `d483d45c1` (Vulkan), `-ngl 99 -c 16384
-np 1 -t 8 --jinja --reasoning-effort low --spec-type draft-dflash2
-ctk q8_0 -ctv q8_0 --flash-attn on`, порт 8146. Gufo не останавливался;
aux (`vl`, `gemma4`, `berrylm`, `sd-server-image`) останавливались и
восстановлены; staging остановлен.

## Сравнение

| Тест | Unsloth UD-Q4_K_XL | ggml-org Q4_K_M (прошлый) | Qwen4 production |
|---|---:|---:|---:|
| light 20 | **20/20** (115,3 с) | 19/20 (153,0 с) | 20/20 (27,7 с) |
| hard 20 | **20/20** (209,5 с) | 20/20 (240,2 с) | 19/20 (42,5 с) |
| tutor 6 | **6/6** (1412 ток.) | 6/6 (1431) | 6/6 |
| diag 3 | **3/3** (3737) | 3/3 (3892) | 3/3 |
| vision 9 | **7/9** (929) | 7/9 (835) | 8/9 |
| leak_check | 4/12, **32 лат.**, 0 CJK | 6/12, 51 лат., 0 CJK | 6/12, 21 лат., 0 CJK |

## Разбор

- **Light 20/20** — Unsloth-квант исправил `tool_unavailable_rejection`
  (старый Muse вызывал `get_service_status("weather")`); время 115 с против
  153 с, т.е. ~25% быстрее.
- **Hard 20/20** — как и старый Muse, лучше Qwen4 (19/20); 209,5 с против
  240,2 с (~13% быстрее), но всё равно ~4,9× медленнее Qwen4.
- **Tutor/diag 6/6 и 3/3** — без изменений.
- **Vision 7/9** — как у старого Muse: карточка 1 без `AB-4127`, карточка 3
  `EF-2271` → `EP-2271`; у Qwen4 8/9.
- **Leak** — 4/12 против 6/12 и 32 латинских слова против 51; CJK 0 у обоих.
- **Скорость** — Unsloth-квант меньше (15,7 vs 19,2 ГБ) и на нашем стенде
  на ~13–25% быстрее старого ggml-org Q4_K_M, но dense 30B всё равно
  в ~4,2–4,9× медленнее Qwen4. Smoke ~19,6 ток/с.

## Вывод

Unsloth `UD-Q4_K_XL` — **лучше ggml-org Q4_K_M**: light 20/20 вместо
19/20, меньше и быстрее (на 13–25%), leak чище, остальное на том же уровне.
Это не делает Muse заменой Qwen4 по скорости (по-прежнему ~4–5× медленнее),
но если держать Muse как второе мнение для сложных задач, **нужно брать
именно Unsloth-квант**. Модель (~20 ГБ) оставлена на EVO-X2 до решения.

Сырьё: `light-muse-unsloth.json`, `hard-muse-unsloth.json`,
`tutor-diag-vision-muse-unsloth.json`, `leak-muse-unsloth.json`,
`leak-muse-unsloth.txt`, `server.log`;
`shared: bench/2026-12-31/raw/muse-glimmer-unsloth/`.
