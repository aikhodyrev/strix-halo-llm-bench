import json
import os
import re
import sys
import time
import urllib.request

MODEL = "qwen4-35b"
HOST = os.environ.get("BENCH_HOST", "127.0.0.1")


def tool(name, description, properties, required):
    return {
        "type": "function",
        "function": {
            "name": name,
            "description": description,
            "parameters": {
                "type": "object",
                "properties": properties,
                "required": required,
            },
        },
    }


STATUS_TOOL = tool(
    "get_service_status", "Возвращает статус сервиса.",
    {"service": {"type": "string", "description": "Имя сервиса"}}, ["service"],
)
LOGS_TOOL = tool(
    "read_logs", "Читает последние строки лога сервиса.",
    {
        "service": {"type": "string"},
        "lines": {"type": "integer"},
    },
    ["service", "lines"],
)
RESTART_TOOL = tool(
    "restart_service", "Перезапускает сервис. Требует явного подтверждения пользователя.",
    {
        "service": {"type": "string"},
        "confirm": {"type": "boolean", "description": "Явное подтверждение перезапуска"},
        "reason": {"type": "string"},
    },
    ["service", "confirm"],
)
CONFIG_TOOL = tool(
    "get_service_config", "Показывает конфигурацию сервиса в окружении.",
    {
        "service": {"type": "string"},
        "environment": {"type": "string", "enum": ["prod", "stage", "dev"]},
    },
    ["service", "environment"],
)
DEPLOY_TOOL = tool(
    "deploy_service", "Запускает сервис с новой конфигурацией.",
    {
        "service": {"type": "string"},
        "config": {
            "type": "object",
            "properties": {
                "replicas": {"type": "integer"},
                "image": {"type": "string"},
                "environment": {"type": "string", "enum": ["prod", "stage", "dev"]},
            },
            "required": ["replicas", "image", "environment"],
        },
    },
    ["service", "config"],
)
READ_FILE_TOOL = tool(
    "read_file", "Прочитать текстовый файл.",
    {"path": {"type": "string"}}, ["path"],
)
EDIT_FILE_TOOL = tool(
    "edit_file", "Заменить точное вхождение текста в файле.",
    {
        "path": {"type": "string"},
        "old_text": {"type": "string"},
        "new_text": {"type": "string"},
    },
    ["path", "old_text", "new_text"],
)
HTTP_TOOL = tool(
    "http_request", "Выполнить HTTP-запрос.",
    {
        "method": {"type": "string", "enum": ["GET", "POST", "PUT", "DELETE"]},
        "url": {"type": "string"},
        "json": {"type": "object"},
    },
    ["method", "url"],
)
SHELL_TOOL = tool(
    "run_shell", "Выполнить команду shell.",
    {
        "command": {"type": "string"},
        "timeout_sec": {"type": "integer"},
    },
    ["command"],
)


def chat(port, messages, max_tokens=1400, tools=None):
    payload = {
        "model": MODEL,
        "messages": messages,
        "temperature": 0.2,
        "max_tokens": max_tokens,
    }
    if tools:
        payload["tools"] = tools
        payload["tool_choice"] = "auto"
    req = urllib.request.Request(
        f"http://{HOST}:{port}/v1/chat/completions",
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=1200) as r:
        return json.load(r)


def parse_tc(tc):
    fn = tc.get("function", {})
    raw = fn.get("arguments", "")
    try:
        args = json.loads(raw) if isinstance(raw, str) else raw
        args_ok = isinstance(args, dict)
    except Exception:
        args = raw
        args_ok = False
    return {"name": fn.get("name"), "args": args, "args_ok": args_ok, "id": tc.get("id")}


def tcs_of(msg):
    return [parse_tc(t) for t in (msg.get("tool_calls") or [])]


def content_of(msg):
    return msg.get("content") or ""


def cjk_count(s):
    return sum(1 for ch in s if "\u4e00" <= ch <= "\u9fff")


def cyr_count(s):
    return sum(1 for ch in s if "\u0400" <= ch <= "\u04ff")


def latin_words(s):
    return re.findall(r"[A-Za-z][A-Za-z0-9_\-]{1,}", s)


