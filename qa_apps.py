"""Check the repeated browser protocol on installed apps without Fly credentials."""
import json,sys,subprocess,tempfile
from pathlib import Path

app=sys.argv[1]
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp)/'trial'
    fixture=Path('m1/fixture')
    notes={p.stem:p.read_text() for p in fixture.glob('*.md')}
    notes['Router']=notes.pop('Home')
    tasks=json.loads((fixture/'tasks.json').read_text())['tasks']
    subprocess.run([sys.executable,'worker.py',app,str(root)],input=json.dumps(dict(notes=notes,tasks=tasks)),text=True,check=True)
    space=str(root/'space')
    cmd={'silver':['./silverbullet','--single','-L','127.0.0.1','-p','8080',space],
         'tiddly':['node_modules/.bin/tiddlywiki',space,'--listen','host=127.0.0.1','port=8080']}[app]
    server=subprocess.Popen(cmd)
    try:
        subprocess.run([sys.executable,'trial.py',app,str(root)],check=True,timeout=260)
        rows=json.loads((root/'results.json').read_text())
        assert len(rows)==5 and all(r['ok'] and len(r['attempts'])==3 for r in rows),rows
    finally:
        server.terminate()
        server.wait(timeout=10)
