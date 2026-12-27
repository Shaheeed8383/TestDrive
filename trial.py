from playwright.sync_api import sync_playwright
import json,sys,time,re
from pathlib import Path
from urllib.parse import quote
app,run=sys.argv[1:]
root=Path(run)
base='http://localhost:8080/'
results=[]
with sync_playwright() as p:
    b=p.chromium.launch()
    page=b.new_page(viewport=dict(width=1200,height=780))
    page.route(re.compile(r'^(?!http://localhost:8080/).*'),lambda route:route.abort())
    page.set_default_timeout(4000)
    for j,(name,query,expected) in enumerate(json.loads((root/'tasks.json').read_text())):
        method='Full-text search'
        passed=False
        reason=''
        start=time.monotonic()
        try:
            page.goto(base,timeout=12000)
            if app=='silver':
                page.locator('.sb-page-name-editor').wait_for()
                page.wait_for_timeout(700)
                page.keyboard.press('Control+k')
                page.get_by_placeholder('Page',exact=True).fill(query)
                page.wait_for_timeout(250)
                files=sorted(x.stem for x in (root/'space').glob('*.md'))
                files.sort(key=lambda x:query.casefold() not in x.casefold())
                for count,title in enumerate(files,1):
                    method='Page picker → read '+str(count)+' page(s)'
                    page.goto(base+quote(title))
                    page.locator('.cm-content').first.wait_for()
                    page.wait_for_function('()=>document.querySelector(".cm-content")?.innerText.trim().length>0',timeout=3000)
                    content=page.locator('.cm-content').first.inner_text()
                    if query.casefold() in content.casefold():
                        passed=expected.casefold() in content.casefold()
                        break
                if not passed:reason='No visible page matched the query and answer'
            else:
                if app=='otter':
                    page.get_by_placeholder('Search',exact=True).fill(query)
                    page.keyboard.press('Enter')
                    page.locator('h2.content-title a').first.click()
                    view=page.locator('body')
                else:
                    page.locator('input.tc-popup-handle').first.fill(query)
                    page.locator('.tc-search-results a.tc-tiddlylink').first.click()
                    view=page.locator('.tc-tiddler-body').first
                view.get_by_text(re.compile(re.escape(expected),re.I)).first.wait_for(state='visible')
                passed=True
        except Exception as e:
            reason=type(e).__name__+' · '+str(e).splitlines()[0][:120]
        ms=round((time.monotonic()-start)*1000)
        page.wait_for_timeout(750)
        page.screenshot(path=root/f'{j}.jpg',quality=77)
        results.append(dict(task=name,method=method,ok=passed,error=reason,ms=ms))
    page.unroute_all(behavior='wait')
    b.close()
(root/'results.json').write_text(json.dumps(results))
print(json.dumps(results))
