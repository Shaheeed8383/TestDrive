from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from threading import Lock
from pathlib import Path
import drive,json
lock=Lock()
def cleanup(plan):
    page=Path('current.html').read_text()
    report=json.loads(page.split('const D=',1)[1].split(',$=s=>',1)[0])
    winner=plan['winner']
    if winner not in drive.apps or report['id']!=plan['run']: raise ValueError('Stale report')
    names=sorted('td-'+key for key in drive.apps if key!=winner)
    if plan['phrase']!='DELETE '+' '.join(names):raise ValueError('Wrong confirmation')
    if {a['id']:a['url'] for a in report['apps']}!={k:drive.url(k) for k in drive.apps}:raise ValueError('Deployment changed')
    for name in names:drive.call('destroy',name,'--yes','--wait')
    return 'Deleted '+' and '.join(names)+'. Kept td-'+winner+'.'

class UI(BaseHTTPRequestHandler):
    def reply(self,status,body):
        self.send_response(status)
        self.send_header('Content-Type','text/html; charset=utf-8')
        self.send_header('Cache-Control','no-store')
        self.send_header('X-Frame-Options','DENY')
        self.end_headers()
        self.wfile.write(body.encode())
    def do_GET(self):
        if self.path!='/':return self.reply(404,'Not found')
        if not Path('current.html').is_file():
            return self.reply(200,'<title>Test Drive</title><h1>Start your first trial</h1><p>On the controller, run <code>python3 drive.py run sample.json</code> and refresh this page.</p>')
        self.reply(200,Path('current.html').read_text().replace('<script>','<script>window.localControl=true;',1))
    def do_POST(self):
        if self.headers.get('Host') not in ('127.0.0.1:8765','localhost:8765') or self.path not in ('/run','/clean') or self.headers.get('X-Test-Drive')!='1':return self.reply(403,'Forbidden')
        if not lock.acquire(False):return self.reply(409,'Another trial is running')
        try:
            n=int(self.headers['Content-Length'])
            if not 0<n<16000:raise ValueError
            plan=json.loads(self.rfile.read(n))
            if self.path=='/clean':return self.reply(200,cleanup(plan))
            if not plan['folder']:raise ValueError
            drive.run(dict(folder=plan['folder'],tasks=plan['tasks']))
            self.reply(200,'Done')
        except Exception as error:
            import logging,html
            logging.exception('Test Drive operation failed')
            if self.path=='/clean':return self.reply(400,'Cleanup stopped. Check the live Sprite list for partial changes.')
            if isinstance(error,ValueError) and str(error):return self.reply(400,html.escape(str(error)))
            self.reply(400,'Trial failed. Check the Box folder ID, Sprite access and terminal log.')
        finally:lock.release()
if __name__=='__main__':ThreadingHTTPServer(('127.0.0.1',8765),UI).serve_forever()