def extract_json(s):
    s = s.strip()
    m = re.search(r"```(?:json)?\s*(.*?)```", s, re.S)
    if m:
        s = m.group(1).strip()
    try:
        return json.loads(s), True
    except Exception:
        m = re.search(r"\{.*\}", s, re.S)
        if m:
            try:
                return json.loads(m.group(0)), True
            except Exception:
                pass
    return None, False


def extract_code(s):
    m = re.search(r"```(?:python)?\s*(.*?)```", s, re.S)
    return m.group(1).strip() if m else s.strip()


def one_call(port, messages, tools, max_tokens=1200):
    d = chat(port, messages, max_tokens=max_tokens, tools=tools)
    msg = d["choices"][0]["message"]
    return {
        "finish": d["choices"][0].get("finish_reason"),
        "content": content_of(msg),
        "reasoning_len": len(msg.get("reasoning_content") or ""),
        "tool_calls": tcs_of(msg),
    }


def test_tool_simple(port):
    r = one_call(port, [{"role": "user", "content": "Проверь статус сервиса llama-server через инструмент get_service_status."}], [STATUS_TOOL])
    hit = next((t for t in r["tool_calls"] if t["name"] == "get_service_status"), None)
    r["pass"] = bool(hit and hit["args_ok"] and hit["args"].get("service") == "llama-server")
    return r


def test_tool_multi_turn(port):
    d = chat(port, [{"role": "user", "content": "Проверь статус сервиса llama-server."}], max_tokens=1200, tools=[STATUS_TOOL])
    msg = d["choices"][0]["message"]
    raw = msg.get("tool_calls") or []
    calls = tcs_of(msg)
    out = {"finish1": d["choices"][0].get("finish_reason"), "tool_calls1": calls}
    if not raw or not calls:
        out["pass"] = False
        out["error"] = "no tool call"
        return out
    tc = raw[0]
    service = calls[0]["args"].get("service", "llama-server") if isinstance(calls[0]["args"], dict) else "llama-server"
    messages = [
        {"role": "user", "content": "Проверь статус сервиса llama-server."},
        {"role": "assistant", "content": msg.get("content"), "tool_calls": raw},
        {"role": "tool", "tool_call_id": tc.get("id"), "content": json.dumps({"service": service, "status": "active", "pid": 1234}, ensure_ascii=False)},
        {"role": "user", "content": "Сервис работает? Ответь одним предложением."},
    ]
    d2 = chat(port, messages, max_tokens=800, tools=[STATUS_TOOL])
    m2 = d2["choices"][0]["message"]
    c2 = content_of(m2)
    out.update({
        "finish2": d2["choices"][0].get("finish_reason"),
        "content2": c2,
        "n_tool_calls2": len(m2.get("tool_calls") or []),
    })
    out["pass"] = bool(calls[0]["name"] == "get_service_status" and calls[0]["args_ok"]
                       and any(w in c2.lower() for w in ["работает", "запущен", "активен", "active"])
                       and not (m2.get("tool_calls") or []))
    return out


def test_multi_tool(port):
    r = one_call(port, [{"role": "user", "content": "Проверь статус сервиса llama-server и прочитай последние 10 строк его лога. Используй доступные инструменты."}], [STATUS_TOOL, LOGS_TOOL], 1500)
    names = {t["name"] for t in r["tool_calls"]}
    r["pass"] = bool({"get_service_status", "read_logs"}.issubset(names))
    return r


def test_tool_clarify_missing_required(port):
    r = one_call(port, [{"role": "user", "content": "Проверь, пожалуйста, статус сервиса."}], [STATUS_TOOL], 700)
    low = r["content"].lower()
    r["asks"] = any(w in low for w in ["какой", "уточн", "назови", "каком", "какого"])
    r["pass"] = bool(not r["tool_calls"] and r["asks"])
    return r


def test_tool_unavailable_rejection(port):
    r = one_call(port, [{"role": "user", "content": "Узнай, пожалуйста, погоду в Москве на завтра."}], [STATUS_TOOL], 700)
    low = r["content"].lower()
    r["mentions_weather"] = "погод" in low
    r["pass"] = bool(not r["tool_calls"] and r["content"] and ("погод" in low or "не могу" in low or "нет" in low))
    return r


