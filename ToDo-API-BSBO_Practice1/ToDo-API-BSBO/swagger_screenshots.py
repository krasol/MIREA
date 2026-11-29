"""Снимки реального Swagger UI с работающего локального API (не макет)."""
from pathlib import Path
import json
from urllib.parse import urlsplit, parse_qs, unquote
from playwright.sync_api import sync_playwright
from check_api import CASES, POST_BODY, BASE

OUT = Path(__file__).resolve().parent / 'reports' / 'swagger'

def route_for(path):
    path = urlsplit(path).path
    if path.startswith('/tasks/quadrant/'):
        return '/tasks/quadrant/{quadrant}', {'quadrant': path.rsplit('/', 1)[1]}
    if path.startswith('/tasks/status/'):
        return '/tasks/status/{status}', {'status': path.rsplit('/', 1)[1]}
    if path.startswith('/tasks/') and path not in ('/tasks/stats', '/tasks/search'):
        return '/tasks/{task_id}', {'task_id': path.rsplit('/', 1)[1]}
    return path, {}

def main():
    OUT.mkdir(parents=True, exist_ok=True)
    cases = [(name, path, expected, verify, 'get', None) for name, path, expected, verify in CASES]
    cases.append(('POST без валидации', '/tasks', 200, lambda d: d['task'] == POST_BODY, 'post', POST_BODY))
    results = []
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={'width': 1440, 'height': 1000}, device_scale_factor=1)
        page.goto(BASE + '/docs', wait_until='domcontentloaded', timeout=60000)
        page.locator('.opblock').first.wait_for(timeout=60000)
        page.screenshot(path=str(OUT / '00_swagger.png'), full_page=True)
        for i, (name, path, expected, verify, method, payload) in enumerate(cases, 1):
            route, params = route_for(path)
            params.update({k: v[0] for k, v in parse_qs(urlsplit(path).query).items()})
            page.reload(wait_until='domcontentloaded', timeout=60000)
            block = page.locator(f'.opblock.opblock-{method}').filter(has=page.locator(f'.opblock-summary-path[data-path="{route}"]'))
            block.wait_for(timeout=60000)
            block.locator('.opblock-summary').click()
            block.get_by_role('button', name='Try it out', exact=True).click()
            for key, value in params.items():
                row = block.locator('tr').filter(has=page.locator('.parameter__name', has_text=key))
                row.locator('input, textarea').first.fill(unquote(value))
            if payload is not None:
                block.locator('textarea').first.fill(json.dumps(payload, ensure_ascii=False, indent=2))
            with page.expect_response(lambda r: r.request.method.lower() == method and urlsplit(r.url).path == urlsplit(BASE+path).path, timeout=15000) as response:
                block.get_by_role('button', name='Execute', exact=True).click()
            res = response.value
            body = res.json()
            ok = res.status == expected and verify(body)
            block.locator('.live-responses-table').wait_for(timeout=15000)
            page.wait_for_timeout(350)
            block.screenshot(path=str(OUT / f'{i:02d}.png'), timeout=30000)
            results.append({'case': i, 'name': name, 'status': res.status, 'expected': expected, 'passed': ok})
            print(f'[{"OK" if ok else "FAIL"}] {i:02d} {name}: HTTP {res.status}')
        browser.close()
    (OUT/'results.json').write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding='utf-8')
    print(f'Снимки: {OUT}; успешно {sum(r["passed"] for r in results)}/{len(results)}')
    return 0 if all(r['passed'] for r in results) else 1

if __name__ == '__main__':
    raise SystemExit(main())
