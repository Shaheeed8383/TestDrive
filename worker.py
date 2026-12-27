import os,sys,json,subprocess as sp,re,urllib.request as u,secrets,hashlib,time
from pathlib import Path
def decode_note(data):
    try:
        return data.decode('utf-8-sig')
    except UnicodeDecodeError:
        if data.startswith((b'\xff\xfe',b'\xfe\xff')):
            return data.decode('utf-16')
        raise ValueError('Unsupported encoding. Save notes as UTF-8 or UTF-16 with BOM')

def box(folder,with_tasks=False):
    if not re.fullmatch(r'[0-9]+',folder): raise ValueError('Use a numeric Box folder ID')
    g=json.loads(sp.check_output(['sprite-env','connectors','find','box']))
    if g['match']!='connected': raise RuntimeError('Grant Box access to this Sprite')
    base=g['connector']['gateway_base_url'].rstrip('/')
    def get(path):
        with u.urlopen(base+'/2.0/'+path,timeout=25) as r:
            data=r.read(200001)
            if len(data)>200000: raise ValueError('File exceeds 200 KB')
            return decode_note(data)
    entries=json.loads(get('folders/'+folder+'/items?limit=100')) 
    if entries['total_count']>100: raise ValueError('Choose a folder with at most 100 items')
    notes={}
    tasks=None
    for e in entries['entries']:
        p=Path(e['name'])
        if with_tasks and e['type']=='file' and e['name']=='tasks.json':
            tasks=json.loads(get('files/'+e['id']+'/content'))['tasks']
        if e['type']=='file' and p.suffix.lower() in ['.txt','.md']:
            title=p.stem
            if title in notes:
                title=p.stem+' '+p.suffix[1:]
                while title in notes:title+=' copy'
            notes[title]=get('files/'+e['id']+'/content')
    if with_tasks:
        if tasks is None:raise ValueError("Missing tasks.json in Box")
        return dict(notes=notes,tasks=tasks)
    return notes

def prepare(app,run):
    spec=json.load(sys.stdin)
    notes=box(spec['folder']) if spec.get('folder') else spec['notes']
    if not 1<=len(notes)<=30: raise ValueError('Choose 1–30 text notes')
    root=Path(run)
    root.mkdir()
    (root/'tasks.json').write_text(json.dumps(spec['tasks']))
    folder=root/'space'
    folder.mkdir()
    if app=='tiddly':
        (folder/'tiddlywiki.info').write_text(json.dumps(dict(plugins=['tiddlywiki/tiddlyweb','tiddlywiki/filesystem'],themes=['tiddlywiki/vanilla','tiddlywiki/snowwhite'])))
        folder=folder/'tiddlers'
        folder.mkdir()
    titles=[]
    targets=[]
    used=set()
    repairs=[]
    for j,(name,body) in enumerate(sorted(notes.items())):
        title=re.sub(r'[^\w -]',' ',name).strip()[:64] or f'Note {j+1}'
        if title.casefold() in ('config','index','library','space lua'): title='Note '+title
        def normalized(t):return t.casefold().replace(' ','_')
        while normalized(title) in used:title+=' copy'
        used.add(normalized(title))
        if name!=title: repairs.append('Normalized title '+str(j+1))
        titles.append(title)
        if app=='tiddly':
            (folder/f'n{j}.json').write_text(json.dumps([dict(title=title,type='text/plain',text=body)]))
        else:
            file=title.lower().replace(' ','_') if app=='otter' else title
            targets.append(folder/(file+'.md'))
            targets[-1].write_bytes(body.encode())
    if spec.get('plans'):
        mapped=[[titles[i] for i in plan['rank']] for plan in spec['plans']]
        (root/'candidates.json').write_text(json.dumps(mapped))
    # Read each staged copy back before starting the app.
    for j,(_,body) in enumerate(sorted(notes.items())):
        if app=='tiddly':
            saved=json.loads((folder/f'n{j}.json').read_text())[0]['text']
        else:
            saved=targets[j].read_bytes().decode()
        if saved!=body:
            raise ValueError('Staged content mismatch')
    if app=='otter':
        for args in (['init','-q'],['add','.'],['-c','user.name=Test Drive','-c','user.email=trial@example.invalid','commit','-qm','Import notes']):
            sp.run(['git',*args],cwd=folder,check=True)
        (root/'key').write_text(secrets.token_hex(32))
    print(json.dumps(dict(count=len(notes),digest=hashlib.sha256(json.dumps(notes,sort_keys=True).encode()).hexdigest(),repairs=repairs)))
if __name__=='__main__':prepare(*sys.argv[1:])
