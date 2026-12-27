from unittest import TestCase
from unittest.mock import patch
from http.server import ThreadingHTTPServer
from threading import Thread
import urllib.request as http
import tempfile,json,io,os
from pathlib import Path
import worker,drive,dashboard,showcase

class QA(TestCase):
    def test_box_tasks(self):
        entries=[dict(type='file',id='7',name='Router.md'),dict(type='file',id='8',name='tasks.json'),dict(type='file',name='ignore.jpg')]
        tasks=[['test','query','answer']]*5
        data=[io.BytesIO(json.dumps(x).encode()) for x in [dict(total_count=3,entries=entries),'note',dict(tasks=tasks)]]
        with patch('worker.sp.check_output',return_value='{"match":"connected","connector":{"gateway_base_url":"https://example.invalid"}}'),patch('worker.u.urlopen',side_effect=data):
            result=worker.box('42',with_tasks=True)
            self.assertEqual(result['tasks'],tasks)
            self.assertEqual(list(result['notes']),['Router'])
    def test_empty_dashboard(self):
        with patch('dashboard.Path.is_file',return_value=False):
            self.assertIn(b'first trial',self.fetch(dashboard.UI,'/')[1])
    def fetch(self,handler,path,headers=None):
        with ThreadingHTTPServer(('127.0.0.1',0),handler) as server:
            Thread(target=server.serve_forever,daemon=True).start()
            try:
                with http.urlopen(http.Request('http://127.0.0.1:'+str(server.server_port)+path,headers=headers or {})) as r:
                    return r.status,r.read()
            finally:server.shutdown()
    def test_seek(self):
        with patch('showcase.Path.read_bytes',return_value=b'123456789'):
            self.assertEqual(self.fetch(showcase.Handler,'/demo.mp4',{'Range':'bytes=2-4'}),(206,b'345'))
            self.assertEqual(self.fetch(showcase.Handler,'/demo.mp4',{'Range':'bytes=-2'}),(206,b'89'))

class SemanticQA(TestCase):
    def test_ranking_is_bounded(self):
        import planner,numpy
        class Model:
            def encode(self,inputs):
                self.inputs=inputs
                return numpy.asarray([[0.,1.],[1.,0.],[.8,.2],[0.,0.],[1.,0.]])
        model=Model()
        data=planner.plan(dict(A='red',B='blue',C='green',D=''),['ocean'],model)
        self.assertEqual(model.inputs[-1],'ocean')
        self.assertEqual(data,[dict(rank=[1,2,0])])
    def test_plan_uses_actual_import_names(self):
        with tempfile.TemporaryDirectory() as tmp,patch('sys.stdout',io.StringIO()):
            root=Path(tmp)/'run'
            source=dict(tasks=[['goal','auto','answer']],notes={'A?':'one','A!':'two'},plans=[dict(rank=[1,0])])
            with patch('sys.stdin',io.StringIO(json.dumps(source))):
                worker.prepare('silver',root)
            names=json.loads((root/'candidates.json').read_text())[0]
            self.assertEqual([(root/'space'/(n+'.md')).read_text() for n in names],['one','two'])
