from playwright.sync_api import sync_playwright
import json,sys,time,re
from pathlib import Path
from urllib.parse import quote
app,run=sys.argv[1:]
root=Path(run)
base='http://localhost:8080/'
import urllib.request,urllib.error,statistics
start_url=base
if app=='otter':
    # A wiki without Home legitimately returns 404 on the root route.
    start_url+=quote(next(iter(sorted((root/'space').glob('*.md')))).stem)
for retry in range(10):
    try:
        with urllib.request.urlopen(start_url,timeout=4) as response:
            if response.status==200:break
    except OSError:
        if retry==9:raise
    time.sleep(1)
else:raise RuntimeError('Service did not become ready')
candidates=root/'candidates.json'
plans=json.loads(candidates.read_text()) if candidates.exists() else []
results=[]
with sync_playwright() as p:
    b=p.chromium.launch()
    page=b.new_page(viewport=dict(width=1200,height=780))
    page.route(re.compile(r'^(?!http://localhost:8080/).*'),lambda route:route.abort())
    page.set_default_timeout(4000)
    for j,(name,query,expected) in enumerate(json.loads((root/'tasks.json').read_text())):
        samples=[]
        for attempt in range(3):
            trace=[]
            method='Full-text search'
            passed=False
            reason=''
            start=time.monotonic()
            try:
                page.goto(start_url,timeout=12000)
                if plans and plans[j]:
                    # One model-ranked candidate at a time. Only observed matches count.
                    for title in plans[j]:
                        trace.append(title)
                        try:
                            if app=='silver':
                                page.goto(base+quote(title))
                                view=page.locator('.cm-content').first
                            elif app=='otter':
                                page.goto(base+quote(title.lower().replace(' ','_')))
                                view=page.locator('article.page')
                            else:
                                page.goto(base+'#'+quote(title))
                                view=page.locator('.tc-tiddler-frame').filter(
                                    has=page.locator('.tc-title',has_text=re.compile('^'+re.escape(title)+'$'))
                                ).first.locator('.tc-tiddler-body').first
                            view.wait_for(timeout=2500)
                            view.get_by_text(re.compile(re.escape(expected),re.I)).first.wait_for(state='visible',timeout=1100)
                            passed=True
                            break
                        except Exception as exc:
                            reason=type(exc).__name__+' · answer not confirmed'
                    method='Semantic plan · '+' → '.join(trace)
                    if passed:reason=''
                elif app=='silver':
                    page.locator('.sb-page-name-editor').wait_for()
                    # Use the same rendered-page lookup for every query.
                    # Rotate the starting position to avoid fixed alphabetical bias.
                    files=sorted(x.stem for x in (root/'space').glob('*.md'))
                    offset=len(files)*attempt//3
                    files=files[offset:]+files[:offset]
                    for count,title in enumerate(files,1):
                        method='Scanned '+str(count)+' page(s)'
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
                        view=page.locator('article.page')
                    else:
                        page.locator('input.tc-popup-handle').first.fill(query)
                        page.locator('.tc-search-results a.tc-tiddlylink').first.click()
                        view=page.locator('.tc-tiddler-body').first
                    view.get_by_text(re.compile(re.escape(expected),re.I)).first.wait_for(state='visible')
                    passed=True
            except Exception as e:
                reason=type(e).__name__+' · '+str(e).splitlines()[0][:120]
            ms=round((time.monotonic()-start)*1000)
            page.wait_for_timeout(450)
            image=page.screenshot(type='jpeg',quality=77)
    
            samples.append((dict(path=trace,method=method,ok=passed,error=reason,ms=ms),image))
        representative=sorted(samples,key=lambda x:x[0]['ms'])[1]
        failures=[s for s in samples if not s[0]['ok']]
        evidence=failures[0] if failures else representative
        (root/f'{j}.jpg').write_bytes(evidence[1])
        results.append(dict(task=name,method=evidence[0]['method'],ok=not failures,
                            error=evidence[0]['error'],ms=representative[0]['ms'],
                            attempts=[x[0] for x in samples]))
    page.unroute_all(behavior='wait')
    b.close()
(root/'results.json').write_text(json.dumps(results))
print(json.dumps(results))
