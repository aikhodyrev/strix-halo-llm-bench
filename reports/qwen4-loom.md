# Qwen4-35B-A3B + Loom/HRX (loom-fun Qwen4-35B-A3B-UD-Q4_K_XL-loom) на EVO-X2 (01.01.2027)

Кандидат №1 из публичных замеров Strix Halo (см. `backlog.md` и публичный
`SPEED.md`): **loom-fun/Qwen4-35B-A3B-UD-Q4_K_XL-loom** — пакет Loom (`.loom`
программы + `model.json`) к тому же не изменённому GGUF
`unsloth/Qwen4-35B-A3B-GGUF` UD-Q4_K_XL (`400b9113`), что и в production, но
через движок **hrx-loom** (IREE), а не Gufo/llama.cpp. Пакет ~0.02 ГБ;
веса взяты локально (`--origin quantized=...`), скачаны только недостающие
MTP-драфтер (2,0 ГБ, `unsloth ... MTP/mtp-Qwen4-35B-A3B-Q8_0.gguf`) и DFlash2
(0,42 ГБ, `loom-fun/Qwen4-35B-A3B-dflash2-GGUF` Q8_0).

Стенд: `~/loomvenv` (Python 3.14), **hrx-loom 0.3.0** (`e2c41a7`), `loom-fetch
huggingface:loom-fun/Qwen4-35B-A3B-UD-Q4_K_XL-loom:vision-mtp`, запуск:
`loom-serve --model=~/loom/qwen4-loom '--device=amdgpu://?completion_spin_ns=4294967295'
--pool_backing=fixed --listen=0.0.0.0:8146`. Загрузка ~10 с, к моменту ready
занято 54 ГиБ (пул fixed; по карточке 51,7 ГиБ idle / 68,2 ГиБ peak). Имя модели
у Loom — `loom-fun-Qwen4-35B-A3B-UD-Q4_K_XL-loom`; харнессу пришлось подставить
его в копиях `agent_eval_suite.py`/`hard_dsh_suite.py` (для остальных — `--model`).
**LoRA v5b не подключена** (Loom-пакет — чистый base Qwen4-35B-A3B, без нашей
стилевой LoRA). На время теста остановлены `gufo-qwen4` и все aux (~10 мин,
14:15–14:26 MSK), после теста production и aux подняты, health `ok` на
8080/8082/8133/8134; окно maintenance зарегистрировано и снято.

Скорость (один и тот же промпт «эссе о чтении», `max_tokens=300`, temp 0.2,
`think` выключен/включён; production Gufo замерен сразу после восстановления
для сравнения):

| Движок | think off, ток/с | think on, ток/с |
|---|---:|---:|
| **Loom/HRX (base, без LoRA)** | **54,9** (226 ток. за 4,11 с) | **67,9** (300 ток. за 4,42 с) |
| Production Gufo Qwen4 + v5b (MTP) | 86,9 (219 ток. за 2,69 с) | 89,6 (300 ток. за 3,43 с) |
| Gufo + DFlash2 (см. REPORT §36) | 67,3 | 98,0 |

| Тест | Loom (base, без LoRA) | Qwen4 production + v5b (Gufo/MTP) |
|---|---:|---:|
| light 20 | **20/20** (38,8 с) | 20/20 (27,7 с) |
| hard 20 | **19/20** (80,8 с) | 19/20 (42,5 с) |
| tutor 6 | **6/6** (explained 6/6, 1987 ток.) | 6/6 |
| diag 3 | **2/3** (4200 ток.) | 3/3 |
| vision 9 | **8/9** (583 ток.) | 8/9 |
| leak_check (12 рус.) | **6/12, 19 лат., 2 CJK** | 6/12, 21 лат., 0 CJK |

Детали:

- **light 20/20** (38,8 с — медленнее production 27,7 с).
- **hard 19/20**: fail `conditional_restart_after_check` — проверил статус и
  логи (permission denied `token.key`), но рестарта не сделал
  (`restarted=[]`, `says=False`); 80,8 с против 42,5 с у production.
- **tutor 6/6**, объяснения у всех 6 (1987 ток.).
- **diag 2/3**: третий двухпричинный диагноз упёрся в 1400 токенов.
- **vision 8/9**: карточка 1 — `AB-4127` не найден («В карточке нет номера заказа»).
- **leak 6/12, 19 лат., 2 CJK**: ответы 1 (`Kaplan/abatible/pumped/storage`),
  4 (`flation`), 5 (`manageable/OsmAnd/Organic Maps/Gaia/GPS`), 7 (2 CJK + `NK`),
  9 (`propto/frac/lambda/approx`), 11 (`principally/CO/CO`).

Вывод: **Loom/HRX на нашем стенде не дал заявленного ускорения**: 55–68 ток/с
против 87–90 у production Gufo (MTP) на том же промпте; прогоны light/hard
медленнее (38,8/80,8 с против 27,7/42,5 с), hard 19/20 (тот же класс fail),
diag 2/3, leak чуть хуже (19 лат. + 2 CJK). Часть разницы может быть из-за
отсутствия v5b LoRA и другого профиля thinking, но по сырой скорости Loom
проигрывает однозначно. Причина расхождения с карточкой (98 ток/с): карточка
сравнивает Loom с llama.cpp (53), а не с Gufo 0.45 (MTP ~90); на нашем EVO
power mode/частота могли отличаться (карточка меряет в 123 W). Кандидат
отклонён для production; Gufo+v5b остаётся быстрее.

Сырьё: `light-loom.json`, `hard-loom.json`, `tutor-diag-vision-loom.json`,
`leak-loom.json`, `leak-loom.txt`, `server.log`, `server-command.txt`,
`harness/` (копия с подставленным id Loom).
`shared: bench/2027-01-01/raw/qwen4-loom/`.
