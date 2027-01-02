# Merged LoRA: Qwen4 v5b + Multilingual-Fix v3.2 в одном GGUF (02.01.2027)

Цель: проверить вариант 1 — объединить два LoRA-адаптера production-модели
`Qwen4-35B-A3B` (`gufo-qwen4` на Gufo 0.46.0) в один LoRA-GGUF.

## Как собрано

- Исходники:
  - `~/models/loras/qwen4-ru-stylev5b-f16.gguf` — rank 16, alpha 16,
    160 тензоров: `attn_output`, `ffn_down_shexp`, `ssm_out`;
    SHA-256 `561064208f746f64f200f19d13bd39f090d8a22798de652f5b820d995353af74`.
  - `~/models/loras/qwen4-multilingual-fix.gguf` — rank 37, alpha 37,
    2 тензора: только `output.weight`;
    SHA-256 `b126f7b39ce909caab34ba9ab9eb5eb5d69d360bbd56f5367326f49e48979554`.
- Цели LoRA не пересекаются. В GGUF один `adapter.lora.alpha` на файл,
  llama.cpp считает `scale = alpha / rank`, поэтому выбран alpha=16 (v5b не
  тронут), а `lora_b` у `output.weight` Multilingual-Fix умножен на 37/16
  (max abs 4.8125 → 11.125, F16, без не-конечных значений). Эффективный
  масштаб обеих частей остаётся 1.
- Инструмент: `llama.cpp/gguf-py` (`GGUFWriter`), venv `~/hfvenv`
  (numpy 2.6.0); скрипт — `merge_loras.py` (рядом).
- Результат: `~/models/loras/qwen4-ru-stylev5b-multilingual-fix-f16.gguf`,
  29 680 512 Б, 162 тензора (160 от v5b + 2 от fix), metadata:
  `adapter.lora.alpha=16`, `general.type=adapter`, `adapter.type=lora`;
  SHA-256 `b3e8c7faea588e3bc2e9a16c39bb20df876cf04a4983209b618371c7f408a230`.

## Проверка на staging

Gufo 0.46.0, порт 8146, `--context 16384 --sessions 1`, без MTP, модель
`Qwen4-35B-A3B-UD-Q4_K_XL` + mmproj BF16, один `--lora` (merged).
На время теста останавливались aux (`llama-server-vl`, `llama-server-berrylm`,
`llama-server-gemma4-faithful`, `sd-server-image`), production `gufo-qwen4` на
8080 не трогался. После теста staging удалён, aux подняты, health
8080/8082/8133/8134 = 200.

Лог загрузки: `adapter_registered ranks=16-37 alpha=16 scale=1`,
`load_completed context_tokens=16384 speculative=off`.

| Тест | Merged (1 файл) | Dual (2 файла, staging 01.01) |
|---|---:|---:|
| light 20 | 20/20 (49,4 с) | 20/20 (40,6 с) |
| hard 20 | 19/20, 19/20, 20/20 (70–71 с) | 20/20 (72,4 с) |
| tutor 6 | 6/6 | 6/6 |
| diag 3 | 3/3 | 3/3 |
| vision 9 | 8/9 | 8/9 |
| leak 12 (лат., CJK) | 4/12 (11, 0) | 4/12 (11, 0) |

- **Детерминированные проверки (temperature=0):** leak и tutor/diag/vision
  совпали с двумя файлами токен-в-токен (leak-строки: одинаковые `tokens`,
  `latin_words`, `latin_sample`; TDV: одинаковые `got`/`ok`/`tokens`).
- **hard:** temperature 0.2, плавает на `time_window_log_errors` (2 раза
  19/20, 1 раз 20/20; ответ 4 вместо 3). У production Qwen4+v5b этот же
  тест тоже периодически даёт 19/20 — не выглядит регрессией от склейки.
- smoke (`smoke.py merged 8146`): think=False 54,9 ток/с, finish=stop;
  think=True 56,2 ток/с, finish=length (max_tokens 300) — ожидаемо.

## Статус

02.01.2027 по решению владельца production `gufo-qwen4` переключён на один
merged-файл: в юните две `--lora` заменены на
`--lora /models/loras/qwen4-ru-stylev5b-multilingual-fix-f16.gguf`; бэкап
прежнего (dual) юнита — `~/quality/lora-qwen4/gufo-qwen4.service.dual.bak.20270102`.
После restart под maintenance-silence: `gufo-qwen4` active, health
8080/8082/8133/8134 = 200, `adapter_registered ranks=16-37 alpha=16 scale=1`,
`load_completed context_tokens=196608 speculative=mtp`; smoke «Сколько будет
2+2?» → «Четыре» (reasoning 29 ток.). Сырьё: `light-merged.json`,
`hard-merged*.json`, `tutor-diag-vision-merged.json`, `leak-merged.json`,
`smoke.txt`; скрипт сборки — `merge_loras.py`.
