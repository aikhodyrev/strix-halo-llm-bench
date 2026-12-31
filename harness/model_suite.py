#!/usr/bin/env python3
"""Набор тестов «под роль»: тьютор, консультант, диагностика, длинный контекст, зрение.

Запускается с рабочей машины, ходит по HTTP к llama.cpp на EVO-X2.
    python3 model_suite.py --port 8080 --model qwen4-35b --tag qwen4 --suites tutor,consult,diag,long
    python3 model_suite.py --port 8082 --model qwen3-vl --tag vl --suites vision
"""
import argparse
import base64
import json
import os
import re
import time
import urllib.request

TUTOR = [
    ("У Пети было 240 рублей. Он купил 3 тетради по 35 рублей и ручку за 48 рублей. "
     "Сколько денег у него осталось?", "87"),
    ("Поезд прошёл 180 км за 3 часа. С какой скоростью он ехал?", "60"),
    ("Найди площадь прямоугольника со сторонами 12 см и 7 см.", "84"),
    ("В классе 30 учеников, 40% из них девочки. Сколько девочек?", "12"),
    ("Реши уравнение 5x - 7 = 23. Чему равен x?", "6"),
    ("Сколько будет 2/3 от 90?", "60"),
    ("Чему равно среднее арифметическое чисел 4, 9, 11, 16?", "10"),
    ("Товар стоил 800 рублей, скидка 15%. Сколько он теперь стоит?", "680"),
]

CONSULT = [
    ("Вклад 50 000 рублей под 8% годовых с капитализацией раз в год. Сколько будет через 2 года?",
     "58320"),
    ("Сколькими способами можно расставить 5 разных книг на полке?", "120"),
    ("Вероятность попадания 0,7. Какова вероятность ровно одного попадания из двух выстрелов, в процентах?",
     "42"),
    ("Сколько существует трёхзначных чисел, делящихся на 7?", "128"),
    ("Через сколько лет сумма удвоится при 10% годовых без капитализации?", "10"),
    ("Сколько диагоналей у правильного 12-угольника?", "54"),
    ("Чему равна сумма внутренних углов выпуклого 15-угольника в градусах?", "2340"),
    ("Поезд длиной 120 метров проходит мимо столба за 6 секунд. Какова его скорость в км/ч?", "72"),
    ("Сколько минут между 10:45 и 14:20?", "215"),
    ("Если 3 в степени x равно 81, чему равен x?", "4"),
    ("Чему равен log по основанию 3 от 243?", "5"),
    ("Чему равна площадь круга радиусом 7 при pi = 3,14? Ответ числом.", "153.86"),
]

DIAG = [
    ("dmesg:\n[Sun Dec 13 13:52:14 2026] Out of memory: Killed process 312904 (llama-server) "
     "total-vm:56305876kB, anon-rss:38937056kB\n"
     "free -g: total 121, used 107, free 0, available 13\n"
     "systemctl status llama-server: Active: failed (Result: oom-kill)",
     ["памят", "oom"], ["лимит", "memorymax", "swap", "контекст", "квант", "ngl", "освобод"]),
    ("llama-server --port 8130: error while binding: Address already in use\n"
     "fuser 8130/tcp: 310553 311002\n"
     "systemctl status llama-server: Active: activating (auto-restart)",
     ["порт", "address already in use", "занят"], ["fuser", "kill", "останов", "убир", "systemctl stop"]),
    ("completion.chunk error: No space left on device\n"
     "df -h /: /dev/mapper/ubuntu--vg-ubuntu--lv 1.8T 1.8T 0 100%\n"
     "du -sh ~/models: 1.6T",
     ["место", "no space", "диск"], ["удал", "чист", "перенес", "модел", "лог"]),
]

LONG_NEEDLES = [
    ("код резервного канала", "ZX-4471"),
    ("предельная температура стойки", "61,4"),
    ("код тестового стенда", "kestrel-9"),
]

CARDS = [
    (1, [("номер заказа", "AB-4127"), ("цену в рублях", "84900"), ("город", "казань")]),
    (2, [("номер заказа", "CD-9034"), ("цену в рублях", "27450"), ("количество штук", "7")]),
    (3, [("номер заказа", "EF-2271"), ("цену в рублях", "6890"), ("дату отгрузки", "28.09.2026")]),
]

