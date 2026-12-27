"""Archive a completed private run to the configured Box runs folder."""
import json,hashlib,subprocess,uuid,sys,urllib.request,urllib.error
from pathlib import Path

def remote():
    g=json.loads(subprocess.check_output(['sprite-env','connectors','find','box']))
    if g['match']!='connected':sys.exit('Box connector unavailable')
    url=g['connector']['gateway_base_url'].rstrip('/')
    config=json.loads(Path('config.json').read_text())
    package=json.load(sys.stdin)
    for ext in ['html','json']:
        name='comparison-'+package['run']+'.'+ext
        data=package[ext].encode()
        boundary=uuid.uuid4().hex
        attrs=json.dumps(dict(name=name,parent={'id':config['runs']}))
        body=f'--{boundary}\r\nContent-Disposition: form-data; name="attributes"\r\n\r\n{attrs}\r\n--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="{name}"\r\nContent-Type: application/octet-stream\r\n\r\n'.encode()+data+f'\r\n--{boundary}--\r\n'.encode()
        try:
            req=urllib.request.Request(url+'/upload/files/content',body,{'Content-Type':'multipart/form-data; boundary='+boundary})
            with urllib.request.urlopen(req,timeout=60) as r:
                info=json.load(r)['entries'][0]
                status=r.status
            with urllib.request.urlopen(url+'/2.0/files/'+info['id']+'/content',timeout=60) as r:
                if r.read()!=data:sys.exit('Download mismatch')
                print(name,status,r.status,hashlib.sha256(data).hexdigest())
        except urllib.error.HTTPError as exc:sys.exit('Box status '+str(exc.code))
if __name__=='__main__':
    if 'remote' in sys.argv:remote()
    else:
        import drive
        page=Path('current.html').read_text()
        state=json.loads(page.split('const D=',1)[1].split(',$=s=>',1)[0])
        for a in state['apps']:
            for row in a['rows']:row.pop('image')
        package={'run':state['id'],'html':page,'json':json.dumps(state,indent=2)}
        drive.exec_on('tiddly','mkdir -p ~/tdarchive; cat > ~/tdarchive/archive.py',Path(__file__).read_bytes())
        drive.exec_on('tiddly','cat > ~/tdarchive/config.json',Path('m1/config.json').read_bytes())
        print(drive.exec_on('tiddly','cd ~/tdarchive; python3 archive.py remote',json.dumps(package).encode()).decode())
