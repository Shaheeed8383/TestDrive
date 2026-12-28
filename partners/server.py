"""Private report service, behind Fly's administrator-only authentication."""
import hashlib,json,os,re,subprocess,time,urllib.request,urllib.error
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from functools import lru_cache
from threading import BoundedSemaphore
import jwt

CLIENT=os.getenv('WORKOS_CLIENT_ID') or (Path('client_id').read_text().strip() if Path('client_id').exists() else '')
INDEX=os.getenv('PINECONE_INDEX','test-drive')
if CLIENT and not re.fullmatch(r'client_[a-zA-Z0-9]+',CLIENT):raise ValueError('Invalid public client ID')
if not re.fullmatch('[a-z0-9-]{1,45}',INDEX):raise ValueError('Invalid index')
KEYS=jwt.PyJWKClient('https://api.workos.com/sso/jwks/'+CLIENT,timeout=10) if CLIENT else None
LIMIT=BoundedSemaphore(2)
REPORT=Path('index.html').read_text() if __name__=='__main__' else ''
DATA=json.loads(REPORT.split('const D=',1)[1].split(',$=s=>',1)[0]) if REPORT else {'apps':[]}
APPS={a['id']:a for a in DATA['apps']}
def identity(token):
    if not CLIENT:return 'private-fly-workspace'
    if not token:raise PermissionError
    try:
        key=KEYS.get_signing_key_from_jwt(token)
        claims=jwt.decode(token,key.key,algorithms=['RS256'],issuer='https://api.workos.com/user_management/'+CLIENT,
                          options={'require':['exp','iat','sub','sid','iss']})
        if not re.fullmatch(r'user_[A-Za-z0-9]+',claims['sub']):raise PermissionError
        return CLIENT+':'+claims['sub']
    except Exception:raise PermissionError from None

def gateway(provider):
    info=json.loads(subprocess.check_output(['sprite-env','connectors','find',provider],timeout=10,stderr=subprocess.DEVNULL))
    if info['match']!='connected':return None
    return info['connector']['gateway_base_url'].rstrip('/')

def request(provider,path,payload,mime='application/json'):
    base=gateway(provider)
    if not base:raise ValueError('Connect '+provider+' to td-tiddly first.')
    body=payload if isinstance(payload,bytes) else json.dumps(payload).encode()
    req=urllib.request.Request(base+path,body,{'Content-Type':mime})
    try:
        with urllib.request.urlopen(req,timeout=45) as r:return json.load(r)
    except urllib.error.HTTPError as e:
        msg='Check the index name, dimensions and permissions.' if provider=='pinecone' else 'Check your audio format and Deepgram quota.'
        raise ValueError(f'{provider} returned HTTP {e.code}. '+msg) from None

@lru_cache(maxsize=1)
def model():
    from model2vec import StaticModel
    return StaticModel.from_pretrained('/home/sprite/drive/embed')

def history(action,who,body):
    goal=body.get('goal','')
    if not isinstance(goal,str) or not 2<=len(goal.strip())<=180:raise ValueError('Enter a short goal.')
    vec=model().encode([goal.strip()])[0].tolist()
    if len(vec)!=256 or not any(vec):raise ValueError('Use a more descriptive goal.')
    ns='td-'+hashlib.sha256(who.encode()).hexdigest()
    base='/indexes/'+INDEX
    if action=='save':
        app=APPS.get(body.get('app'))
        if not app:raise ValueError('Choose an app.')
        record=dict(id=DATA['id'],values=vec,metadata=dict(app=app['name'],passed=sum(bool(x['ok']) for x in app['rows']),saved=int(time.time())))
        result=request('pinecone',base+'/vectors/upsert',dict(namespace=ns,vectors=[record]))
        if result.get('upsertedCount')!=1:raise ValueError('Pinecone did not confirm the save.')
        return {'saved':app['name']}
    result=request('pinecone',base+'/query',dict(namespace=ns,vector=vec,topK=5,includeMetadata=True,includeValues=False))
    return {'matches':[dict(app=m['metadata']['app'],passed=m['metadata']['passed'],run=m['id'],score=round(m['score'],3)) for m in result['matches']]}

def transcribe(data,mime):
    if mime not in ('audio/webm','audio/mp4','audio/ogg','audio/wav'):raise ValueError('Unsupported audio type.')
    response=request('deepgram','/v1/listen?model=nova-3&smart_format=true',data,mime)
    transcript=response['results']['channels'][0]['alternatives'][0]['transcript'].strip()
    if not transcript:raise ValueError('No speech detected. Try a shorter, clearer recording.')
    return {'text':transcript[:180]}

class UI(BaseHTTPRequestHandler):
    def log_message(self,*args):pass
    def send(self,body,code=200,mime='application/json'):
        if not isinstance(body,bytes):body=json.dumps(body).encode()
        self.send_response(code)
        self.send_header('Content-Type',mime)
        self.send_header('Cache-Control','no-store')
        self.send_header('Referrer-Policy','no-referrer')
        self.send_header('X-Frame-Options','DENY')
        self.send_header('Content-Length',str(len(body)))
        self.end_headers()
        self.wfile.write(body)
    def do_GET(self):
        path=self.path.split('?')[0]
        if path=='/':
            return self.send(REPORT.replace('<section></section>','<div id="partners"></div><section></section>',1).replace('</html>','<script src="/bundle.js"></script></html>').encode(),200,'text/html; charset=utf-8')
        if path=='/bundle.js':return self.send(Path(__file__).with_name('bundle.js').read_bytes(),200,'text/javascript')
        if path=='/status':
            def available(name):
                try:return bool(gateway(name))
                except Exception:return False
            return self.send(dict(client=CLIENT,staging=os.getenv('WORKOS_STAGING')=='1',pinecone=available('pinecone'),deepgram=available('deepgram')))
        self.send({},404)
    def do_POST(self):
        if self.path not in ('/save','/recall','/voice'):return self.send({},404)
        if self.headers.get('X-Drive')!='1':return self.send({},403)
        if not LIMIT.acquire(False):return self.send({'error':'Busy. Retry shortly.'},429)
        try:
            who=identity(self.headers.get('X-Session'))
            n=int(self.headers.get('Content-Length','0'))
            if not 0<n<=(4000000 if self.path=='/voice' else 2048):return self.send({'error':'Invalid size'},413)
            self.connection.settimeout(20)
            raw=self.rfile.read(n)
            if self.path=='/voice':result=transcribe(raw,self.headers.get_content_type())
            else:result=history(self.path[1:],who,json.loads(raw))
            self.send(result)
        except PermissionError:self.send({'error':'Sign in with WorkOS.'},401)
        except ValueError as e:self.send({'error':str(e)[:160]},400)
        except Exception:self.send({'error':'Partner request failed. Check the connection and retry.'},502)
        finally:LIMIT.release()
if __name__=='__main__':ThreadingHTTPServer(('0.0.0.0',8181),UI).serve_forever()
