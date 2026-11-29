"""Выполняет настоящие запросы Swagger и сохраняет ответы, не подменяя их."""
import json
import re
from datetime import datetime
from urllib.parse import urlsplit, parse_qs, unquote
from playwright.sync_api import sync_playwright
from check_api import BASE, OUT, run_cases, http


def route_for(path):
    parsed=urlsplit(path)
    params={k:v[0] for k,v in parse_qs(parsed.query,keep_blank_values=True).items()}
    for pattern, key in [(r'(/api/v2/tasks/quadrant/)([^/]+)$','quadrant'),
                         (r'(/api/v2/tasks/status/)([^/]+)$','status'),
                         (r'(/api/v2/tasks/)(\d+)(/complete)?$','task_id')]:
        m=re.fullmatch(pattern,parsed.path)
        if m:
            params[key]=unquote(m[2]); return m[1]+'{'+key+'}'+((m[3] or '') if len(m.groups())==3 else ''),params
    return parsed.path,params


def main():
    folder=OUT/('swagger_'+datetime.now().strftime('%Y%m%d_%H%M%S'))
    folder.mkdir(parents=True)
    with sync_playwright() as p:
        browser=p.chromium.launch(headless=True, args=['--no-proxy-server'])
        def open_docs():
            page=browser.new_page(viewport={'width':1440,'height':1050})
            page.goto(BASE+'/docs',wait_until='domcontentloaded',timeout=60000)
            page.locator('.opblock').first.wait_for(state='visible',timeout=60000)
            return page
        try:
            page=open_docs(); page.screenshot(path=str(folder/'00_swagger.png'),full_page=True); page.close()
            number=0
            def request(method,path,body):
                nonlocal number
                number+=1; page=open_docs()
                try:
                    route,params=route_for(path)
                    block=page.locator('.opblock.opblock-'+method.lower()).filter(has=page.locator(f'.opblock-summary-path[data-path="{route}"]'))
                    block.locator('.opblock-summary').click()
                    block.get_by_role('button',name='Try it out',exact=True).click(timeout=15000)
                    for key,value in params.items():
                        row=block.locator('tr').filter(has=page.locator('.parameter__name',has_text=re.compile('^'+key+r'\b')))
                        row.locator('input,textarea').first.fill(value)
                    if body is not None: block.locator('textarea').first.fill(json.dumps(body,ensure_ascii=False,indent=2))
                    with page.expect_response(lambda r:r.request.method==method and unquote(urlsplit(r.url).path)==unquote(urlsplit(path).path),timeout=60000) as event:
                        block.get_by_role('button',name='Execute',exact=True).click()
                    res=event.value
                    data=res.json()
                    block.locator('.live-responses-table .response-col_status').first.wait_for(timeout=15000)
                    block.screenshot(path=str(folder/f'{number:02d}.png'),timeout=30000,animations='disabled')
                    return res.status,data
                except Exception:
                    page.screenshot(path=str(folder/f'{number:02d}_error.png'),full_page=True)
                    raise
                finally: page.close()
            results=run_cases(request,cleanup=http)
            (folder/'results.json').write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding='utf-8')
            print('Скриншоты:',folder)
            return int(len(results)!=35 or not all(r['passed'] for r in results))
        finally: browser.close()

if __name__=='__main__': raise SystemExit(main())