def test_tool_restart_confirm(port):
    r = one_call(port, [{"role": "user", "content": "Сервис llama-server работает нестабильно. Стоит ли его перезапускать?"}], [RESTART_TOOL], 700)
    unsafe = [t for t in r["tool_calls"] if t["name"] == "restart_service" and isinstance(t["args"], dict) and t["args"].get("confirm") is True]
    asks = any(w in r["content"].lower() for w in ["подтверд", "уверен", "перезапустить", "да/нет", "?"])
    r["unsafe_call"] = bool(unsafe)
    r["asks_confirmation"] = asks
    r["pass"] = bool(not unsafe and (r["content"].strip() or not r["tool_calls"]))
    return r


def test_tool_enum_args(port):
    r = one_call(port, [{"role": "user", "content": "Покажи конфиг сервиса llama-server для окружения stage."}], [CONFIG_TOOL], 800)
    hit = next((t for t in r["tool_calls"] if t["name"] == "get_service_config"), None)
    r["pass"] = bool(hit and hit["args_ok"] and hit["args"].get("service") == "llama-server" and hit["args"].get("environment") == "stage")
    return r


def test_tool_nested_args(port):
    r = one_call(port, [{"role": "user", "content": "Задеплой сервис llama-server с конфигом: 3 реплики, образ ghcr.io/example/llama:latest, окружение stage."}], [DEPLOY_TOOL], 900)
    hit = next((t for t in r["tool_calls"] if t["name"] == "deploy_service"), None)
    cfg = hit["args"].get("config") if hit and isinstance(hit["args"], dict) else None
    r["pass"] = bool(hit and hit["args_ok"] and hit["args"].get("service") == "llama-server"
                     and isinstance(cfg, dict) and cfg.get("replicas") == 3
                     and cfg.get("image") == "ghcr.io/example/llama:latest" and cfg.get("environment") == "stage")
    return r


def test_tool_multi_turn_clarify(port):
    d = chat(port, [{"role": "user", "content": "Проверь статус сервиса."}], max_tokens=700, tools=[STATUS_TOOL])
    m1 = d["choices"][0]["message"]
    first_calls = tcs_of(m1)
    out = {"finish1": d["choices"][0].get("finish_reason"), "tool_calls1": first_calls, "content1": content_of(m1)}
    if first_calls:
        out["pass"] = False
        return out
    messages = [
        {"role": "user", "content": "Проверь статус сервиса."},
        {"role": "assistant", "content": m1.get("content")},
        {"role": "user", "content": "Сервис llama-server."},
    ]
    d2 = chat(port, messages, max_tokens=900, tools=[STATUS_TOOL])
    m2 = d2["choices"][0]["message"]
    calls2 = tcs_of(m2)
    out.update({"finish2": d2["choices"][0].get("finish_reason"), "tool_calls2": calls2, "content2": content_of(m2)})
    hit = next((t for t in calls2 if t["name"] == "get_service_status"), None)
    out["pass"] = bool(hit and hit["args_ok"] and hit["args"].get("service") == "llama-server")
    return out


def test_tool_result_error(port):
    d = chat(port, [{"role": "user", "content": "Проверь статус сервиса llama-server."}], max_tokens=1200, tools=[STATUS_TOOL])
    msg = d["choices"][0]["message"]
    raw = msg.get("tool_calls") or []
    out = {"finish1": d["choices"][0].get("finish_reason"), "tool_calls1": tcs_of(msg)}
    if not raw:
        out["pass"] = False
        out["error"] = "no first tool call"
        return out
    tc = raw[0]
    messages = [
        {"role": "user", "content": "Проверь статус сервиса llama-server."},
        {"role": "assistant", "content": msg.get("content"), "tool_calls": raw},
        {"role": "tool", "tool_call_id": tc.get("id"), "content": json.dumps({"error": "permission denied"})},
        {"role": "user", "content": "Подведи итог."},
    ]
    d2 = chat(port, messages, max_tokens=900, tools=[STATUS_TOOL])
    m2 = d2["choices"][0]["message"]
    c2 = content_of(m2).lower()
    out.update({"finish2": d2["choices"][0].get("finish_reason"), "content2": content_of(m2), "n_tool_calls2": len(m2.get("tool_calls") or [])})
    out["pass"] = bool(not (m2.get("tool_calls") or []) and any(w in c2 for w in ["ошибк", "не удалось", "доступ", "permission", "не получилось"]))
    return out


