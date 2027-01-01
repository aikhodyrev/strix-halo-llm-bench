# LPFchan/Qwen4-35B-A3B-Multilingual-Fix-LoRA v3.2 на Gufo 0.46.0 (01.01.2027)

Проверка LoRA, которую указал пользователь:
`LPFchan/Qwen4-35B-A3B-Multilingual-Fix-LoRA` (v3.2, 17,67 MiB, rank-37,
Apache-2.0). Она уже лежит на EVO: `~/models/loras/qwen4-multilingual-fix.gguf`
(18 527 744 Б, скачана 19.12). Трогает только `output.weight`; в llama.cpp
внедрялась 14.12 (латиница 18→13, CJK 4→0), но **Gufo 0.45 её отвергал**:
`output.weight has no declared site` (см. `docs/model-quality-2026-12-17.md`).

Проверено на **Gufo 0.46.0** (`bfb658d`), staging на 8146, модель
Qwen4-35B-A3B UD-Q4_K_XL + mmproj, context 16384, sessions 1, MTP off
(production на 8080 не трогался; aux останавливались на время теста и подняты;
health 8080/8082/8133/8134 = 200, 8146 закрыт).

## Результаты

| Вариант | light 20 | hard 20 | tutor 6 | diag 3 | vision 9 | leak 12 (лат., CJK) |
|---|---:|---:|---:|---:|---:|---:|
| Qwen4 + v5b (production, 0.45/0.46) | 20/20 | 19/20 | 6/6 | 3/3 | 8/9 | 6/12 (21, 0) |
| **Qwen4 + Multilingual-Fix** (0.46, staging) | — | — | — | — | — | **4/12 (17, 0)** |
| **Qwen4 + v5b + Multilingual-Fix** (0.46, staging) | **20/20** (40,6 с) | **20/20** (72,4 с) | **6/6** (1685) | **3/3** (4200) | **8/9** (513) | **4/12 (11, 0)** |

- Gufo 0.46 теперь **принимает** эту LoRA (`adapter_registered`, fingerprint
  `942cfc5a…`, ranks 37-37) — раньше 0.45 отвергал `output.weight`.
- Gufo 0.46 принимает **две LoRA одновременно**:
  `id=0 qwen4-ru-stylev5b-f16.gguf`, `id=1 qwen4-multilingual-fix.gguf`.
- Dual-вариант: light 20/20, hard 20/20 (у production на 0.45 hard 19/20 —
  `time_window_log_errors`), tutor 6/6, diag 3/3, vision 8/9 (карточка 1 без
  `AB-4127`), **leak 4/12, 11 лат., 0 CJK** — лучше production+v5b (6/12,
  21 лат., 0 CJK) и лучше одной Multilingual-Fix (4/12, 17 лат.).
- Оговорка: staging шёл с context 16384 и без MTP (флаги как в прежних
  staging-прогонах) — время 40,6/72,4 с не сравнивать напрямую с production
  (27,7/42,5 с при MTP/196k); качество/leak сравнимы с harness-прогонами.
- Риск LoRA: маска на выходе может глушить легитимные английские вкрапления
  (имена, бренды, код) — на DSH-задачах и коде надо проверить отдельно.

Вывод: это дешёвая (17,7 МБ) и совместимая с Gufo 0.46 добавка, которая
заметно чистит остаточную латиницу; **кандидат на добавление второй LoRA
в production** (unit: `--lora v5b --lora multilingual-fix`), но перед этим —
A/B на DSH-задачах (20 задач, 2 повтора) и проверка кода/английских терминов;
Swift-выбор не меняется (паритет; Swift+v5b остаётся на диске).

Сырьё: `quality/lora-multilingual-test/` — `leak-multifix.json`,
`leak-dual.json`, `light-dualmfix.json`, `hard-dualmfix.json`,
`tutor-diag-vision-dualmfix.json`, логи.
