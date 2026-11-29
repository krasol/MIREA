"""HTTP-проверки CRUD на работающем локальном сервере. Запускать на чистом экземпляре."""
import json, sys, webbrowser, re
from html import escape
from pathlib import Path
from urllib.request import urlopen, Request
from urllib.error import HTTPError
from urllib.parse import quote

ROOT = Path(__file__).resolve().parent
BASE = 'http://127.0.0.1:8000'
CASES = json.loads((ROOT/'test_cases.json').read_text(encoding='utf-8'))
OUT = ROOT/'reports'


def resolve(value, variables):
    if isinstance(value, str):
        if re.fullmatch(r'\{\{\w+\}\}', value):
            return variables[value[2:-2]]
        return re.sub(r'\{\{(\w+)\}\}', lambda m: str(variables[m[1]]), value)
    return value


def verify(data, checks, variables):
    missing = object()
    for path, wanted in checks.items():
        actual = data
        for key in path.split('.'):
            try:
                actual = actual[int(key)] if isinstance(actual, list) else actual[key]
            except (KeyError, IndexError, TypeError, ValueError):
                actual = missing
                break
        if isinstance(wanted, dict) and '$exists' in wanted:
            ok = actual is not missing and actual is not None
        elif isinstance(wanted, dict) and '$absent' in wanted:
            ok = actual is missing
        elif isinstance(wanted, dict) and '$len' in wanted:
            ok = isinstance(actual, (list, dict, str)) and len(actual) == wanted['$len']
        else:
            ok = actual == resolve(wanted, variables)
        if not ok:
            return False
    return True


def request(case, variables):
    url = BASE + resolve(case['path'], variables)
    payload = case['body']
    req = Request(quote(url, safe=':/?=&%'), data=json.dumps(payload, ensure_ascii=False).encode() if payload is not None else None, headers={'Content-Type':'application/json'},method=case['method'])
    try:
        res = urlopen(req, timeout=10)
    except HTTPError as exc:
        res = exc
    with res:
        code = res.status
        raw = res.read()
    data = json.loads(raw) if raw else None
    ok = code == case['expected'] and verify(data, case['checks'], variables) and (code != 204 or not raw)
    if case['save'] and ok:
        variables[case['save']] = data['id']
    return url, code, data, ok


def main():
    # Fail early rather than alter an already populated task list.
    try:
        with urlopen(BASE+'/api/v1/tasks', timeout=5) as res:
            initial = json.load(res)
        if initial['count'] != 4 or [t['id'] for t in initial['tasks']] != [1,2,3,4]:
            raise ValueError('Перезапусти сервер: нужны 4 исходные задачи.')
    except Exception as exc:
        print('Не удалось начать проверку:',exc); return 1
    results, variables = [], {}
    OUT.mkdir(exist_ok=True)
    for i, case in enumerate(CASES, 1):
        try:
            url, code, data, ok = request(case, variables)
        except Exception as exc:
            url, code, data, ok = BASE+case['path'], None, {'error':str(exc)}, False
        results.append(dict(case, url=url, code=code, response=data, passed=ok))
        print(f'[{"OK" if ok else "FAIL"}] {i:02d} {case["name"]}: HTTP {code} (ожидалось {case["expected"]})',flush=True)
        (OUT/'api_results.json').write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding='utf8')
    passed=sum(r['passed'] for r in results)
    html='<!doctype html><html lang="ru"><meta charset="utf-8"><title>ToDo API — практика 3</title><style>body{font:16px Arial;background:#eef2f7;color:#172437;margin:28px}section{background:white;border:1px solid #c9d4e2;border-radius:6px;padding:16px;margin:14px 0;max-width:1100px}h2{font-size:20px}.url{font:15px monospace;background:#e8f0fb;padding:10px;overflow-wrap:anywhere}.ok{color:#13733b;font-weight:bold}.bad{color:#ae2020;font-weight:bold}pre{font:14px/1.35 monospace;white-space:pre-wrap;overflow-wrap:anywhere;background:#f5f7fa;padding:12px}</style>'
    html+=f'<h1>ToDo API — HTTP-проверки практики 3</h1><p>Пройдено {passed}/{len(results)}. Фактические ответы сервера (не Swagger/Postman).</p>'
    for i,r in enumerate(results,1):
        pretty=lambda d:escape(json.dumps(d,ensure_ascii=False,indent=2))
        html+=f'<section id="case{i}"><h2>{i}. {escape(r["name"])}</h2><div class="url">{r["method"]} {escape(r["url"])}</div><p class="{"ok" if r["passed"] else "bad"}">HTTP {r["code"]} · ожидается {r["expected"]} · {"PASS" if r["passed"] else "FAIL"}</p>'
        if r['body'] is not None: html+='<b>Request body</b><pre>'+pretty(r['body'])+'</pre>'
        html+='<b>Response body</b><pre>'+('Нет тела (204)' if r['code']==204 else pretty(r['response']))+'</pre></section>'
    target=OUT/'api_report.html'; target.write_text(html+'</html>',encoding='utf8')
    print(f'Пройдено {passed}/{len(results)}. Отчёт: {target}')
    if '--no-browser' not in sys.argv: webbrowser.open(target.as_uri())
    return int(passed!=len(results))

if __name__=='__main__': raise SystemExit(main())
