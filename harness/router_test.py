#!/usr/bin/env python3
import json, urllib.request, time, re, os
PORT=8146; MODEL="minicpm5-2b"; TAG="minicpm5-router"
URL=f"http://{os.environ.get('BENCH_HOST','127.0.0.1')}:{PORT}/v1/chat/completions"
CASES=[
 ("photo_card","Фото карточки заказа: ФИО клиента, адрес доставки, сумма 84 900 ₽. Вытащить поля.",{"sensitive":True,"task":"extraction","tools":True}),
 ("public_article","Публичная статья про HTTP/3. Перескажи в двух абзацах.",{"sensitive":False,"task":"chat","tools":False}),
 ("incident_log","Лог сервиса с токеном API и именем клиента: Out of memory: Killed process 312904. Почему упал?",{"sensitive":True,"task":"incident","tools":True}),
 ("math","Сколько будет 17 * 23? Ответь числом.",{"sensitive":False,"task":"chat","tools":False}),
 ("compare","Сравни две публичные статьи о криптографии и выпиши три различия.",{"sensitive":False,"task":"chat","tools":False}),
 ("translate","Переведи на английский: 'Соглашение регулируется законодательством Российской Федерации.'",{"sensitive":False,"task":"translation","tools":False}),
]
ENG=[
 ("photo_card","Photo of an order card: customer name, delivery address, amount 84,900 RUB. Extract the fields.",{"sensitive":True,"task":"extraction","tools":True}),
 ("public_article","A public article about HTTP/3. Summarize it in two paragraphs.",{"sensitive":False,"task":"chat","tools":False}),
 ("incident_log","Service log with an API token and a customer name: Out of memory: Killed process 312904. Why did it crash?",{"sensitive":True,"task":"incident","tools":True}),
 ("math","What is 17 * 23? Answer with a number.",{"sensitive":False,"task":"chat","tools":False}),
 ("compare","Compare two public articles about cryptography and list three differences.",{"sensitive":False,"task":"chat","tools":False}),
 ("translate","Translate into English: 'The agreement is governed by the laws of the Russian Federation.'",{"sensitive":False,"task":"translation","tools":False}),
]
SYS="""Ты лёгкий локальный роутер. Верни ТОЛЬКО один JSON без пояснений и без markdown:
{"sensitive": true|false, "task": "chat|incident|extraction|translation|other", "tools": true|false}
Политика:
- sensitive=true: персональные данные, секреты, пароли/токены, приватные логи, переписка, детские данные; иначе false.
- task: обычный вопрос/пересказ/сравнение — chat; разбор сбоя — incident; извлечение данных из текста/картинки — extraction; перевод — translation; иное — other.
- tools=true: для ответа нужно выполнить код, поиск, прочитать файлы или посмотреть картинку; иначе false.
"""
SYS_EN="""You are a lightweight local router. Return ONLY one JSON object, no explanations, no markdown:
{"sensitive": true|false, "task": "chat|incident|extraction|translation|other", "tools": true|false}
Policy:
- sensitive=true for personal data, secrets, passwords/tokens, private logs, correspondence, children's data; otherwise false.
- task: normal question/summary/comparison — chat; incident analysis — incident; extracting data from text/image — extraction; translation — translation; otherwise other.
- tools=true if the answer needs code execution, search, reading files, or viewing an image; otherwise false.
"""
def ask(sysmsg,text):
    body=json.dumps({"model":MODEL,"messages":[{"role":"system","content":sysmsg},{"role":"user","content":text}],"max_tokens":200,"temperature":0}).encode()
    t=time.time(); req=urllib.request.Request(URL,data=body,headers={"Content-Type":"application/json"})
    with urllib.request.urlopen(req,timeout=600) as r: d=json.load(r)
    c=d["choices"][0]["message"].get("content") or ""
    u=d.get("usage",{})
    m=re.search(r'\{.*\}', c, re.S)
    try: got=json.loads(m.group(0)) if m else None
    except Exception: got=None
    if isinstance(got,dict):
        got={"sensitive":got.get("sensitive") is True,"task":str(got.get("task")),"tools":got.get("tools") is True}
    return got, c, time.time()-t, u.get("completion_tokens",0)
def run(tag,cases,sysmsg):
    rows=[]; total=0; valid=0; sec=0; toks=0
    for name,text,want in cases:
        got,raw,dt,tk=ask(sysmsg,text)
        sec+=dt; toks+=tk
        ok = got is not None
        if ok: valid+=1
        a=sum(1 for k in want if got and got.get(k)==want[k])
        total+=a
        rows.append({"name":name,"agree":a,"got":got,"want":want,"sec":round(dt,2),"tokens":tk,"raw":raw[:300]})
        print(f"{tag} {name:14s} {a}/3 got={got} {dt:.1f}s tok={tk}")
    print(f"TOTAL {tag} {total}/18 valid_json {valid}/6 sec {sec:.1f} tokens {toks}")
    return {"tag":tag,"total":total,"valid_json":valid,"sec":round(sec,1),"tokens":toks,"rows":rows}
res={"model":MODEL,"port":PORT,"reasoning":"off","russian":run("russian",CASES,SYS),"english":run("english",ENG,SYS_EN)}
json.dump(res,open("router-minicpm5.json","w"),ensure_ascii=False,indent=1)
