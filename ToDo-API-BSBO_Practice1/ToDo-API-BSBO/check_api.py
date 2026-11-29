"""Реальные HTTP-проверки запущенного ToDo API, без внешних библиотек."""
import json
from html import escape
from pathlib import Path
from urllib.request import urlopen
from urllib.error import HTTPError, URLError
from urllib.parse import quote
import webbrowser
import sys

BASE = "http://127.0.0.1:8000"
OUT = Path(__file__).resolve().parent / "reports"
CASES = [
    ("Информация об API", "/", 200, lambda d: d["contact"]["name"] == "Фан Иван Андреевич" and all(d[k] for k in ("title", "description", "version"))),
    ("Все задачи", "/tasks", 200, lambda d: d["count"] == 4 and len(d["tasks"]) == 4),
    ("Квадрант Q1", "/tasks/quadrant/Q1", 200, lambda d: d["count"] == 1 and all(t["quadrant"] == "Q1" for t in d["tasks"])),
    ("Статистика", "/tasks/stats", 200, lambda d: d == {"total_tasks": 4, "by_quadrant": {"Q1": 1, "Q2": 1, "Q3": 1, "Q4": 1}, "by_status": {"completed": 1, "pending": 3}}),
    ("Выполненные задачи", "/tasks/status/completed", 200, lambda d: d["count"] == 1 and all(t["completed"] for t in d["tasks"])),
    ("Поиск по ключевому слову", "/tasks/search?q=проект", 200, lambda d: d["count"] == 1 and d["tasks"][0]["id"] == 1),
    ("Задача по ID", "/tasks/1", 200, lambda d: d["id"] == 1),
    ("Неверный квадрант", "/tasks/quadrant/Q5", 400, lambda d: "detail" in d),
    ("Неизвестный ID", "/tasks/999", 404, lambda d: "detail" in d),
    ("Неизвестный статус", "/tasks/status/unknown", 404, lambda d: "detail" in d),
    ("Короткий запрос", "/tasks/search?q=а", 400, lambda d: "detail" in d),
    ("Поиск без совпадений", "/tasks/search?q=несуществующаязадача", 404, lambda d: "detail" in d),
    ("Невыполненные задачи", "/tasks/status/pending", 200, lambda d: d["count"] == 3 and all(not t["completed"] for t in d["tasks"])),
    ("Поиск без учёта регистра", "/tasks/search?q=ПРОЕКТ", 200, lambda d: d["count"] == 1),
    ("Поиск по описанию", "/tasks/search?q=документацию", 200, lambda d: d["count"] == 2),
    ("Некорректный тип ID", "/tasks/abc", 422, lambda d: "detail" in d),
]

def main() -> int:
    results = []
    for name, path, expected, verify in CASES:
        url = BASE + path
        try:
            try:
                response = urlopen(quote(url, safe=":/?=&%"), timeout=5)
            except HTTPError as exc:
                response = exc
            with response:
                code = response.status
                body = json.loads(response.read().decode("utf-8"))
            ok = code == expected and verify(body)
        except (URLError, OSError, ValueError, KeyError, TypeError) as exc:
            code, body, ok = None, {"error": str(exc)}, False
        results.append(dict(name=name, url=url, code=code, expected=expected, passed=ok, body=body))
        print(f"[{'OK' if ok else 'FAIL'}] {name}: HTTP {code} (ожидалось {expected})")
    OUT.mkdir(exist_ok=True)
    (OUT / "api_results.json").write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    passed = sum(r["passed"] for r in results)
    cards = []
    for i, r in enumerate(results, 1):
        pretty = json.dumps(r["body"], ensure_ascii=False, indent=2)
        cards.append(f'<section id="case{i}"><h2>{i}. {escape(r["name"])}</h2><div class="url">GET {escape(r["url"])}</div><p class="{"ok" if r["passed"] else "bad"}">HTTP {r["code"]} · ожидалось {r["expected"]} · {"PASS" if r["passed"] else "FAIL"}</p><pre>{escape(pretty)}</pre></section>')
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
