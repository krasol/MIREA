"""Фактические снимки Swagger UI. Запускать на чистом сервере (4 задачи)."""
import json, re
from pathlib import Path
from urllib.parse import urlsplit, parse_qs, unquote
from playwright.sync_api import sync_playwright
from check_api import BASE, CASES, verify, resolve

OUT=Path(__file__).resolve().parent/'reports'/'swagger'

def route_for(url):
    path=urlsplit(url).path
    params={k:v[0] for k,v in parse_qs(urlsplit(url).query).items()}
    rules=[(r'(/api/v1/tasks/quadrant/)([^/]+)$','quadrant'),(r'(/api/v1/tasks/status/)([^/]+)$','status'),(r'(/api/v1/tasks/)([^/]+)(/complete)$','task_id'),(r'(/api/v1/tasks/)([^/]+)$','task_id')]
    for pattern,key in rules:
        m=re.fullmatch(pattern,path)
        if m and m[2]!='search':
            params[key]=unquote(m[2]); return m[1]+'{'+key+'}'+(m[3] if len(m.groups())==3 else ''),params
    return path,params

def docs(page):
    page.goto(BASE+'/docs',wait_until='domcontentloaded',timeout=60000)
    page.locator('.opblock').first.wait_for(timeout=60000)

def main():
    import urllib.request
    with urllib.request.urlopen(BASE+'/api/v1/tasks',timeout=5) as r:
        if json.load(r)['count']!=4: raise SystemExit('Перезапусти сервер: нужны 4 исходные задачи.')
    OUT.mkdir(parents=True,exist_ok=True)
    variables={}; results=[]
    with sync_playwright() as p:
        browser=p.chromium.launch(headless=True)
        page=browser.new_page(viewport={'width':1440,'height':1050})
        docs(page); page.screenshot(path=str(OUT/'00_swagger.png'),full_page=True); page.close()
        for i,c in enumerate(CASES,1):
            result={'name':c['name'],'expected':c['expected'],'status':None,'passed':False}
            page=browser.new_page(viewport={'width':1440,'height':1050})
            try:
                for f in OUT.glob(f'{i:02d}*.png'): f.unlink()
                path=resolve(c['path'],variables); route,params=route_for(path)
                docs(page)
                block=page.locator(f'.opblock.opblock-{c["method"].lower()}').filter(has=page.locator(f'.opblock-summary-path[data-path="{route}"]'))
                block.wait_for(timeout=20000)
                if 'is-open' not in (block.get_attribute('class') or '').split(): block.locator('.opblock-summary').click()
                btn=block.get_by_role('button',name='Try it out',exact=True)
                if btn.is_visible(): btn.click()
                execute=block.get_by_role('button',name='Execute',exact=True); execute.wait_for(timeout=15000)
                for key,val in params.items():
                    row=block.locator('tr').filter(has=page.locator('.parameter__name',has_text=key)); row.locator('input, textarea').first.fill(val)
                if c['body'] is not None: block.locator('textarea').first.fill(json.dumps(c['body'],ensure_ascii=False,indent=2))
                # Known client-side validation cases: retain UI proof separately; Postman gives real HTTP 422.
                ui_blocks = c['name'] in ('Короткий поиск','Поиск без параметра','Неверный тип ID')
                try:
                    with page.expect_response(lambda r:r.request.method==c['method'] and unquote(urlsplit(r.url).path)==unquote(urlsplit(BASE+path).path),timeout=5000 if ui_blocks else 20000) as response:
                        execute.click()
                    res=response.value; result['status']=res.status
                    data=None if res.status==204 else res.json()
                    result['passed']=res.status==c['expected'] and verify(data,c['checks'],variables) and (res.status!=204 or not res.body())
                    if c['save'] and result['passed']: variables[c['save']]=data['id']
                    block.locator('.live-responses-table').wait_for(timeout=15000); page.wait_for_timeout(300)
                    block.screenshot(path=str(OUT/f'{i:02d}.png'),timeout=30000,animations='disabled')
                except Exception as exc:
                    result['error']=str(exc); result['passed']=False
                    block.screenshot(path=str(OUT/f'{i:02d}_ui_or_error.png'),timeout=10000)
            except Exception as exc:
                result['error']=str(exc); result['passed']=False
                try: page.screenshot(path=str(OUT/f'{i:02d}_error.png'),full_page=True,timeout=10000)
                except Exception: pass
            finally:
                page.close(); results.append(result)
                (OUT/'results.json').write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding='utf8')
                print(f'[{"OK" if result["passed"] else "CHECK"}] {i:02d} {c["name"]}: HTTP {result["status"]}',flush=True)
        browser.close()
    print(f'HTTP через Swagger: {sum(r["passed"] for r in results)}/{len(results)}. Остальные проверь в Postman. {OUT}')
    return int(not all(r['passed'] for r in results))
if __name__=='__main__': raise SystemExit(main())
