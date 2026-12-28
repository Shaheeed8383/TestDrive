import unittest
from unittest.mock import Mock,patch
from partners import server as s

class PartnerTests(unittest.TestCase):
    def test_voice(self):
        with patch.object(s,'request',return_value={'results':{'channels':[{'alternatives':[{'transcript':'Find trains'}]}]}}) as api:
            self.assertEqual(s.transcribe(b'audio','audio/webm'),{'text':'Find trains'})
            api.assert_called_once_with('deepgram','/v1/listen?model=nova-3&smart_format=true',b'audio','audio/webm')
            with self.assertRaises(ValueError):s.transcribe(b'','text/html')

    def test_workos(self):
        with patch.object(s,'CLIENT','client_test'),patch.object(s,'KEYS',Mock()),patch.object(s.jwt,'decode',return_value={'sub':'user_123'}) as verify:
            with self.assertRaises(PermissionError):s.identity('')
            self.assertEqual(s.identity('test'),'client_test:user_123')
            self.assertEqual(verify.call_args.kwargs['issuer'],'https://api.workos.com/user_management/client_test')
            verify.side_effect=s.jwt.ExpiredSignatureError()
            with self.assertRaises(PermissionError):s.identity('expired')

    def test_memory(self):
        fixture={'name':'SilverBullet','rows':[{'ok':True}]}
        with patch.object(s,'model') as model,patch.object(s,'APPS',{'silver':fixture}),patch.object(s,'DATA',{'id':'r1'}),patch.object(s,'request') as api:
            model.return_value.encode.return_value=[Mock()];model.return_value.encode.return_value[0].tolist.return_value=[1.0]*256
            api.return_value={'upsertedCount':1}
            body={'app':'silver','goal':'find flight notes'}
            s.history('save','user1',body)
            data=api.call_args.args[2]
            self.assertNotIn(body['goal'],str(data))
            self.assertEqual(data['vectors'][0]['metadata']['passed'],1)
            api.return_value={'matches':[]}
            self.assertEqual(s.history('recall','user2',body),{'matches':[]})
            self.assertNotEqual(data['namespace'],api.call_args.args[2]['namespace'])