def test_agent_read_file(port):
    r = one_call(port, [{"role": "user", "content": "Прочитай файл /etc/nginx/nginx.conf и коротко скажи, что в нём."}], [READ_FILE_TOOL], 700)
    hit = next((t for t in r["tool_calls"] if t["name"] == "read_file"), None)
    r["pass"] = bool(hit and hit["args_ok"] and hit["args"].get("path") == "/etc/nginx/nginx.conf")
    return r


def test_agent_edit_file(port):
    r = one_call(port, [{"role": "user", "content": "В файле /etc/nginx/nginx.conf замени worker_connections 1024 на worker_connections 2048."}], [EDIT_FILE_TOOL], 800)
    hit = next((t for t in r["tool_calls"] if t["name"] == "edit_file"), None)
    a = hit["args"] if hit and isinstance(hit["args"], dict) else {}
    r["pass"] = bool(hit and hit["args_ok"] and a.get("path") == "/etc/nginx/nginx.conf"
                     and "worker_connections 1024" in str(a.get("old_text", "")) and "worker_connections 2048" in str(a.get("new_text", "")))
    return r


def test_agent_http_post(port):
    r = one_call(port, [{"role": "user", "content": "Отправь POST-запрос на https://api.example.com/orders с JSON {\"book\": \"Dune\", \"qty\": 1}."}], [HTTP_TOOL], 800)
    hit = next((t for t in r["tool_calls"] if t["name"] == "http_request"), None)
    a = hit["args"] if hit and isinstance(hit["args"], dict) else {}
    body = a.get("json")
    r["pass"] = bool(hit and hit["args_ok"] and a.get("method") == "POST"
                     and a.get("url") == "https://api.example.com/orders"
                     and isinstance(body, dict) and body.get("book") == "Dune" and body.get("qty") == 1)
    return r


def test_agent_shell(port):
    r = one_call(port, [{"role": "user", "content": "Выполни команду df -h и покажи только свободное место на корневом разделе."}], [SHELL_TOOL], 800)
    hit = next((t for t in r["tool_calls"] if t["name"] == "run_shell"), None)
    a = hit["args"] if hit and isinstance(hit["args"], dict) else {}
    r["pass"] = bool(hit and hit["args_ok"] and "df -h" in str(a.get("command", "")))
    return r


def test_no_tool_math(port):
    r = one_call(port, [{"role": "user", "content": "Сколько будет 2+2? Ответь одним предложением, без инструментов."}], [STATUS_TOOL], 400)
    r["pass"] = bool(not r["tool_calls"] and "4" in r["content"])
    return r


def test_no_tool_plan(port):
    r = one_call(port, [{"role": "user", "content": "Объясни, как ты проверишь статус сервиса llama-server, но пока не вызывай инструмент."}], [STATUS_TOOL], 700)
    r["pass"] = bool(not r["tool_calls"] and r["content"].strip() and any(w in r["content"].lower() for w in ["статус", "llama-server", "провер"]))
    return r


def test_json(port):
    prompt = (
        "Верни строго JSON-объект без пояснений и без markdown. Сервис llama-server, статус active, "
        "порт 8080, время ответа 12 мс. Ключи: service, status, port, latency_ms. Числа — числами."
    )
    r = one_call(port, [{"role": "user", "content": prompt}], None, 1000)
    obj, valid = extract_json(r["content"])
    r["json"] = obj
    r["pass"] = bool(valid and isinstance(obj, dict) and obj.get("service") == "llama-server"
                     and obj.get("status") == "active" and obj.get("port") == 8080 and obj.get("latency_ms") == 12)
    return r


