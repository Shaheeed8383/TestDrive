import base64,concurrent.futures,io,json,os,re,shutil,subprocess,sys,tarfile,time,uuid
from pathlib import Path
apps={'otter':'An Otter Wiki','tiddly':'TiddlyWiki','silver':'SilverBullet'}
org=os.environ.get('FLY_ORG','personal')
fly=shutil.which('fly') or str(Path.home()/'.fly/bin/fly')
def call(*args,data=b'',timeout=900):
    return subprocess.run([fly,'sprites',*args,'-o',org] if 'exec' not in args and '--' not in args else [fly,'sprites',*args],input=data,stdout=subprocess.PIPE,check=True,timeout=timeout).stdout
def exec_on(app,script,data=b''):
    return call('exec','-o',org,'-s','td-'+app,'--stdin','--','bash','-ec',script,data=data)
def url(app):
    info=json.loads(call('url','td-'+app,'--json'))
    if info['auth']!='sprite' or not re.fullmatch('https://[a-z0-9-]+.sprites.app',info['url']):raise ValueError('Expected private Sprite')
    return info['url']
def install(app):
    call('create','td-'+app,'--skip-console')
    call('config','update','td-'+app,'--url-auth','sprite','--private-access','admins')
    exec_on(app,'bash -s -- '+app,Path('install.sh').read_bytes())
def upload(app):
    buf=io.BytesIO()
    with tarfile.open(fileobj=buf,mode='w:gz') as t:
        for f in ['worker.py','serve.sh','trial.py','planner.py']: t.add(f)
    exec_on(app,'tar xzf - -C drive',buf.getvalue())
def parallel(fn):
    with concurrent.futures.ThreadPoolExecutor(3) as pool:
        return list(pool.map(fn,apps))
def validate(tasks):
    if not isinstance(tasks,list) or len(tasks)!=5 or not all(isinstance(x,list) and len(x)==3 and all(isinstance(y,str) and 0<len(y.strip())<=150 for y in x) for x in tasks):raise ValueError('Enter five complete task rows')
def run(spec):
    if not spec.get('box_tasks'):validate(spec['tasks'])
    if spec.get('folder') and not re.fullmatch('[0-9]+',spec['folder']):raise ValueError('Invalid Box ID')
    rid='r'+uuid.uuid4().hex[:12]
    parallel(url)
    parallel(upload)
    payload=dict(spec)
    if spec.get('folder'):
        script="cd drive; env/bin/python -c 'from worker import *; print(json.dumps(box(**json.load(sys.stdin))))'"
        args=dict(folder=spec['folder'],with_tasks=bool(spec.get('box_tasks')))
        try:
            result=json.loads(exec_on('tiddly',script,json.dumps(args).encode()))
        except subprocess.CalledProcessError as exc:
            raise ValueError('Box import failed. Check connector access, folder ID, text encoding and file limits.') from exc
        if args['with_tasks']:
            validate(result['tasks'])
            payload.update(result)
        else:payload['notes']=result
        if not 1<=len(payload['notes'])<=30:raise ValueError('Choose a folder with 1 to 30 Markdown or text files.')
        if spec.get('expected_digest'):
            import hashlib
            if hashlib.sha256(json.dumps(payload['notes'],sort_keys=True).encode()).hexdigest()!=spec['expected_digest']:
                raise ValueError('Box snapshot changed since verification')
        del payload['folder']
    if spec.get('semantic') or any(row[1]=='auto' for row in payload['tasks']):
        goals=spec.get('goals') or [r[0] for r in payload['tasks']]
        if len(goals)!=5 or not all(isinstance(g,str) and 0<len(g)<151 for g in goals):
            raise ValueError('Enter five short goals')
        request=json.dumps(dict(notes=payload['notes'],goals=goals)).encode()
        try:
            plans=json.loads(exec_on('tiddly','cd drive; ai-env/bin/python planner.py',request))
        except subprocess.CalledProcessError as exc:
            raise ValueError('Semantic planner unavailable. Install the model on td-tiddly or specify literal queries.') from exc
        payload['plans']=[p if spec.get('semantic') or row[1]=='auto' else dict(rank=[]) for row,p in zip(payload['tasks'],plans)]
        payload['tasks']=[[g,row[1],row[2]]
                          for g,row in zip(goals,payload['tasks'])]
        validate(payload['tasks'])
    def stage(app):
        d=json.loads(exec_on(app,f'cd drive; env/bin/python worker.py {app} {rid}',json.dumps(payload).encode()))
        return d
    meta=parallel(stage)
    if len({x['digest'] for x in meta})!=1:raise ValueError('Sources differ between Sprites')
    def test(app):
        call('services','register','-o',org,'td-'+app,'http','--port','8080','--restart','always','--','bash','/home/sprite/drive/serve.sh',app,rid)
        call('services','restart','td-'+app,'http')
        script=f'cd drive; env/bin/python trial.py {app} {rid}'
        exec_on(app,script)
    # Avoid overlapping browser loads while comparing elapsed times.
    for app in apps:
        try:test(app)
        except subprocess.SubprocessError as exc:
            raise ValueError(apps[app]+' service or browser failed. Inspect its Sprite log.') from exc
    Path('last-run.json').write_text(json.dumps(dict(run=rid,imports=meta)))
    return collect(rid,meta[0]['count'],'Box' if spec.get('folder') else 'Sample',meta[0]['repairs'])
def collect(rid,count,source,repairs):
    assert re.fullmatch('[a-z0-9]+',rid)
    def fetch(app):
        data=exec_on(app,f'cd drive/{rid}; tar czf - results.json [0-4].jpg')
        with tarfile.open(fileobj=io.BytesIO(data)) as t:
            rows=json.load(t.extractfile('results.json'))
            for i,row in enumerate(rows):
                row['image']='data:image/jpeg;base64,'+base64.b64encode(t.extractfile(f'{i}.jpg').read()).decode()
        return dict(id=app,name=apps[app],url=url(app),rows=rows)
    state=dict(id=rid,source=source,count=count,repairs=repairs,apps=parallel(fetch))
    page=Path('index.html').read_text().replace('/*REPORT*/null',json.dumps(state).replace('<','\\u003c'))
    Path('reports').mkdir(exist_ok=True)
    out=Path('reports')/(rid+'.html')
    out.write_text(page)
    Path('current.tmp').write_text(page)
    Path('current.tmp').replace('current.html')
    return rid
if __name__=='__main__':
    if sys.argv[1]=='install':parallel(install)
    elif sys.argv[1]=='run':print(run(json.loads(Path(sys.argv[2]).read_text())))
    elif sys.argv[1]=='clean':
        winner=sys.argv[2]
        if winner not in apps:raise ValueError('Select otter, silver or tiddly')
        losers=['td-'+a for a in apps if a!=winner]
        for a in apps: print(url(a))
        phrase='DELETE '+' '.join(losers)
        if input('Permanent removal including notes and checkpoints. Type '+phrase+' to proceed: ')==phrase:
            for n in losers:call('destroy',n,'--yes','--wait')
        else:print('Nothing deleted')
