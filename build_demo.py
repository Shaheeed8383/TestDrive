"""Rebuild from the reviewed, already public recording. Never publish current.html."""
import json,hashlib,subprocess,os
from pathlib import Path
from playwright.sync_api import sync_playwright
out=Path('public')
fixture=Path('m1/fixture')
notes={p.stem:p.read_text() for p in fixture.glob('*.md')}
digest=hashlib.sha256(json.dumps(notes,sort_keys=True).encode()).hexdigest()
assert digest=='a44bb4025ca620741f2eb5c6a5549a9b55512c5f3b7a3e948aa2492747662d82'
snapshot=Path('demo-recording.json')
(out/'fictional.json').write_text(json.dumps(notes))
data=json.loads(snapshot.read_text())
assert data['id']=='r1db627c5a151' and data['count']==len(notes)==25
data['source']='Synthetic Box'
for app in data['apps']:app['url']=''
page=Path('index.html').read_text().split('function setup(){')[0]+'</script></html>'
page=page.replace('/*REPORT*/null',json.dumps(data).replace('<',r'\u003c')).replace('<script>','<script>window.publicDemo=true;')
page=page.replace('<button class=black onclick="setup()">＋ New test drive</button>','<a class=black href="https://github.com/Shaheeed8383/TestDrive">Source →</a>')
page=page.replace('<a href="${a.url}" target=_blank rel=noopener>Open app →</a>','<button onclick="show(${i},0)">Evidence →</button>').replace('Keep app','Pick app')
page=page.replace('Private app links require Fly sign-in. All three workspaces stay intact until you approve cleanup.','Recorded results with fictional notes. Selections are local. <a href="demo.mp4">Watch the walkthrough</a>')
receipt=f"""<details id="receipt"><summary>Recorded Box import · 25 notes</summary>
<p>Run {data['id']} · Box connector → 25 files plus tasks.json → three private Sprites. The local Potion model planned candidate pages without seeing answers. All three workers reported the same digest. This summary uses the archived run and the bundled fixtures. It does not contact Box.</p>
<code style="white-space:normal">SHA-256 {digest}</code>
<p>Box returned 201 for HTML and JSON archives. Both downloaded with status 200 and matched the uploads.</p></details>"""
page=page.replace('<section></section>',Path('interaction.html').read_text()+receipt+'<section></section>')
assert 'sprites.app' not in page and 'onclick="setup()"' not in page
(out/'index.html').write_text(page)
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=os.getenv('CHROMIUM'))
    t=browser.new_page(viewport={'width':1360,'height':1080})
    t.set_default_timeout(4000)
    t.set_content(page)
    assert t.locator('td button').count()==15
    assert 'Tied' in t.locator('#summary').inner_text()
    for button in t.locator('td button').all():
        button.click()
        t.wait_for_function('document.querySelector("dialog img").naturalWidth>0')
        t.keyboard.press('Escape')
    t.evaluate('window.scrollTo(0,0)')
    t.screenshot(path='preview.png')
    proc=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','image2pipe','-framerate','2','-i','-','-vf','fps=24','-c:v','libx264','-g','24','-pix_fmt','yuv420p','-movflags','+faststart',str(out/'demo.mp4')],stdin=subprocess.PIPE)
    def frame(n):
        t.wait_for_timeout(350)
        proc.stdin.write(t.screenshot(type='jpeg',quality=95)*n)
    try:
        t.click('#receipt summary')
        frame(10)
        t.click('#receipt summary')
        frame(6)
        t.locator('td button').nth(6).click()
        frame(9)
        for i in (1,2):
            t.locator('.switch button').nth(i).click()
            frame(5)
        t.keyboard.press('Escape')
        t.get_by_text('Pick app').first.click()
        frame(6)
    finally:
        proc.stdin.close()
        assert proc.wait()==0
    browser.close()
