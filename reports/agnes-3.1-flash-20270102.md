# Agnes 3.1 Flash (IQ4_XS) на EVO-X2 (02.01.2027)

Проверка **Agnes-AI/Agnes-3.1-Flash** (Apache-2.0; языковая MoE 42B/4.4B
активных + 20B n-грамм-таблица в хостовой RAM + 0.9B MTP + 0.45B vision;
1M контекст) — кандидата из поста neuro_channel/3408. Скачан GGUF
**Preyazz/Agnes-3.1-Flash-GGUF IQ4_XS** (35,78 ГБ) + `mmproj-F16` (0,9 ГБ) в
`~/models/agnes31/`.

Стенд: стандартный **llama.cpp 1.2.0-dev `d483d45c1`** (Vulkan; arch `qwen4exp`
уже поддерживается), порт 8146, alias `qwen4-35b`, `-ngl 999 -fa on
-ot "per_layer_token_embd.weight=CPU" -c 16384 -np 1 -t 8 --jinja
--image-min-tokens 1024`, `--mmproj mmproj-Agnes-3.1-Flash-F16.gguf`.
Production `gufo-qwen4` (8080) не трогался; aux останавливались на время теста
и подняты; health 8080/8082/8133/8134 = 200, 8146 закрыт.

## Результаты

| Тест | **Agnes 3.1 Flash** | Qwen4+v5b (prod Gufo) | Swift+v5b (Gufo 0.46) | Swift+v5b (llama.cpp) |
|---|---:|---:|---:|---:|
| light 20 | **20/20** (90,7 с) | 20/20 (27,7 с) | 20/20 (19,3 с) | 20/20 (61,3 с) |
| hard 20 | **19/20** (176,8 с) | 19/20 (42,5 с) | 20/20 (36,3 с) | 20/20 (111,9 с) |
| tutor 6 | **6/6** (1664 ток.) | 6/6 | 6/6 | 6/6 |
| diag 3 | 2/3 (i1, бюджет 1400) | 3/3 | 2/3 | 3/3 |
| vision 9 | 7/9 (AB-4127 нет; EF-2271 нет) | 8/9 | 8/9 | 8/9 |
| leak 12 (лат., CJK) | 5/12 (9, **3 CJK**) | 6/12 (21, 0) | 5/12 (17, 0) | 6/12 (11, 2) |
| decode smoke off/on | **29,1 / 39,5 ток/с** | 86,9 / 89,6 | 75,3 / 97,1 | 51,4 / 53,6 |

Детали:
- light 20/20. hard 19/20 — fail `followup_clarify_restart`: агент ответил
  «сервис auth-api не найден, проверьте service_id», не переспросив/не
  обратившись к списку сервисов; остальное прошло.
- tutor 6/6 (1664 ток.), diag 2/3 (i1 — обрезано бюджетом 1400, как у
  Agentic387/dual), vision 7/9 — карточки 1 и 3: не назвал номер заказа
  (вместо ответа рассуждения о парсинге картинки; mmproj F16 загружен).
- leak 5/12: 9 латинских слов (лучший результат по латинице среди всех —
  у Qwen4+v5b 21), но **3 CJK** (у production 0; без русской LoRA).
- Скорость: smoke 29/39,5 ток/с; Preyazz на том же Radeon 8060S (Vulkan)
  мерил tg128 ≈ 43–47 ток/с — у нас ниже (другой контекст/потоки/vision/
  бенч; не оптимизировали). Память: IQ4_XS 33,3 GiB, n-грамм-таблица ~10,5 GiB
  в хостовой RAM, GPU ~23 GiB; влезло вместе с production при остановленных
  aux (67 GB used / 121).
- В Gufo она, судя по всему, не запустится (свой qwen4-extension, arch
  `qwen4exp` не поддерживается) — только llama.cpp.

## Вывод

Agnes 3.1 Flash — **крепкий кандидат под код/агентов**: на нашем harness
light 20/20, hard 19/20, tutor 6/6 — на уровне production Qwen4+v5b (и
лучше по латинице в leak — 9 слов, лучший результат), но: **3 CJK в ответах**
(нет русской LoRA), vision 7/9, diag 2/3, и скорость на llama.cpp
~29–40 ток/с против ~87–90 у production Gufo (движок не Gufo). Фактологию
авторы и сами называют слабой (AA-Omniscience non-halluc 28 против 80 у
Qwen4) — для репетитора/справочника без поиска скорее нет, для кодинг-агентов
— да. Как замена production в текущей конфигурации (Gufo) не годится;
возможна как отдельный инструмент/эксперимент на llama.cpp (несколько
кандидатов: попробовать Q5_K_M/Q6_K для меньших CJK, LoRA Multilingual-Fix
на неё не проверялась — она обучена под Qwen4, но vocab/tokenizer у Agnes
тот же Qwen4-токенизатор (248 320) — интересно проверить).

Сырьё: `quality/agnes31-20270102/` — `light-agnes31.json`, `hard-agnes31.json`,
`tutor-diag-vision-agnes31.json`, `leak-agnes31.json`, `smoke.txt`, логи.
