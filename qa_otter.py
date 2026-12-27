"""Run real Otter with a missing Home page and a sidebar-only answer."""
import os,sys,json,subprocess,tempfile
from pathlib import Path
project=Path(__file__).resolve().parent
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp)/'trial'
    spec={'notes':{'Router':'The WiFi password is orchard.','Ceramics':'Glaze.'},
          'tasks':[['Positive','WiFi','orchard'],['Sidebar','WiFi','Ceramics']]}
    subprocess.run([sys.executable,'worker.py','otter',str(root)],input=json.dumps(spec),text=True,check=True)
    env=dict(os.environ,REPOSITORY=str(root/'space'),SECRET_KEY=(root/'key').read_text(),
             SQLALCHEMY_DATABASE_URI='sqlite:///'+str(root/'wiki.sqlite'))
    server=subprocess.Popen(['gunicorn','--bind','127.0.0.1:8080','otterwiki.server:app'],env=env)
    try:
        subprocess.run([sys.executable,'trial.py','otter',str(root)],timeout=110,check=True)
        rows=json.loads((root/'results.json').read_text())
        assert [x['ok'] for x in rows]==[True,False],rows
        assert all(len(x['attempts'])==3 for x in rows)
    finally:
        server.terminate()
        server.wait(timeout=10)