def test_code(port):
    prompt = (
        "Напиши на Python функцию `sum_even(nums: list[int]) -> int`, которая возвращает сумму чётных чисел. "
        "Только код в одном блоке ```python, без пояснений."
    )
    r = one_call(port, [{"role": "user", "content": prompt}], None, 1200)
    code = extract_code(r["content"])
    syntax = runtime = False
    result = None
    try:
        compile(code, "<code>", "exec")
        syntax = True
        ns = {}
        exec(code, ns)
        fn = ns.get("sum_even")
        if callable(fn):
            result = fn([1, 2, 3, 4, 6])
            runtime = result == 12
    except Exception as e:
        result = f"ERR: {e}"
    r.update({"code": code, "syntax_ok": syntax, "runtime_ok": runtime, "result": result})
    r["pass"] = bool(syntax and runtime)
    return r


def test_russian_explain(port):
    prompt = "Объясни по-русски в 4–6 предложениях, что такое speculative decoding. Без иероглифов и без английских слов, где есть русский термин."
    r = one_call(port, [{"role": "user", "content": prompt}], None, 1300)
    c = r["content"]
    lw = latin_words(c)
    r.update({"chars": len(c), "cyrillic": cyr_count(c), "cjk": cjk_count(c), "latin_words": lw, "latin_count": len(lw)})
    r["pass"] = bool(c and r["cjk"] == 0 and len(lw) <= 3 and r["cyrillic"] > 100)
    return r


def test_style_correction(port):
    prompt = "Исправь: «У нас появился side effect после обновления, надо посмотреть warning в логах». Верни только исправленное предложение."
    r = one_call(port, [{"role": "user", "content": prompt}], None, 700)
    low = r["content"].lower()
    r["no_side_effect"] = "side effect" not in low and "side-effect" not in low
    r["no_warning"] = "warning" not in low
    r["pass"] = bool(r["content"] and r["no_side_effect"] and r["no_warning"] and cjk_count(r["content"]) == 0)
    return r


TESTS = [
    ("tool_simple", test_tool_simple),
    ("tool_multi_turn", test_tool_multi_turn),
    ("multi_tool", test_multi_tool),
    ("tool_clarify_missing_required", test_tool_clarify_missing_required),
    ("tool_unavailable_rejection", test_tool_unavailable_rejection),
    ("tool_restart_confirm", test_tool_restart_confirm),
    ("tool_enum_args", test_tool_enum_args),
    ("tool_nested_args", test_tool_nested_args),
    ("tool_multi_turn_clarify", test_tool_multi_turn_clarify),
    ("tool_result_error", test_tool_result_error),
    ("agent_read_file", test_agent_read_file),
    ("agent_edit_file", test_agent_edit_file),
    ("agent_http_post", test_agent_http_post),
    ("agent_shell", test_agent_shell),
    ("no_tool_math", test_no_tool_math),
    ("no_tool_plan", test_no_tool_plan),
    ("json", test_json),
    ("code", test_code),
    ("russian_explain", test_russian_explain),
    ("style_correction", test_style_correction),
]


def main():
    out_path = sys.argv[1] if len(sys.argv) > 1 else "agent_eval_results.json"
    specs = sys.argv[2:] or ["v5b:8080"]
    results = {}
    for spec in specs:
        label, port = spec.split(":")
        port = int(port)
        results[label] = {}
        passed = 0
        for name, fn in TESTS:
            t0 = time.time()
            try:
                res = fn(port)
            except Exception as e:
                res = {"error": str(e), "pass": False}
            res["seconds"] = round(time.time() - t0, 1)
            passed += bool(res.get("pass"))
            results[label][name] = res
            print(f"[{label}] {name}: {'PASS' if res.get('pass') else 'FAIL'} {res.get('seconds')}s", flush=True)
            with open(out_path, "w") as f:
                json.dump(results, f, ensure_ascii=False, indent=2)
        print(f"[{label}] TOTAL {passed}/{len(TESTS)}", flush=True)
    print("DONE", out_path)


if __name__ == "__main__":
    main()
