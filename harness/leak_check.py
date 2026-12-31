#!/usr/bin/env python3
"""Протечка чужих письменностей в русский ответ: CJK-символы и латинские слова.

    python3 leak_check.py --port 8080 --model qwen4-35b --tag base
"""
import argparse
import json
import os
import re
import urllib.request
import time

PROMPTS = [
    "Объясни в трёх абзацах, как работает гидроэлектростанция.",
    "Напиши короткую инструкцию: как заварить чай в термосе.",
    "Расскажи в двух абзацах про правление Ярослава Мудрого.",
    "Объясни простыми словами, что такое инфляция и почему она бывает.",
    "Опиши, как подготовиться к походу в горы на два дня.",
    "Объясни, чем отличается постоянный ток от переменного.",
    "Расскажи, как работает иммунная система человека, в трёх абзацах.",
    "Напиши план занятия по математике для шестиклассника на 45 минут.",
    "Объясни, почему небо голубое, а закат красный.",
    "Опиши, как устроен велосипедный тормоз и как его проверять.",
    "Расскажи в двух абзацах, что такое фотосинтез.",
    "Объясни, как выбрать ноутбук для учёбы, без брендов и моделей.",
]

CJK = re.compile(r"[\u4e00-\u9fff\u3040-\u30ff\uac00-\ud7af]")
LATIN_WORD = re.compile(r"[A-Za-z]{2,}")


def ask(base, model, prompt, max_tokens=700):
    body = json.dumps({"model": model,
                       "messages": [{"role": "user", "content": prompt}],
                       "max_tokens": max_tokens, "temperature": 0}).encode()
    req = urllib.request.Request(base + "/v1/chat/completions", data=body,
                                 headers={"Content-Type": "application/json"})
    t0 = time.time()
    with urllib.request.urlopen(req, timeout=900) as r:
        d = json.load(r)
    dt = time.time() - t0
    m = d["choices"][0]["message"]
    content = m.get("content") or ""
    reasoning = m.get("reasoning_content") or ""
    return content, reasoning, (d.get("usage", {}) or {}).get("completion_tokens") or 0, dt


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, required=True)
    ap.add_argument("--model", required=True)
    ap.add_argument("--tag", required=True)
    ap.add_argument("--host", default=os.environ.get("BENCH_HOST", "127.0.0.1"))
    a = ap.parse_args()
    base = f"http://{a.host}:{a.port}"

    rows = []
    for i, p in enumerate(PROMPTS, 1):
        content, reasoning, tok, dt = ask(base, a.model, p)
        cjk = len(CJK.findall(content))
        latin = LATIN_WORD.findall(content)
        rows.append({"i": i, "cjk": cjk, "latin_words": len(latin),
                     "content_empty": not content.strip(),
                     "latin_sample": latin[:6], "tokens": tok, "sec": round(dt, 1)})
        print(f"{i:2d} cjk={cjk:3d} latin={len(latin):3d} tok={tok:4d} {latin[:4]}", flush=True)

    total_cjk = sum(r["cjk"] for r in rows)
    total_latin = sum(r["latin_words"] for r in rows)
    dirty = sum(1 for r in rows if r["cjk"] or r["latin_words"])
    empty = sum(1 for r in rows if r["content_empty"])
    summary = {"tag": a.tag, "port": a.port, "model": a.model,
               "answers": len(rows), "answers_with_leak": dirty,
               "cjk_chars": total_cjk, "latin_words": total_latin,
               "rows": rows}
    print(json.dumps({k: v for k, v in summary.items() if k != "rows"}, ensure_ascii=False))
    with open(f"leak-{a.tag}.json", "w") as f:
        json.dump(summary, f, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
