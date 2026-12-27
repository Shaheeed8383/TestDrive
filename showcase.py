"""Serve only the two public demo files. Support single byte requests for MP4 seeking."""
import re,json,threading
gate=threading.BoundedSemaphore(2)
def predict(goal):
    from planner import plan
    titles=sorted(notes)
    item=plan(notes,[goal],model)[0]
    return [dict(title=titles[i],body=notes[titles[i]]) for i in item['rank']]

from pathlib import Path
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer

class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        if self.path!='/plan' or self.headers.get('Content-Type')!='application/json':
            return self.send_error(404)
        if not gate.acquire(False):return self.send_error(429)
        try:
            self.connection.settimeout(5)
            size=int(self.headers.get('Content-Length','0'))
            if not 0<size<=1024:return self.send_error(413)
            goal=json.loads(self.rfile.read(size))['goal']
            if not isinstance(goal,str) or not 2<=len(goal.strip())<=150:return self.send_error(400)
            data=json.dumps(predict(goal)).encode()
            self.send_response(200)
            self.send_header('Cache-Control','no-store')
            self.send_header('Content-Type','application/json')
            self.send_header('Content-Length',str(len(data)))
            self.end_headers()
            self.wfile.write(data)
        except (ValueError,TypeError,KeyError): self.send_error(400)
        finally:gate.release()
    def do_HEAD(self):
        self.do_GET()
    def do_GET(self):
        name={'/':'index.html','/index.html':'index.html','/demo.mp4':'demo.mp4'}.get(self.path.split('?')[0])
        if not name:return self.send_error(404)
        data=Path(name).read_bytes()
        size=len(data)
        region=self.headers.get('Range')
        start,end=0,size-1
        if region:
            m=re.fullmatch(r'bytes=([0-9]{0,16})-([0-9]{0,16})',region)
            if m and m[1]:
                start=int(m[1])
                if m[2]:end=min(end,int(m[2]))
            elif m and m[2]:
                start=max(0,size-int(m[2]))
            else:start=size
            if start>end:
                self.send_response(416)
                self.send_header('Content-Range',f'bytes */{size}')
                self.end_headers()
                return
        self.send_response(206 if region else 200)
        if region:self.send_header('Content-Range',f'bytes {start}-{end}/{size}')
        self.send_header('Content-Length',str(end-start+1))
        self.send_header('Accept-Ranges','bytes')
        self.send_header('Content-Type','video/mp4' if name.endswith('mp4') else 'text/html; charset=utf-8')
        self.end_headers()
        if self.command!='HEAD':self.wfile.write(data[start:end+1])
if __name__=='__main__':
    from model2vec import StaticModel
    model=StaticModel.from_pretrained('/home/sprite/drive/embed')
    notes=json.loads(Path('fictional.json').read_text())
    ThreadingHTTPServer(('0.0.0.0',8383),Handler).serve_forever()
