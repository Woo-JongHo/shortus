import unittest,threading,json,urllib.request,urllib.error
import gateway,tempfile
from pathlib import Path
from replay import BASE,load,uid
class Gateway(unittest.TestCase):
 def test_route(self):
    d       = load(BASE/'cases/F2X.json')
    a       = next(a for f in (BASE/'results').glob('*.json') for a in load(f) if a['id']==uid(d))
    folder  = tempfile.TemporaryDirectory()
    counter = Path(folder.name)/'count'
    self.addCleanup(folder.cleanup)
    srv = gateway.server('a'*40,counter=counter)
    srv.approve=lambda d: False
    srv.infer=lambda q: json.dumps(a)
    threading.Thread(target=srv.serve_forever,daemon=True).start()
    self.addCleanup(srv.server_close)
    self.addCleanup(srv.shutdown)
    def call(data,key='a'*40):
        req=urllib.request.Request('http://127.0.0.1:%d/review'%srv.server_port,data=json.dumps(data).encode(),headers={'Authorization':'Bearer '+key})
        try:
            with urllib.request.urlopen(req) as r:return r.status,json.load(r)
        except urllib.error.HTTPError as e:
            e.close()
            return e.code,None
    self.assertEqual(call(d,'bad')[0],403)
    self.assertEqual(call({'source':'','sections':['1']*13})[0],422)
    self.assertEqual(call(d)[0],403)
    srv.approve=lambda d: True
    self.assertEqual(call(d)[1]['fidelity'],49)
    self.assertEqual(call(dict(source='다른 원문입니다',sections=['임의 대본']))[0],422)

    self.assertEqual(counter.read_text(),'3')
    def stream():
        request = urllib.request.Request(
            'http://127.0.0.1:%d/review' % srv.server_port,
            data=json.dumps(d).encode(),
            headers={'Authorization':'Bearer '+'a'*40, 'Accept':'application/x-ndjson'},
        )
        with urllib.request.urlopen(request) as response:
            return [json.loads(line) for line in response]
    events = stream()
    self.assertEqual([e['stage'] for e in events[:-1]], ['approval','evaluating','validating'])
    self.assertEqual(events[-1]['result']['fidelity'],49)
    srv.approve = lambda d: False
    events = stream()
    self.assertEqual(events[0], {'stage':'approval'})
    self.assertIn('error',events[1])
    srv.approve = lambda d: True
    counter.write_text('99')
    srv.approve=lambda d: False
    self.assertEqual(call(d)[0],403)
    self.assertEqual(call(d)[0],429)
    self.assertEqual(counter.read_text(),'100')
    self.assertFalse(gateway.reserve(Path(folder.name)/'count'))
