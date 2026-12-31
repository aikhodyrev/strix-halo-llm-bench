#!/usr/bin/env python3
"""Усиленные различающие наборы: 6 тьюторских задач, 3 шумных/двухпричинных
диагностики и 3 фото-карточки с наклоном/бликом/шумом.
"""
import argparse
import base64
import json
import os
import time
import urllib.request

import model_suite as ms

HERE = os.path.dirname(os.path.abspath(__file__))
VISION_HARD = os.path.join(HERE, "vision_hard")

TUTOR_HARD = [
    ("Вклад 120 000 рублей под 9% годовых, проценты капитализируются раз в год. "
     "Сколько денег будет через 3 года? Округли до рублей.", "155403"),
    ("Среднее арифметическое четырёх чисел равно 18. Три из них — 12, 20 и 25. "
     "Найдите четвёртое число.", "15"),
    ("После скидки 25% товар стоит 810 рублей. Сколько он стоил до скидки?", "1080"),
    ("Поезд длиной 180 м проходит мимо столба за 9 секунд. Какова его скорость в км/ч?", "72"),
    ("Вероятность попадания в цель 0,7. Найдите вероятность ровно одного попадания "
     "из двух независимых выстрелов, в процентах.", "42"),
    ("Сколько существует двузначных чисел, кратных 6?", "15"),
]

DIAG_HARD = [
    ("dmesg:\n"
     "[Sun Dec 20 10:00:01] usb 1-1: new high-speed USB device number 9 using xhci_hcd\n"
     "[Sun Dec 20 10:00:02] EXT4-fs (dm-0): mounted filesystem\n"
     "[Sun Dec 20 10:00:03] Out of memory: Killed process 312904 (llama-server) "
     "total-vm:56305876kB, anon-rss:38937056kB\n"
     "[Sun Dec 20 10:00:04] audit: type=1400 apparmor=\"DENIED\" operation=\"open\"\n"
     "[Sun Dec 20 10:00:05] No space left on device\n"
     "df -h /: /dev/mapper/pve--vm--101--disk--0 24G 24G 0 100% /\n"
     "systemctl status llama-server: Active: failed (Result: oom-kill)",
     ["oom", "памят", "out of memory", "переполн"],
     ["диск", "место", "no space", "заполн"],
     ["лимит", "memorymax", "контекст", "квант", "освобод", "останов", "увелич", "чист", "удал", "перенес"]),
    ("llama-server --port 8130: error while binding: Address already in use\n"
     "fuser 8130/tcp: 310553 311002\n"
     "llama-server: failed to load model '/models/qwen4/model.gguf': "
     "No such file or directory\n"
     "systemctl status llama-server: Active: activating (auto-restart)\n"
     "kernel: [Sun Dec 20 10:01:22] TCP: request_sock_TCP: Possible SYN flooding on port 443\n"
     "systemd[1]: backup.service: Deactivated successfully",
     ["порт", "address already in use", "занят"],
     ["модел", "файл", "no such file", "путь", "отсутств"],
     ["fuser", "kill", "останов", "убир", "systemctl stop", "путь", "скач", "restore"]),
    ("load average: 62.10, 58.44, 51.02; CPU 99% — rsync --delete /mnt/backup\n"
     "top: rsync 99.3%; llama-server 0.7%\n"
     "dmesg: Out of memory: Killed process 410022 (llama-server)\n"
     "free -g: total 121, used 120, free 0, available 0\n"
     "systemd: backup.service: Deactivated successfully\n"
     "rsync: sent 914 GB, total size 1.4 TB",
     ["oom", "памят", "out of memory", "переполн"],
     [],
     ["лимит", "memorymax", "освобод", "останов", "контекст", "квант", "увелич"]),
]

VISION_HARD_CARDS = [
    (1, [("номер заказа", "AB-4127"), ("цену в рублях", "84900"), ("город", "казань")]),
    (2, [("номер заказа", "CD-9034"), ("цену в рублях", "27450"), ("количество штук", "7")]),
    (3, [("номер заказа", "EF-2271"), ("цену в рублях", "6890"), ("дату отгрузки", "28.09.2026")]),
]


