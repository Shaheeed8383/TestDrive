import unittest,io,json,tempfile,os,sys
from unittest.mock import patch
from pathlib import Path
import worker,drive
class Tests(unittest.TestCase):
    def test_encodings(self):
        for enc in ('utf-8-sig','utf-16'):
            self.assertEqual(worker.decode_note('Train पुणे'.encode(enc)),'Train पुणे')
    def test_box(self):
        items=[dict(name='Hello.md',type='file',id='100'),dict(name='ignored.png',type='file',id='200')]
        with patch('worker.sp.check_output',return_value=json.dumps(dict(match='connected',connector=dict(gateway_base_url='https://gateway')))),patch('worker.u.urlopen',side_effect=[io.BytesIO(json.dumps(dict(total_count=2,entries=items)).encode()),io.BytesIO(b'hello')]) as fetch:
            self.assertEqual(worker.box('42'),{'Hello':'hello'})
            self.assertEqual(fetch.call_count,2)
    def test_names(self):
        with tempfile.TemporaryDirectory() as tmp,patch('sys.stdin',io.StringIO(json.dumps(dict(notes={'../A B':'a','A_B':'b','config':'c'},tasks=[])))),patch('sys.stdout',io.StringIO()):
            root=Path(tmp)/'run'
            worker.prepare('otter',root)
            self.assertEqual(sorted(i.read_text() for i in (root/'space').glob('*.md')),['a','b','c'])
    def test_missing_access(self):
        with patch('worker.sp.check_output',return_value='{"match":"restricted"}'):
            with self.assertRaises(RuntimeError):worker.box('1')
    def test_plan(self):
        with self.assertRaises(ValueError):drive.run(dict(tasks=[]))
    def test_approved_cleanup_only(self):
        import dashboard
        report=dict(id='run',apps=[dict(id=k,url=k) for k in drive.apps])
        plan=dict(run='run',winner='tiddly',phrase='')
        with patch('dashboard.Path.read_text',return_value='const D='+json.dumps(report)+',$=s=>'),patch('drive.url',side_effect=lambda key:key),patch('drive.call') as destroy:
            with self.assertRaises(ValueError):dashboard.cleanup(plan)
            destroy.assert_not_called()
            plan['phrase']='DELETE td-otter td-silver'
            dashboard.cleanup(plan)
            self.assertEqual([c.args[1] for c in destroy.call_args_list],['td-otter','td-silver'])
