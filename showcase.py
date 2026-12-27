"""Serve only the two public demo files. Support single byte requests for MP4 seeking."""
import re
from pathlib import Path
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer

class Handler(BaseHTTPRequestHandler):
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
if __name__=='__main__':ThreadingHTTPServer(('0.0.0.0',8383),Handler).serve_forever()