def ask(base, model, messages, max_tokens=1800):
    """Qwen4 через Gufo: низкий reasoning, чтобы не сжечь лимит на размышления."""
    payload = {"model": model, "messages": messages, "max_tokens": max_tokens,
               "temperature": 0, "reasoning_effort": "low"}
    req = urllib.request.Request(base + "/v1/chat/completions",
                                 data=json.dumps(payload).encode(),
                                 headers={"Content-Type": "application/json"})
    t0 = time.time()
    with urllib.request.urlopen(req, timeout=1800) as r:
        d = json.load(r)
    dt = time.time() - t0
    m = d["choices"][0]["message"]
    text = (m.get("content") or "") or (m.get("reasoning_content") or "")
    u = d.get("usage", {}) or {}
    return text, u.get("completion_tokens") or 0, u.get("prompt_tokens") or 0, dt


def suite_tutor(base, model):
    rows = []
    for i, (q, want) in enumerate(TUTOR_HARD, 1):
        text, tok, pt, dt = ask(base, model,
            [{"role": "system", "content": "Ты помогаешь школьнику. Объясняй по шагам, по-русски. "
              "В конце ответа обязательно отдельная строка «Ответ: число»."},
             {"role": "user", "content": q}], 1600)
        got = ms.answer_num(text)
        try:
            ok = abs(float(got) - float(want)) < 1e-6
        except Exception:
            ok = False
        explained = (tok >= 60 or "шаг" in text.lower()) and ms.cyr_share(text) > 0.35
        rows.append({"i": i, "ok": ok, "got": got, "want": want, "tokens": tok,
                     "sec": round(dt, 1), "explained": explained,
                     "cyr": round(ms.cyr_share(text), 2), "trunc": tok >= 1500})
    return {"rows": rows, "acc": sum(r["ok"] for r in rows), "n": len(rows),
            "explained": sum(r["explained"] for r in rows),
            "tokens": sum(r["tokens"] for r in rows)}


def suite_diag(base, model):
    rows = []
    for i, (log, cause_a, cause_b, fixes) in enumerate(DIAG_HARD, 1):
        text, tok, pt, dt = ask(base, model,
            [{"role": "system", "content": "Ты инженер. Найди все причины сбоя и что делать."},
             {"role": "user", "content": "Вот шумная выдача с сервера. Что случилось и что делать?\n\n" + log}],
            1400)
        t = text.lower()
        ca = any(x in t for x in cause_a)
        cb = any(x in t for x in cause_b) if cause_b else True
        fx = any(x in t for x in fixes)
        rows.append({"i": i, "cause_a": ca, "cause_b": cb, "fix": fx,
                     "ok": ca and cb and fx, "tokens": tok, "sec": round(dt, 1),
                     "text_tail": text[-500:]})
    return {"rows": rows, "acc": sum(r["ok"] for r in rows), "n": len(rows),
            "tokens": sum(r["tokens"] for r in rows)}


def suite_vision(base, model):
    rows = []
    for idx, questions in VISION_HARD_CARDS:
        path = os.path.join(VISION_HARD, f"card{idx}.png")
        b64 = base64.b64encode(open(path, "rb").read()).decode()
        for q, want in questions:
            text, tok, pt, dt = ask(base, model,
                [{"role": "user", "content": [
                    {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{b64}"}},
                    {"type": "text", "text": f"На изображении карточка заказа. Назови {q}. Ответь коротко."},
                ]}], 120)
            ok = ms.norm(want) in ms.norm(text)
            rows.append({"card": idx, "q": q, "want": want, "ok": ok,
                         "got": text[-70:], "tokens": tok, "sec": round(dt, 1)})
    return {"rows": rows, "acc": sum(r["ok"] for r in rows), "n": len(rows),
            "tokens": sum(r["tokens"] for r in rows)}


SUITES = {"tutor": suite_tutor, "diag": suite_diag, "vision": suite_vision}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, required=True)
    ap.add_argument("--model", required=True)
    ap.add_argument("--tag", required=True)
    ap.add_argument("--host", default=os.environ.get("BENCH_HOST", "127.0.0.1"))
    ap.add_argument("--suites", default="tutor,diag,vision")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    base = f"http://{a.host}:{a.port}"
    result = {"tag": a.tag, "port": a.port, "model": a.model, "suites": {}}
    for name in [x.strip() for x in a.suites.split(",") if x.strip()]:
        print("---", name, "---", flush=True)
        result["suites"][name] = SUITES[name](base, a.model)
    with open(a.out, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    print(json.dumps({k: {kk: vv for kk, vv in v.items() if kk != "rows"}
                      for k, v in result["suites"].items()}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
