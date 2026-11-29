"""Реальные HTTP-проверки запущенного ToDo API, без внешних библиотек."""
import json
from html import escape
from pathlib import Path
from urllib.request import urlopen, Request
from urllib.error import HTTPError, URLError
from urllib.parse import quote
import webbrowser
import sys

BASE = "http://127.0.0.1:8000"
OUT = Path(__file__).resolve().parent / "reports"
CASES = [
    ("Информация об API", "/", 200, lambda d: d["contact"]["name"] == "Фан Иван Андреевич" and bool(d["message"])),
    ("Все задачи", "/tasks", 200, lambda d: d["count"] == 4 and len(d["tasks"]) == 4),
    *[(f"Квадрант {q}", f"/tasks/quadrant/{q}", 200, lambda d, q=q: d["count"] == 1 and d["tasks"][0]["quadrant"] == q) for q in ("Q1", "Q2", "Q3", "Q4")],
    ("Неверный квадрант Q7", "/tasks/quadrant/Q7", 400, lambda d: "detail" in d),
    *[(f"Задача ID {i}", f"/tasks/{i}", 200, lambda d, i=i: d["id"] == i) for i in range(1, 5)],
    ("Неизвестный ID", "/tasks/999", 404, lambda d: "detail" in d),
    ("Статистика", "/tasks/stats", 200, lambda d: d == {"total_tasks": 4, "by_quadrant": {"Q1": 1, "Q2": 1, "Q3": 1, "Q4": 1}, "by_status": {"completed": 1, "pending": 3}}),
    ("Выполненные задачи", "/tasks/status/completed", 200, lambda d: d["count"] == 1 and all(t["completed"] for t in d["tasks"])),
    ("Невыполненные задачи", "/tasks/status/pending", 200, lambda d: d["count"] == 3 and all(not t["completed"] for t in d["tasks"])),
    ("Неизвестный статус", "/tasks/status/unknown", 404, lambda d: "detail" in d),
    *[(f"Поиск: {q}", f"/tasks/search?q={q}", 200, lambda d, i=i: d["count"] == 1 and d["tasks"][0]["id"] == i) for q,i in (("проект",1),("сериал",4),("лекция",3))],
    ("Короткий запрос", "/tasks/search?q=a", 422, lambda d: "detail" in d),
]
POST_BODY = {"title": "", "is_important": "yes", "wrong_field": 123}

def main() -> int:
    results = []
    for name, path, expected, verify, method, payload in [(*case, "GET", None) for case in CASES] + [("POST без валидации (пример методички)", "/tasks", 200, lambda d: d["task"] == POST_BODY, "POST", POST_BODY), ("POST не меняет список задач", "/tasks", 200, lambda d: d["count"] == 4, "GET", None)]:
        url = BASE + path
        try:
            try:
                request = Request(quote(url, safe=":/?=&%"), data=json.dumps(payload).encode() if payload is not None else None, headers={"Content-Type": "application/json"}, method=method)
                response = urlopen(request, timeout=5)
            except HTTPError as exc:
                response = exc
            with response:
                code = response.status
                body = json.loads(response.read().decode("utf-8"))
            ok = code == expected and verify(body)
        except (URLError, OSError, ValueError, KeyError, TypeError) as exc:
            code, body, ok = None, {"error": str(exc)}, False
        results.append(dict(name=name, method=method, url=url, request=payload, code=code, expected=expected, passed=ok, body=body))
        print(f"[{'OK' if ok else 'FAIL'}] {name}: HTTP {code} (ожидалось {expected})")
    OUT.mkdir(exist_ok=True)
    (OUT / "api_results.json").write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    passed = sum(r["passed"] for r in results)
    cards = []
    for i, r in enumerate(results, 1):
        pretty = json.dumps(r["body"], ensure_ascii=False, indent=2)
        cards.append(f'<section id="case{i}"><h2>{i}. {escape(r["name"])}</h2><div class="url">{r["method"]} {escape(r["url"])}</div><p class="{"ok" if r["passed"] else "bad"}">HTTP {r["code"]} · ожидалось {r["expected"]} · {"PASS" if r["passed"] else "FAIL"}</p><pre>{escape(pretty)}</pre></section>')
    html = '<!doctype html><html lang="ru"><meta charset="utf-8"><title>ToDo API — проверка</title><style>body{font:18px Arial,sans-serif;background:#eef2f7;color:#172437;margin:28px}h1{font-size:30px}section{background:white;border:1px solid #c9d4e2;border-radius:8px;padding:20px;margin:18px 0;max-width:1150px}h2{font-size:22px;margin:0 0 12px}.url{font:17px monospace;background:#e8f0fb;padding:10px;overflow-wrap:anywhere}.ok{color:#13733b;font-weight:bold}.bad{color:#ae2020;font-weight:bold}pre{font:16px/1.35 monospace;white-space:pre-wrap;overflow-wrap:anywhere;background:#f5f7fa;padding:12px;margin-bottom:0}</style>'
    html += f'<h1>ToDo API — результаты HTTP-проверки</h1><p>Пройдено {passed} из {len(results)}. Ответы получены от запущенного сервера.</p>' + ''.join(cards) + '</html>'
    target = OUT / "api_report.html"
    target.write_text(html, encoding="utf-8")
    print(f"\nПройдено {passed}/{len(results)}. Отчёт: {target}")
    if "--no-browser" not in sys.argv:
        webbrowser.open(target.as_uri())
    return 0 if passed == len(results) else 1

if __name__ == "__main__":
    raise SystemExit(main())