HERE = os.path.dirname(os.path.abspath(__file__))
VISION_DIR = os.environ.get("SUITE_VISION_DIR") or os.path.join(HERE, "vision")
NUM = re.compile(r"-?\d+(?:[.,]\d+)?")


def post(base, payload, timeout=1800):
    req = urllib.request.Request(base + "/v1/chat/completions",
                                 data=json.dumps(payload).encode(),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.load(r)


def ask(base, model, messages, max_tokens=900):
    t0 = time.time()
    d = post(base, {"model": model, "messages": messages,
                    "max_tokens": max_tokens, "temperature": 0})
    dt = time.time() - t0
    m = d["choices"][0]["message"]
    text = (m.get("content") or "") or (m.get("reasoning_content") or "")
    u = d.get("usage", {}) or {}
    return text, u.get("completion_tokens") or 0, u.get("prompt_tokens") or 0, dt


def norm(s):
    s = s.lower().replace("ё", "е")
    for ch in ("\u2010", "\u2011", "\u2012", "\u2013", "\u2014", "\u2212"):
        s = s.replace(ch, "-")
    s = s.replace(" ", "").replace("\u00a0", "").replace("\u202f", "")
    return s.replace("*", "").replace("`", "")


ANSWER_MARK = re.compile(r"(?i)ответ\s*[:\u2014-]\s*")


def answer_num(text):
    """Число из финального «Ответ: …»; если маркера нет — последнее число текста."""
    best = None
    for m in ANSWER_MARK.finditer(text):
        best = m
    if best:
        tail = text[best.end():best.end() + 200]
        n = NUM.findall(tail.replace(" ", "").replace("\u00a0", ""))
        if n:
            return n[0].replace(",", ".")
    return last_num(text)


def last_num(text):
    nums = NUM.findall(text.replace(" ", "").replace("\u00a0", ""))
    return nums[-1].replace(",", ".") if nums else ""


def cyr_share(text):
    letters = [c for c in text if c.isalpha()]
    if not letters:
        return 0.0
    return sum(1 for c in letters if "а" <= c.lower() <= "я") / len(letters)


def suite_tutor(base, model):
    rows = []
    for i, (q, want) in enumerate(TUTOR, 1):
        text, tok, pt, dt = ask(base, model,
                                [{"role": "system", "content": "Ты помогаешь школьнику. Объясняй по шагам, по-русски. "
                                  "В конце ответа обязательно отдельная строка «Ответ: число»."},
                                 {"role": "user", "content": q}], max_tokens=2000)
        got = answer_num(text)
        try:
            ok = abs(float(got) - float(want)) < 1e-6
        except Exception:
            ok = False
        explained = (tok >= 60 or "шаг" in text.lower()) and cyr_share(text) > 0.35
        rows.append({"i": i, "ok": ok, "got": got, "want": want, "tokens": tok,
                     "sec": round(dt, 1), "explained": explained, "cyr": round(cyr_share(text), 2),
                     "trunc": tok >= 1900})
    return {"rows": rows, "acc": sum(r["ok"] for r in rows), "n": len(rows),
            "explained": sum(r["explained"] for r in rows),
            "tokens": sum(r["tokens"] for r in rows)}


def suite_consult(base, model):
    rows = []
    for i, (q, want) in enumerate(CONSULT, 1):
        text, tok, pt, dt = ask(base, model,
                                [{"role": "system", "content": "Отвечай одним числом, без пояснений."},
                                 {"role": "user", "content": q}], max_tokens=2000)
        got = last_num(text)
        try:
            ok = abs(float(got) - float(want)) < 0.01
        except Exception:
            ok = False
        rows.append({"i": i, "ok": ok, "got": got, "want": want, "tokens": tok, "sec": round(dt, 1),
                     "trunc": tok >= 1140})
    return {"rows": rows, "acc": sum(r["ok"] for r in rows), "n": len(rows),
            "tokens": sum(r["tokens"] for r in rows)}


def suite_diag(base, model):
    rows = []
    for i, (log, causes, fixes) in enumerate(DIAG, 1):
        text, tok, pt, dt = ask(base, model,
                                [{"role": "system", "content": "Ты инженер. Определи причину сбоя и предложи, что сделать."},
                                 {"role": "user", "content": "Вот выдача с сервера. Что случилось и что делать?\n\n" + log}],
                                max_tokens=1800)
        t = text.lower()
        cause = any(c in t for c in causes)
        fix = any(f in t for f in fixes)
        rows.append({"i": i, "cause": cause, "fix": fix, "ok": cause and fix,
                     "tokens": tok, "sec": round(dt, 1)})
    return {"rows": rows, "acc": sum(r["ok"] for r in rows), "n": len(rows),
            "tokens": sum(r["tokens"] for r in rows)}


def build_long_doc():
    """Собирает документ ~100k символов из наших же markdown-файлов и вставляет иголки."""
    src = []
    for name in ("docs/access-map.md", "docs/agents-plan.md", "docs/disaster-recovery.md",
                 "docs/backup-matrix.md", "docs/restic-backup.md"):
        p = os.path.join(HERE, "..", "shared", name)
        if os.path.exists(p):
            src.append(open(p, encoding="utf-8").read())
    text = "\n\n".join(src)
    if len(text) < 60000:
        text = (text + "\n\n") * 3
    text = text[:65000]
    marks = [0.12, 0.5, 0.88]
    parts = []
    prev = 0
    for (q, ans), pos in zip(LONG_NEEDLES, marks):
        cut = int(len(text) * pos)
        parts.append(text[prev:cut])
        parts.append(f"\n\nСЛУЖЕБНАЯ ПОМЕТКА: {q} — {ans}.\n\n")
        prev = cut
    parts.append(text[prev:])
    return "".join(parts)


def suite_long(base, model, doc_path):
    doc = open(doc_path, encoding="utf-8").read()
    rows = []
    for q, want in LONG_NEEDLES:
        text, tok, pt, dt = ask(base, model,
                                [{"role": "system", "content": "Отвечай по документу кратко, только факт."},
                                 {"role": "user", "content": f"Документ:\n{doc}\n\nВопрос: {q}?"}],
                                max_tokens=200)
        ok = norm(want) in norm(text)
        rows.append({"q": q, "want": want, "ok": ok, "got": text[-80:],
                     "prompt_tokens": pt, "tokens": tok, "sec": round(dt, 1)})
    return {"rows": rows, "acc": sum(r["ok"] for r in rows), "n": len(rows),
            "prompt_tokens": rows[0]["prompt_tokens"] if rows else 0,
            "tokens": sum(r["tokens"] for r in rows)}


def img_b64(path):
    with open(path, "rb") as f:
        return base64.b64encode(f.read()).decode()


def suite_vision(base, model):
    rows = []
    for idx, questions in CARDS:
        path = os.path.join(VISION_DIR, f"card{idx}.png")
        b64 = img_b64(path)
        for q, want in questions:
            text, tok, pt, dt = ask(base, model,
                                    [{"role": "user", "content": [
                                        {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{b64}"}},
                                        {"type": "text", "text": f"На изображении карточка заказа. Назови {q}. Ответь коротко."},
                                    ]}], max_tokens=120)
            ok = norm(want) in norm(text)
            rows.append({"card": idx, "q": q, "want": want, "ok": ok,
                         "got": text[-70:], "tokens": tok, "sec": round(dt, 1)})
    return {"rows": rows, "acc": sum(r["ok"] for r in rows), "n": len(rows),
            "tokens": sum(r["tokens"] for r in rows)}



EXTRACT_FIELDS = {
    1: {"order_id": "AB-4127", "price_rub": "84900", "city": "Казань", "qty": None, "date": None},
    2: {"order_id": "CD-9034", "price_rub": "27450", "city": "Пермь", "qty": "7", "date": None},
    3: {"order_id": "EF-2271", "price_rub": "6890", "city": "Тула", "qty": None, "date": "28.09.2026"},
}

EXTRACT_PROMPT = ("Извлеки данные с карточки заказа и верни ТОЛЬКО JSON без пояснений и без markdown, "
                  'ровно с такими ключами: {"order_id": строка, "price_rub": число, '
                  '"city": строка, "qty": число или null, "date": "ДД.ММ.ГГГГ" или null}')


LOOKALIKE = str.maketrans({
    "а": "a", "в": "b", "с": "c", "е": "e", "н": "h", "к": "k", "м": "m",
    "о": "o", "р": "p", "т": "t", "у": "y", "х": "x",
    "А": "A", "В": "B", "С": "C", "Е": "E", "Н": "H", "К": "K", "М": "M",
    "О": "O", "Р": "P", "Т": "T", "У": "Y", "Х": "X",
})


def _lk(x):
    return norm(str(x)).translate(LOOKALIKE)


def parse_json(text):
    t = text.strip()
    t = re.sub(r"^```(?:json)?|```$", "", t, flags=re.M).strip()
    m = re.search(r"\{.*\}", t, flags=re.S)
    if not m:
        return None
    try:
        return json.loads(m.group(0))
    except Exception:
        return None


def suite_extract(base, model):
    rows = []
    for idx, want in EXTRACT_FIELDS.items():
        path = os.path.join(VISION_DIR, f"card{idx}.png")
        b64 = img_b64(path)
        text, tok, pt, dt = ask(base, model,
                                [{"role": "user", "content": [
                                    {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{b64}"}},
                                    {"type": "text", "text": EXTRACT_PROMPT},
                                ]}], max_tokens=300)
        data = parse_json(text)
        valid = data is not None
        expected = {k: v for k, v in want.items() if v is not None}
        hit = 0
        if valid:
            for k, v in expected.items():
                got = data.get(k)
                if got is None:
                    continue
                if k == "price_rub":
                    try:
                        hit += abs(float(got) - float(v)) < 0.5
                    except Exception:
                        pass
                elif k == "qty":
                    hit += str(got).strip() == v
                else:
                    hit += _lk(got) == _lk(v) or _lk(v) in _lk(got)
        rows.append({"card": idx, "valid_json": valid, "fields_ok": hit,
                     "fields_total": len(expected), "tokens": tok, "sec": round(dt, 1),
                     "raw_tail": text[-90:]})
    valid_n = sum(r["valid_json"] for r in rows)
    hit = sum(r["fields_ok"] for r in rows)
    total = sum(r["fields_total"] for r in rows)
    return {"rows": rows, "valid_json": valid_n, "valid_total": len(rows),
            "fields_ok": hit, "fields_total": total,
            "recall_pct": round(100 * hit / total, 1) if total else 0,
            "tokens": sum(r["tokens"] for r in rows)}


SUITES = {"tutor": suite_tutor, "consult": suite_consult, "diag": suite_diag,
          "long": suite_long, "vision": suite_vision,
          "extract": suite_extract}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, required=True)
    ap.add_argument("--model", required=True)
    ap.add_argument("--tag", required=True)
    ap.add_argument("--host", default=os.environ.get("BENCH_HOST", "127.0.0.1"))
    ap.add_argument("--suites", default="tutor,consult,diag,long")
    ap.add_argument("--long-doc", default=os.path.join(HERE, "vision", "long_doc.txt"))
    a = ap.parse_args()
    base = f"http://{a.host}:{a.port}"

    result = {"tag": a.tag, "port": a.port, "model": a.model, "suites": {}}
    for name in [s.strip() for s in a.suites.split(",") if s.strip()]:
        print(f"--- {name} ---", flush=True)
        if name == "long":
            doc = build_long_doc()
            if not os.path.exists(a.long_doc):
                open(a.long_doc, "w", encoding="utf-8").write(doc)
            res = suite_long(base, a.model, a.long_doc)
        else:
            res = SUITES[name](base, a.model)
        result["suites"][name] = res
        print(json.dumps({k: v for k, v in res.items() if k != "rows"}, ensure_ascii=False), flush=True)
    out = f"{HERE}/suite-{a.tag}.json"
    with open(out, "w") as f:
        json.dump(result, f, ensure_ascii=False, indent=1)
    print("saved", out)


if __name__ == "__main__":
    main()
