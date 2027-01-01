# Swift-Qwen4-35B-A3B на Gufo 0.46.0 (01.01.2027, вечер)

Проверка кандидата **Swift-Qwen4-35B-A3B** на production-движке после того, как
Gufo 0.45.0 не смог загрузить ни bartowski Q4_K_M (`unsupported Q5_0` в PLE),
ни официальный ukisai UD-Q4_K_XL (`missing token_embd.weight` из-за
4-мерных тензоров). В GHCR есть тег **0.46.0** (`bfb658d`, Extension API
0.3.154) — поставили и проверили на нём.

Стенд: Gufo runtime **0.46.0**, rootless podman, порт 8146, alias `qwen4-35b`;
модель — **официальный** `ukisai/Swift-Qwen4-35B-A3B-GGUF` `UD-Q4_K_XL`
(2 шарда, 36,6 ГБ) + его `mmproj-BF16`; `--context 16384 --sessions 1
--speculative mtp`; **без LoRA v5b** (LoRA не подключалась). Загрузка
`load_completed` 7,2 с, weight ~26 ГБ. Gufo+aux останавливались на время
прогона; `gufo-qwen4` не трогали (aux остановлены, затем подняты; health
`ok` на 8080/8082/8133/8134, 8146 закрыт).

Скорость (промпт «эссе о чтении», max_tokens 300, temp 0.2):

| Движок / модель | think off | think on |
|---|---:|---:|
| **Swift на Gufo 0.46 (UD-Q4_K_XL, MTP)** | **100,5 ток/с** | **116,4 ток/с** |
| Production Qwen4+v5b на Gufo 0.45 (MTP) | 86,9 | 89,6 |
| Swift на llama.cpp (bartowski Q4_K_M) | 51,4 | 53,6 |

| Тест | Swift на Gufo 0.46 | Production Qwen4+v5b (Gufo 0.45) | Swift на llama.cpp |
|---|---:|---:|---:|
| light 20 | **20/20** (24,0 с) | 20/20 (27,7 с) | 20/20 (61,3 с) |
| hard 20 | **19/20** (39,2 с) | 19/20 (42,5 с) | 20/20 (111,9 с) |
| tutor 6 | **6/6** (1645 ток.) | 6/6 | 6/6 (1577) |
| diag 3 | **3/3** (4200 ток.) | 3/3 | 3/3 |
| vision 9 | **8/9** (542 ток.) | 8/9 | 8/9 |
| leak_check (12 рус.) | **5/12, 13 лат., 3 CJK** | 6/12, 21 лат., 0 CJK | 6/12, 11 лат., 2 CJK |

Детали: light 20/20; hard 19/20 — тот же известный fail `time_window_log_errors`
(4 вместо 3), как у production; tutor 6/6 (1645 ток.), diag 3/3; vision 8/9 —
карточка 1 без `AB-4127` (как у всех); leak 5/12 (13 лат., 3 CJK) — чуть хуже
production по CJK (у production 0), но латинских слов меньше (13 против 21).
Скорость на Gufo 0.46: **~100/116 ток/с** — быстрее production (86,9/89,6)
на ~15% (think off) и ~30% (think on), и это без LoRA v5b.

Вывод: **Gufo 0.46.0 грузит Swift; кандидат рабочий и быстрее production**
при сопоставимом качестве (light 20/20, hard 19/20 — тот же fail, tutor 6/6,
diag 3/3, vision 8/9). Отличия: нет v5b LoRA (русский стиль/чистота — leak
5/12 с 3 CJK против 6/12 21 лат. 0 CJK у production), поэтому следующий шаг —
сравнить Swift + v5b (если LoRA совместима с файнтюном) или принять без неё,
и только потом решать о переводе production на Swift/Gufo 0.46.

Сырьё: `light-swift-gufo.json`, `hard-swift-gufo.json`,
`tutor-diag-vision-swift-gufo.json`, `leak-swift-gufo.json`, `leak.log`,
`smoke.txt`, `server.log`.
