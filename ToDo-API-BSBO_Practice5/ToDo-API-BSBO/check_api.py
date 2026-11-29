"""Одинаковые сценарии для прямых HTTP-запросов и Swagger. Меняются только тестовые задачи."""
import json
import uuid
from datetime import datetime, timezone, timedelta
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import build_opener, ProxyHandler, Request
from urllib.error import HTTPError

BASE = 'http://127.0.0.1:8000'
API = '/api/v2'
OUT = Path(__file__).resolve().parent / 'reports'
OPENER = build_opener(ProxyHandler({}))


def http(method, path, body=None):
    req = Request(BASE + path, data=None if body is None else json.dumps(body).encode(),
                  headers={'Content-Type': 'application/json'}, method=method)
    try:
        response = OPENER.open(req, timeout=45)
    except HTTPError as exc:
        response = exc
    with response:
        raw = response.read()
        try:
            data = json.loads(raw) if raw else None
        except ValueError:
            data = None
        return response.status, data


def run_cases(request, cleanup=None):
    results = []
    created = set()
    title = 'P5TEST-' + uuid.uuid4().hex[:12]
    today = datetime.now(timezone.utc).date()
    def date_at(n): return (today + timedelta(days=n)).isoformat()
    def check(name, method, path, expected=200, body=None, verify=lambda x: True):
        code, data = request(method, path, body)
        # Capture any IDs even if assertions fail, to allow safe cleanup.
        if method == 'POST' and code == 201 and isinstance(data, dict) and data.get('title') == title:
            created.add(data['id'])
        try:
            passed = code == expected and bool(verify(data))
        except (KeyError, TypeError, AttributeError, IndexError):
            passed = False
        results.append({'name': name, 'method': method, 'path': path, 'expected': expected, 'actual': code, 'passed': passed})
        print(f'[{"OK" if passed else "FAIL"}] {len(results):02d} {name}: HTTP {code} (expected {expected})', flush=True)
        if not passed:
            raise RuntimeError('Проверка не пройдена: ' + name)
        return data
    def has(rows, task_id): return any(x['id'] == task_id for x in rows)
    try:
        check('Информация API', 'GET', '/', verify=lambda d: d['version']=='2.0.0')
        check('Health', 'GET', '/health', verify=lambda d: d['database']=='connected')
        initial = check('Все задачи', 'GET', API+'/tasks', verify=lambda d: isinstance(d,list))
        baseline = check('Статистика до изменений', 'GET', API+'/stats/', verify=lambda d: d['total_tasks']==len(initial))
        body = {'title':title,'description':'cloud-test','is_important':True,'deadline_at':date_at(3)}
        item = check('POST: 3 дня, Q1', 'POST', API+'/tasks/', 201, body, lambda d: d['quadrant']=='Q1' and d['is_urgent'] and d['days_until_deadline']==3)
        tid = item['id']; task_path = API+f'/tasks/{tid}'
        check('GET по ID', 'GET', task_path, verify=lambda d: d['title']==title and d['deadline_at']==date_at(3))
        check('Фильтр Q1', 'GET', API+'/tasks/quadrant/Q1', verify=lambda d: has(d,tid) and all(x['quadrant']=='Q1' for x in d))
        check('Поиск без учета регистра', 'GET', API+'/tasks/search?'+urlencode({'q':title.lower()}), verify=lambda d: has(d,tid))
        check('Поиск по описанию', 'GET', API+'/tasks/search?q=cloud-test', verify=lambda d: has(d,tid))
        check('Статус pending', 'GET', API+'/tasks/status/pending', verify=lambda d: has(d,tid) and all(not x['completed'] for x in d))
        check('Статистика сроков', 'GET', API+'/stats/deadlines', verify=lambda d: has(d,tid) and next(x for x in d if x['id']==tid)['days_until_deadline']==3)
        check('Статистика после POST', 'GET', API+'/stats/', verify=lambda d: d['total_tasks']==baseline['total_tasks']+1 and d['by_quadrant']['Q1']==baseline['by_quadrant']['Q1']+1)
        check('PUT: 4 дня, Q2', 'PUT', task_path, body={'deadline_at':date_at(4)}, verify=lambda d: d['quadrant']=='Q2' and not d['is_urgent'] and d['days_until_deadline']==4)
        check('Фильтр Q2', 'GET', API+'/tasks/quadrant/Q2', verify=lambda d: has(d,tid))
        check('PUT: просрочено, Q3', 'PUT', task_path, body={'deadline_at':date_at(-2),'is_important':False}, verify=lambda d: d['quadrant']=='Q3' and d['days_until_deadline']==-2)
        check('Фильтр Q3', 'GET', API+'/tasks/quadrant/Q3', verify=lambda d: has(d,tid))
        check('PUT: 7 дней, Q4', 'PUT', task_path, body={'deadline_at':date_at(7)}, verify=lambda d: d['quadrant']=='Q4')
        check('Фильтр Q4', 'GET', API+'/tasks/quadrant/Q4', verify=lambda d: has(d,tid))
        check('PATCH завершение', 'PATCH', task_path+'/complete', verify=lambda d: d['completed'] and d['completed_at'] is not None)
        check('Статус completed', 'GET', API+'/tasks/status/completed', verify=lambda d: has(d,tid) and all(x['completed'] for x in d))
        check('Завершенные исключены из дедлайнов', 'GET', API+'/stats/deadlines', verify=lambda d: not has(d,tid))
        check('PUT возврат в pending', 'PUT', task_path, body={'completed':False,'description':None}, verify=lambda d: not d['completed'] and d['completed_at'] is None and d['description'] is None)
        check('Неверная дата', 'PUT', task_path, 422, {'deadline_at':'bad-date'})
        check('NULL дедлайн', 'PUT', task_path, 422, {'deadline_at':None})
        check('POST без срока', 'POST', API+'/tasks/', 422, {'title':title,'is_important':True})
        check('Неверный квадрант', 'GET', API+'/tasks/quadrant/Q9', 400)
        check('Неверный статус', 'GET', API+'/tasks/status/unknown', 404)
        check('Поиск без результатов', 'GET', API+'/tasks/search?q=missing-'+uuid.uuid4().hex, 404)
        check('DELETE', 'DELETE', task_path, verify=lambda d: d['id']==tid)
        created.discard(tid)
        check('GET удаленной', 'GET', task_path, 404)
        check('PUT удаленной', 'PUT', task_path, 404, {'title':'Missing task'})
        check('PATCH удаленной', 'PATCH', task_path+'/complete', 404)
        check('DELETE повторно', 'DELETE', task_path, 404)
        check('Итоговая статистика', 'GET', API+'/stats/', verify=lambda d: d==baseline)
        check('Итоговые задачи', 'GET', API+'/tasks', verify=lambda d: {x['id'] for x in d}=={x['id'] for x in initial})
    except Exception as exc:
        print('[ERROR]', type(exc).__name__, str(exc))
        if not results or results[-1]['passed']:
            results.append({'name':'Ошибка выполнения','passed':False,'error':type(exc).__name__})
    finally:
        for tid in created:
            try:
                code, data = (cleanup or request)('GET', API+f'/tasks/{tid}', None)
                if code==200 and data['title']==title:
                    code, _ = (cleanup or request)('DELETE', API+f'/tasks/{tid}', None)
                    print('Очистка тестовой задачи', tid, code)
                    if code != 200: raise RuntimeError('cleanup')
            except Exception:
                print('Не удалось удалить тестовую задачу ID',tid,'с названием',title)
    return results


def main():
    OUT.mkdir(exist_ok=True)
    results=run_cases(http)
    (OUT/'http_results.json').write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding='utf-8')
    print(f'Итог: {sum(r["passed"] for r in results)}/{len(results)}; ожидается 35 проверок')
    return int(len(results)!=35 or not all(r['passed'] for r in results))

if __name__=='__main__':
    raise SystemExit(main())
